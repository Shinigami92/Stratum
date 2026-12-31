"""Stratum 6, the control hall in front of the planet: a throat of ribs that opens towards a window of 30 x 11 m, closed by metal blinds. Units are cm, own coordinates.
The planet lies along +X, see build_kit_planet.py. The meshes of the hall come from build_kit_center.py, consoles and screens from build_kit_giant.py.

  0       entrance (-X) into the cellar below the desks. Its ceiling comes down in steps, and at its end one sees the lines of light on the lowest level through a slit
  1200    level 4, first view over everything: Sphere_Center. The way goes across each level and then one further down:
  800     level 3, and a gallery on the left to Blinds_Crank_0, that pulls the first bolt off the blinds
  400     level 2, and a gallery on the right to Blinds_Crank_1 with the second one. Then Lever_Blinds comes up out of the floor of
  0       level 1 in front of the window
  Outside, after the blinds: door on the left, up a tower of stairs to 1500, across above the window, down on the right to the balcony at 500: Sphere_Outside, Lever_Towers.
  Down to 0, through the door on the right into level 1, and out over the pier in the middle of the window. At its end (exit) docks the platform of the next place

How the planet is hidden: every mesh out there is folded away by its material (custom primitive data 1) until Lever_Blinds, and all of them have the tag of FAR, so that
Area_blinds hides them while no place next to this one is needed. Behind the closed blinds stands a card that is only light. It goes away in the same moment.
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
importlib.reload(place_lib)
import build_kit_planet as planet
importlib.reload(planet)        # an open editor would keep the old version
import round_place as rp
importlib.reload(rp)
from place_lib import ACT, CLIP, COLD, L, WARM, quiet

p = place_lib.Place('blinds')
r = p.rng
FAR = 'Far_Blinds'

# --- Numbers --------------------------------------------------------------------------------------------------------

PASS = (3640, 3880)                                     # x of the way from the cellar to the stairs, between two ribs
SIDE = 1950                                             # half width of the hall
L4, L3, L2 = 1200, 800, 400                             # floors, the lowest level is 0
X4, X3, X2, X1 = 700, 1800, 2900, 4000                  # where each level begins
FRONT, WALL = 5800, 5890                                # both sides of the wall with the window
ROOF = 2720
WINDOW, TALL = 1500, 1100                               # half its width, its height
DOOR = 1700                                             # y of the doors beside it: -DOOR leads out, +DOOR back in
RIBS = (1080, 1960, 2760, 3480, 4120, 4680, 5160, 5560)         # closer and closer towards the window

GALLERY = (1440, 1750)                                  # y of the galleries, with a minus on the left
RAMP = 1270                                             # y of the stairs that come back from them
CRANK_X = 5220
BOLT_X, BOLT_Y, BOLT_UP = 5655, 900, 1060
POST, SUNK = 4950, 113.6                                # x of Lever_Blinds, and how far it is below the floor before
HANDLE = 76                                             # its height, low: nothing of it stands in front of the blinds

SLATS, GAP = 28, 8.0                                    # plates of 1 m, the light comes through the gaps
OPENS = 14.0                                            # s

INNER, OUTER = 6084, 6400                               # x of the two lanes of stairs outside. The inner one keeps clear of the slabs on the wall, which come out to 5917
TOP = 1500                                              # the way across above the window
BALCONY = 500
END = 9200                                              # the pier ends here

# After Lever_Towers, in s. The music begins with the lever, its largest moment is at 70.4
SCREENS, WAKES, MACHINES, CARRIER = 0.4, planet.WAKE[0], planet.EDGE_AT, 96.0

SUNLIGHT = (255, 221, 176)
# A second, low part of the same light: only its lines reach over the desks and along the right wall as far as level 4. It has shadows. If the hall gets too expensive (bench 607), this is the first to go
LOW_SUN = True


def cable(group, a, b, thick=1.0):
    flat, n = math.dist(a[:2], b[:2]), max(1, math.ceil(math.dist(a, b) / 1500))
    for i in range(n):
        q = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
        p.add(group, 'SM_Cable', *q, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / n / 1000, thick, thick))


THIN = 20.0


def flush():
    """Nothing thinner than 20 cm is made of concrete: rails, frames and bars become painted steel. This is the last moment, prevent_flicker() knows only SM_Block."""
    for key in [k for k in p.batches if k[1] == 'SM_Block' and k[0] != CLIP and not k[0].startswith('Hall/Floor')]:
        rows = p.batches[key]
        thin = [q for q in rows if 100 * min(q[6]) < THIN]
        if thin:
            p.batches[key] = [q for q in rows if 100 * min(q[6]) >= THIN]
            p.batches.setdefault((key[0], 'SM_Center_Bar', key[2]), []).extend(thin)
    p.batches = {k: rows for k, rows in p.batches.items() if rows}
    type(p).flush(p)


p.flush = flush


def brackets(group, plane, places, z, deep, high=1.0):
    """Steel brackets under a ledge, `places`: y of each one, never at even distances"""
    for y in places:
        p.add(f'{group}/Brackets', 'SM_Center_Bracket', plane, y, z, scale=(deep / 100, 1.5, high * deep / 100))


def shelf(group, y0, y1, z, wide, places, rails=()):
    """A ledge along the front that is held by brackets instead of blocks of concrete"""
    p.block(group, WALL - 20, WALL + wide, y0, y1, z - 32, z)
    p.block(f'{group}/Edge', WALL + wide - 3, WALL + wide + 9, y0 + 3, y1 - 3, z - 44, z - 4, False)
    brackets(group, WALL - 4, places, z - 31, wide * 0.82)
    for a, b in rails:
        p.rail(f'{group}/Rail', WALL + wide - 9, a, WALL + wide - 9, b, z)


def stair(group, x, y, z, yaw, k=1.0):
    """At its lower end, `yaw` leads up. k 1: 500 up over 800, k 0.8: 400 up over 640. Always 300 wide."""
    p.add(group, 'SM_Stair', x, y, z - 0.5, yaw=yaw, scale=(k, 1.0, k), collide=True)


def mirrored(s, a, b):
    return sorted((s * a, s * b))


def tied(group, a, b, thick):
    """A rope with a steel socket and a pin at both ends. `a`, `b`: the middle of the pins, the plates that hold them are not made here."""
    far = math.dist(a, b)
    way = [(v - u) / far for u, v in zip(a, b)]
    yaw, pitch = math.degrees(math.atan2(way[1], way[0])), math.degrees(math.asin(way[2]))
    for end, s in ((a, 1), (b, -1)):
        p.add(f'{group}/Sockets', 'SM_Rise_Socket', *end, yaw=yaw if s > 0 else yaw + 180, pitch=s * pitch, scale=(thick,) * 3)
    inset = 40 * thick                                  # it ends inside of the socket
    cable(group, *([u + s * inset * w for u, w in zip(end, way)] for end, s in ((a, 1), (b, -1))), thick)


# --- 1. The shell of the hall -----------------------------------------------------------------------------------------

G = 'Hall/Floor'
HX0, HX1, HY = POST - 50, POST + 30, 46                 # the hole for the lever
for box in ((X1 - 50, HX0, -2000, 2000), (HX0, HX1, -2000, -HY), (HX0, HX1, HY, 2000), (HX1, 5851, -2000, 2000), (5851, 5869, -2000, -122), (5851, 5869, 122, 2000), (5869, WALL, -2000, 2000)):
    p.block(G, *box, -60, 0)
for box in ((HX0 - 20, HX0, -HY - 20, HY + 20), (HX1, HX1 + 20, -HY - 20, HY + 20), (HX0, HX1, -HY - 20, -HY), (HX0, HX1, HY, HY + 20)):
    p.block('Hall/Shaft', *box, -200, -59)
p.block('Hall/Shaft', HX0 - 20, HX1 + 20, -HY - 20, HY + 20, -220, -199)
for x0, x1, z in ((X4 - 50, X3, L4), (X3 - 40, X2, L3), (X2 - 40, X1, L2)):
    p.block(G, x0, x1, -2000, 2000, z - 50, z)
for x, z0, z1 in ((X3, L3, L4 - 50), (X2, L2, L3 - 50)):                                 # the steps between the levels
    p.block('Hall/Steps', x - 40, x, -2000, 2000, z0 - 50, z1)
SLIT = (118, 176)
p.block('Hall/Steps', X1 - 40, X1, -2000, 2000, 0, SLIT[0])
p.block('Hall/Steps', X1 - 40, X1, -2000, 2000, SLIT[1], L2 - 50)
for s in (-1, 1):
    p.block('Hall/Steps', X1 - 40, X1, *mirrored(s, 260, 2000), SLIT[0] - 1, SLIT[1] + 1)
for x, z in ((X3, L3), (X2, L2), (X1, 0)):              # in front of them ribs, boxes and pipes
    for i in range(17):
        y = -1360 + 170 * i
        if x == X1 and abs(y) < 330:
            continue
        p.block('Hall/Steps/Ribs', x - 1, x + 22, y - 11, y + 11, z, z + 348, False)
        if r.random() < 0.4:
            h = r.uniform(60, 170)
            low = z + r.uniform(30, 150)
            if h >= 84:
                low = min(low, z + 272 - h)                     # a niche ends below the long pipes
            deep, own = r.uniform(12, 19), random.Random(f'niche {x} {i}')
            if h < 84:                                      # a box: a door with hinges and a lever, and a pipe for its cables that goes up behind the others
                p.block('Hall/Steps/Boxes', x - 1, x + deep, y + 26, y + 144, low, low + h, False)
                p.block('Hall/Steps/Boxes', x + deep - 1, x + deep + 1.8, y + 31, y + 128, low + 5, low + h - 7, False)
                for k in (0.22, 0.72):
                    p.block('Hall/Steps/Ribs', x + deep - 1, x + deep + 3.4, y + 28, y + 35, low + h * k, low + h * k + 9, False)
                p.block('Hall/Steps/Pipes', x + deep - 1, x + deep + 5, y + 133, y + 138, low + h * 0.34, low + h * 0.34 + 21, False)
                at = y + own.uniform(44, 120)
                p.block('Hall/Steps/Pipes', x + 4, x + 10, at, at + 6, low + h, z + 345, False)
                p.block('Hall/Steps/Ribs', x - 1, x + deep + 3, y + 23, y + 147, low + h - 1, low + h + 4, False)
                continue
            p.block('Hall/Steps/Boxes', x - 1, x + 1.5, y + 26, y + 144, low, low + h, False)      # a niche: a deep frame, what is behind it lies in its shadow
            for a, b, c, d in ((y + 22, y + 148, low - 7, low + 1), (y + 22, y + 148, low + h - 1, low + h + 7), (y + 22, y + 30, low, low + h), (y + 140, y + 148, low, low + h)):
                p.block('Hall/Steps/Ribs', x - 1, x + 29 + 1.5 * (d - c < 9), a, b, c, d, False)
            lines, bars = own.choice((2, 3)), [low + h * q for q in (0.2, 0.76)]        # pipes that come up through here, held by two bars
            for k in range(lines):
                thick = own.choice((4.2, 5.4, 7.2))
                at = y + 85 + (30 if lines == 3 else 38) * (k - (lines - 1) / 2) + own.uniform(-3, 3)
                p.add('Hall/Steps/Risers', 'SM_Pipe', x + 14, at, low, scale=(thick / 60, thick / 60, h / 1000))
                for q in bars:
                    p.block('Hall/Steps/Pipes', x + 5, x + 15 + thick, at - thick - 1.5, at + thick + 1.5, q - 1.6, q + 1.6, False)
            for q in bars:
                p.block('Hall/Steps/Pipes', x, x + 6, y + 31, y + 139, q - 3.5, q + 3.5, False)
    p.block('Hall/Steps/Ribs', x - 1, x + 30, -1400, 1400, z + 344, z + 351, False)
    for k, h in enumerate((286, 306, 322)):
        if x != X1 or k:
            p.block('Hall/Steps/Pipes', x + 21, x + 31, -1395 + 60 * k, 1390 - 45 * k, z + h, z + h + 9, False)

for s in (-1, 1):                                       # side walls. On the left the stairs come in at the back, and below is the way to them
    y0, y1 = mirrored(s, SIDE, 2000)
    if s > 0:
        p.block('Hall/Walls', X4 - 50, WALL, y0, y1, -60, ROOF)
    else:
        p.block('Hall/Walls', PASS[1] + 20, WALL, y0, y1, -60, ROOF)
        p.block('Hall/Walls', X4 - 50, PASS[1] + 20, y0, y1, 262, L4 - 50)
        p.block('Hall/Walls', X4 - 50, PASS[0] - 20, y0, y1, -60, 262)
        p.block('Hall/Walls', X4 - 50, 740, y0, y1, L4 - 50, L4 + 262)
        p.block('Hall/Walls', 980, PASS[1] + 20, y0, y1, L4 - 50, L4 + 262)
        p.block('Hall/Walls', X4 - 50, PASS[1] + 20, y0, y1, L4 + 262, ROOF)
p.block('Hall/Walls', X4 - 50, X4, -2000, 2000, L4 - 50, ROOF)
# In the roof one slit is still open, up to a shaft with cold lamps. It goes over the ribs and past the rod of the globe
CX0, CX1, CY0, CY1, CTOP = 2050, 4560, 150, 236, ROOF + 420
p.block('Hall/Roof', X4 - 50, CX0, -2000, 2000, ROOF, ROOF + 60)
p.block('Hall/Roof', CX1, WALL, -2000, 2000, ROOF, ROOF + 60)
p.block('Hall/Roof', CX0, CX1, -2000, CY0, ROOF, ROOF + 60)
p.block('Hall/Roof', CX0, CX1, CY1, 2000, ROOF, ROOF + 60)
for y0, y1 in ((CY0 - 40, CY0), (CY1, CY1 + 40)):
    p.block('Hall/Shaft_Above', CX0 - 40, CX1 + 40, y0, y1, ROOF + 59, CTOP)
for x0, x1 in ((CX0 - 40, CX0), (CX1, CX1 + 40)):
    p.block('Hall/Shaft_Above', x0, x1, CY0, CY1, ROOF + 59, CTOP)
p.block('Hall/Shaft_Above', CX0 - 40, CX1 + 40, CY0 - 40, CY1 + 40, CTOP - 1, CTOP + 30)
x = CX0 + 20
while x < CX1 - 60:                                     # what crosses it, and the lamps between. Some are out, some fell a bit
    step = r.uniform(150, 420)
    p.block('Hall/Shaft_Above/Bars', x, x + 11, CY0 - 1, CY1 + 1, ROOF + 30 + r.uniform(0, 40), ROOF + 78 + r.uniform(0, 60), False)
    if x + step < CX1 and r.random() < 0.8:
        p.add('Hall/Shaft_Above', 'SM_LightStrip', x + step / 2 + 6, (CY0 + CY1) / 2, CTOP - 14, yaw=90, scale=(5.0, (step - 34) / 400, 1.0))
    x += step
for x in RIBS:
    p.add('Hall/Ribs', 'SM_Center_Rib', x, 0, 0, collide=True)
edges = [X4, *RIBS, FRONT]
for a, b in zip(edges, edges[1:]):                      # walls between the ribs
    x = (a + b) / 2
    floor = L4 if x < X3 else L3 if x < X2 else L2 if x < X1 else 0
    free = b - a - (100 if a == X4 or b == FRONT else 190)
    if free < 260:
        continue
    n = max(1, round((ROOF - floor) / 1000))
    k = (ROOF - floor) / n / 1000
    for i in range(n):
        for s in (-1, 1):
            if a == X4 and (s < 0 and i == 0):
                continue                                # the door to the stairs
            p.add('Hall/Panels', 'SM_Wall_Sand_Narrow_B' if i and i == n - 1 else 'SM_Wall_Sand_Narrow_A', x, s * SIDE, floor + 1000 * k * i, yaw=-90 * s, scale=(1, min(free, 620) / 500, k))
for i in range(7):                                      # the wall at the back
    if i != 3 and i != 1:
        p.add('Hall/Panels', 'SM_Wall_Sand_Narrow_A', X4, -1500 + 500 * i, L4 + 330, yaw=0, scale=(1, 0.96, 1.15))
for s in (-1, 1):                                       # long beams below the roof, with pipes
    p.block('Hall/Roof', X4, FRONT, *mirrored(s, 560, 640), ROOF - 190, ROOF, False)
    for k in range(3):
        p.block('Hall/Roof/Pipes', X4, FRONT, *mirrored(s, 690 + 42 * k, 690 + 42 * k + 24 - 4 * k), ROOF - 150 - 9 * k, ROOF - 128 - 9 * k, False)

# The wall with the window. The doors slide up between two skins
for s in (-1, 1):
    a, b = mirrored(s, WINDOW, DOOR - 120)
    p.block('Front', FRONT, WALL, a, b, -0.6, TALL)
    a, b = mirrored(s, DOOR + 120, 2000)
    p.block('Front', FRONT, WALL, a, b, -0.6, TALL)
    a, b = mirrored(s, DOOR - 121, DOOR + 121)
    p.block('Front', FRONT, 5824, a, b, 260, 560)
    p.block('Front', 5866, WALL, a, b, 260, 560)
    p.block('Front', FRONT, WALL, a, b, 560, TALL)
    for x0, x1 in ((FRONT - 26, FRONT + 1), (WALL - 1, WALL + 40)):                     # frames of the doors, and of the window
        for q in (DOOR - 146, DOOR + 120):
            a, b = mirrored(s, q, q + 26)
            p.block('Front/Frames', x0, x1, a, b, 0, 290)
        a, b = mirrored(s, DOOR - 150, DOOR + 150)
        p.block('Front/Frames', x0 - 2, x1 + 2, a, b, 262, 294, False)
    a, b = mirrored(s, WINDOW, WINDOW + 34)
    p.block('Front/Frames', FRONT - 30, FRONT + 1, a, b, 0, TALL + 40)
    p.block('Front/Frames', WALL - 1, WALL + 62, a, b, -30, TALL + 44)
p.block('Front', FRONT, WALL, -2000, 2000, TALL, ROOF)
p.block('Front/Frames', FRONT - 34, FRONT + 1, -1560, 1560, TALL, TALL + 46, False)
p.block('Front/Frames', WALL - 1, WALL + 66, -1560, 1560, TALL, TALL + 48, False)
for y in (-1700, 1700):
    p.add('Front/Panels', 'SM_Wall_Sand_Narrow_A', FRONT, y, 1170, yaw=180, scale=(1, 0.84, 1.45))
for i in range(6):
    p.add('Front/Panels', 'SM_Wall_Sand_Narrow_B', FRONT, -1250 + 500 * i, 1950, yaw=180, scale=(1, 0.98, 0.74))

# --- 2. The cellar ------------------------------------------------------------------------------------------------------

G = 'Cellar'
CY = 750
p.block(G, 0, X1 - 40, -800, 800, -60, 0)
for s in (-1, 1):
    a, b = mirrored(s, CY, 800)
    p.block(G, 0, X3 - 40, a, b, 0, L4 - 50)
    p.block(G, X3 - 40, X2 - 40, a, b, 0, L3 - 50)
    if s > 0:
        p.block(G, X2 - 40, X1 - 40, a, b, 0, L2 - 50)
    else:                                               # the way to the stairs
        p.block(G, X2 - 40, PASS[0], a, b, 0, L2 - 50)
        p.block(G, PASS[1], X1 - 40, a, b, 0, L2 - 50)
        p.block(G, *PASS, a, b, 260, L2 - 50)
p.block(G, 0, 40, -800, -120, 0, L4 - 50)               # the entrance
p.block(G, 0, 40, 120, 800, 0, L4 - 50)
p.block(G, 0, 40, -120, 120, 260, L4 - 50)
p.block(G, 0, X4 - 49, -800, 800, L4 - 50, L4 + 10)
for y in (-133, 120):
    p.block('Cellar/Frames', 39, 62, y, y + 13, 0, 274, False)
p.block('Cellar/Frames', 39, 64, -140, 140, 260, 282, False)
for x, top in ((X3 - 20, L3 - 50), (X2 - 20, L2 - 50)):                                 # they carry the levels
    for y in (-470, 0, 470):
        p.block('Cellar/Columns', x - 34, x + 34, y - 34, y + 34, 0, top)
        p.block('Cellar/Columns', x - 46, x + 46, y - 46, y + 46, 0, 24, False)
        p.block('Cellar/Columns', x - 48, x + 48, y - 48, y + 48, top - 60, top - 28, False)
    p.block('Cellar/Columns', x - 28, x + 28, -CY, CY, top - 30, top, False)
for x0, x1, top in ((40, X3 - 42, L4 - 50), (X3 - 40, X2 - 42, L3 - 50), (X2 - 40, X1 - 42, L2 - 50)):
    n = max(2, round((x1 - x0) / 270))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        p.block('Cellar/Beams', x - 13, x + 13, -CY, CY, top - 26 - 2 * (i % 2), top, False)
# Rows of cabinets, back to back. One walks around their ends
ROWS = ((760, -CY, 330), (1330, -330, CY), (2300, -CY, 330))
CABINET = 92
for k, (x, y0, y1) in enumerate(ROWS):
    n = int((y1 - y0 - 14) / CABINET)
    start = y0 + 7 if y0 == -CY else y1 - 7 - n * CABINET
    for i in range(n):
        y = start + CABINET * (i + 0.5)
        for turn, off in ((0, -56), (180, 56)):
            if r.random() < 0.93:
                p.add('Cellar/Cabinets', 'SM_Giant_Cabinet', x + off, y, 0, yaw=turn, collide=True)
            else:                                       # taken out, only its frame is left
                q0, q1 = sorted((x + off, x + (2 if turn == 0 else -2)))
                p.block('Cellar/Cabinets', q0, q1, y - 45, y + 45, 0, 9)
                p.block('Cellar/Cabinets', q0, q1, y - 45, y + 45, 196, 205)
                p.block('Cellar/Cabinets', x - 2, x + 2, y - 45, y + 45, 9, 197)
    top = L4 - 50 if x < X3 else L3 - 50
    z = 268 + 8 * k                                     # a tray above each row, from wall to wall, and from it the cables go up into the desks
    p.block('Cellar/Trays', x - 34, x + 34, -CY, CY, z, z + 3, False)
    for q in (-34, 31):
        p.block('Cellar/Trays', x + q, x + q + 3, -CY, CY, z, z + 12, False)
    for q in (-20, -8, 5, 17):
        cable('Cellar/Trays', (x + q, -CY - 4, z + 7), (x + q, CY + 4, z + 7), r.uniform(0.6, 1.1))
    for i in range(9):
        y = -640 + 160 * i + r.uniform(-30, 30)
        for q in range(r.randint(1, 4)):
            cable('Cellar/Risers', (x - 22 + 13 * q, y + 5 * q, z + 4), (x - 22 + 13 * q, y + 5 * q, top + 4), r.uniform(0.5, 1.2))
    for y in (-560, 0, 560):
        p.block('Cellar/Trays', x - 3, x + 3, y - 3, y + 3, z, top + 2, False)
for y, low in ((-704, 96), (-640, 150), (700, 90)):      # they come down from the ceiling and go into the wall
    p.add('Cellar/Pipes', 'SM_Pipe', X1 - 97, y, low, yaw=180, scale=(0.35, 0.35, (L2 - 49 - low) / 1000), collide=True)
    p.add('Cellar/Pipes', 'SM_Shaft_Elbow', X1 - 97, y, low, yaw=180, roll=180, scale=(0.35, 0.35, 0.35), collide=True)
p.block('Cellar/Slit', X1 - 62, X1 - 39, -262, 262, SLIT[1], SLIT[1] + 16, False)
p.block('Cellar/Slit', X1 - 70, X1 - 39, -262, 262, SLIT[0] - 14, SLIT[0], False)

# To the stairs on the left, and up beside the hall
G = 'Stairwell'
p.block(G, *PASS, -2001, -800, -60, -0.6)
p.block(G, PASS[0] - 50, PASS[0], -SIDE, -800, -60, 350)
p.block(G, PASS[1], PASS[1] + 50, -SIDE, -800, -60, 350)
p.block(G, PASS[0] - 50, PASS[1] + 50, -SIDE, -800, 262, 349)
S0, S1 = -2350, -2000
p.block(G, 620, 3980, S0 - 50, S0, -60, 1600)
p.block(G, 3930, 3980, S0, S1, -60, 800)
p.block(G, 620, X4, S0, S1, 700, 1600)
p.block(G, 3240, 3930, S0, S1, -60, 0)                  # landings
p.block(G, 2440, 2622, S0, S1, 350, 400)
p.block(G, 1620, 1802, S0, S1, 750, 800)
p.block(G, X4 - 1, 982, S0, -1949, L4 - 50, L4 - 0.6)
for x, z in ((3260, 0), (2440, 400), (1620, 800)):
    stair(G, x, -2175, z, 180, 0.8)
p.block(G, 2500, 3930, S0, S1, 760, 810)                # the ceiling goes up in steps as well
p.block(G, 2450, 2500, S0, S1, 760, 1210)
p.block(G, 1680, 2500, S0, S1, 1160, 1210)
p.block(G, 1630, 1680, S0, S1, 1160, 1610)
p.block(G, 620, 1680, S0, S1, 1560, 1610)
for k in range(2):
    p.block('Stairwell/Pipes', 2502, 3932, S1 - 14 - 3 * k, S1 + 1, 700 - 34 * k, 720 - 34 * k, False)
for x, top in ((3560, 760), (3000, 760), (2560, 760), (2120, 1160), (1740, 1160), (1300, 1560), (860, 1560)):
    p.block('Stairwell/Ribs', x - 16, x + 16, S0, S1, top - 34, top, False)
    for y0, y1 in ((S0 - 1, S0 + 16), (S1 - 16, S1 + 1)):
        if x == 860 and y0 > S0:
            continue                                        # there is the door to the highest level
        p.block('Stairwell/Ribs', x - 14, x + 14, y0, y1, top - 330 if x > 900 else L4, top - 30, False)         # solid, one gets caught on them

# --- 3. Desks and railings ------------------------------------------------------------------------------------------------

screens, kinds = {}, {}


def desk(level, x, y, z, alive=0.8, chair=0.5):
    """A console with two monitors. `level`: the row of screens that wakes up with it. Some never do."""
    turn, before = r.uniform(-1.4, 1.4), kinds.get(level)
    p.add('Desks', 'SM_Giant_Console', x, y, z, yaw=turn, collide=True)
    for across in (-42, 42):
        if r.random() < 0.10:
            continue                                    # somebody needed it elsewhere
        yaw = turn + across * 0.14 + r.uniform(-3, 3)
        at = x + 50, y + across, z + 121
        p.add('Desks', 'SM_Giant_Monitor', *at, yaw=yaw)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        p.add('Desks', 'SM_Giant_Screen_Dead', at[0] - c, at[1] - s, at[2], yaw=yaw)
        if r.random() < alive:
            kinds[level] = before = r.choice([k for k in (0, 1, 1, 2, 2) if k != before])                  # never the same next to each other
            screens.setdefault((level, before), []).append(((at[0] - 2.3 * c, at[1] - 2.3 * s, at[2]), yaw, 1.0))
    if r.random() < chair:
        p.add('Desks', 'SM_Chair', x - r.uniform(46, 88), y + r.uniform(-34, 34), z, yaw=r.uniform(-60, 60), collide=True)


def display(level, kind, x, y, z, yaw, size):
    """A large one on a wall, with a frame. It faces -X at yaw 0, like the small ones."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    p.add('Desks/Displays', 'SM_Giant_Screen_Dead', x, y, z, yaw=yaw, scale=(1, size, size))
    p.turned('Desks/Displays', x + 7 * c, y + 7 * s, z + 17 * size + 9, 12, 54 * size + 26, 34 * size + 18, yaw, collide=False)
    screens.setdefault((level, kind), []).append(((x - 1.6 * c, y - 1.6 * s, z), yaw, size))


for name, x, z, places in (                             # groups with gaps, never a full row
        ('4', X3 - 130, L4, (-1290, -1100, -910, -500, -310, -120, 300, 490, 900)), ('3', X2 - 130, L3, (-1080, -890, -480, -290, 90, 280, 470, 900, 1090)),
        ('2', X1 - 130, L2, (-1040, -850, -400, -210, 190, 380, 800, 990)), ('1', 5300, 0, (-1060, -870, -680, 680, 870, 1060))):
    for i, y in enumerate(places):
        half = 'a' if (y < 0) == (name in '42') else 'b'                                # the half that is passed first
        desk(f'{name}{half}' if name != '1' else '1', x, y + r.uniform(-5, 5), z, 0.72 if name != '1' else 0.9)
for y, kind in ((-470, 2), (0, 0), (470, 1)):           # above the window, for everybody to see. They come on with the first bolt and stay
    display('front', kind, FRONT - 60, y, 1610, 0, 7.6)
    for q in (-150, 150):
        p.block('Desks/Displays', FRONT - 54, FRONT + 1, y + q - 9, y + q + 9, 1490, 1730, False)

for wall_x, desks_x, z, across in ((X4, X3 - 130, L4, (-705, 395)), (X3, X2 - 130, L3, (-685, 685)), (X2, X1 - 130, L2, (-625, 595)), (X1, 5300, 0, (-775, 775))):
    p.duct('Ducts', desks_x - 175, -1560, desks_x - 175, 1230, z)
    for y in across:
        p.duct('Ducts', wall_x + 6, y, desks_x - 209, y, z)
        p.duct('Ducts', desks_x - 141, y, desks_x + 24, y, z)       # and on to the desks

p.rail('Rails', X3 - 9, -1660, X3 - 9, 1240, L4)
p.rail('Rails', X3 - 9, 1562, X3 - 9, 1660, L4)
p.rail('Rails', X2 - 9, -1430, X2 - 9, 1750, L3)
p.rail('Rails', X1 - 9, -1110, X1 - 9, 1430, L2)
p.rail('Rails', X1 - 9, -1750, X1 - 9, -1430, L2)
stair('Stairs', X3 + 640, 1400, L3, 180, 0.8)           # level 4 to 3

# --- 4. Galleries, cranks, bolts --------------------------------------------------------------------------------------------

for s, z, first in ((-1, L3, X2), (1, L2, X1)):
    g = 'Gallery_Left' if s < 0 else 'Gallery_Right'
    y0, y1 = mirrored(s, GALLERY[0], SIDE)
    p.block(g, first - 1, 5320, y0, y1, z - 34, z - 0.6)
    y0, y1 = mirrored(s, RAMP - 160, GALLERY[0] + 1)
    p.block(g, 5098, 5320, y0, y1, z - 34, z - 0.6)
    stair(g, 4460, s * RAMP, z - 400, 0, 0.8)
    n = 5 if s < 0 else 3
    for i in range(n):                                  # it is held by the wall
        x = first + 330 + (5250 - first - 330) * i / (n - 1)
        x += 60 if min(abs(x - q) for q in RIBS) < 90 else 0
        x += 40 if i % 3 == 1 else -30 if i % 3 == 2 else 0
        x += 70 if min(abs(x - q) for q in RIBS) < 95 else 0
        deep = SIDE - GALLERY[0] - 14
        p.add(f'{g}/Arms', 'SM_Center_Bracket', x, s * SIDE, z - 33, yaw=-90 * s, scale=(deep / 100, 1.4, 0.72 * deep / 100))
    p.rail(f'{g}/Rail', first + 2, s * (GALLERY[0] + 9), 5098, s * (GALLERY[0] + 9), z)
    p.rail(f'{g}/Rail', 5311, s * (RAMP - 160), 5311, s * 1750, z)
    p.rail(f'{g}/Rail', 5102, s * (RAMP - 151), 5311, s * (RAMP - 151), z)
    for x in (5120, 5290):                              # the end stands on two posts
        p.block(f'{g}/Posts', x - 14, x + 14, *mirrored(s, RAMP - 140, RAMP - 112), 0, z - 33)
        p.block(f'{g}/Posts', x - 24, x + 24, *mirrored(s, RAMP - 150, RAMP - 102), 0, 16, False)
p.block('Gallery_Left', X1 - 1, 4462, -RAMP - 155, -RAMP + 155, L2 - 34, L2 - 0.6)      # from the stairs over to level 2
for y in (-RAMP - 146, -RAMP + 146):
    p.rail('Gallery_Left/Rail', X1 + 2, y, 4458, y, L2)
for y in (-RAMP - 130, -RAMP + 130):
    p.block('Gallery_Left/Posts', 4420, 4446, y - 13, y + 13, 0, L2 - 33)

for i, s in enumerate((-1, 1)):
    z = L3 if s < 0 else L2
    y = s * 1600
    p.add('Bolts', 'SM_Wheel_Gearbox', CRANK_X + 70, y, z, yaw=180, collide=True)
    m = p.mover(f'Blinds_Bolt_{i}', 'SM_Center_Bolt', BOLT_X, s * BOLT_Y, 40, (0, 0, BOLT_UP), 120, sounds='weight', sound_radius=5000.0)
    rope = p.single(f'Blinds_Bolt_Rope_{i}', 'SM_Cable', BOLT_X, s * BOLT_Y, 40 + 1048, pitch=90, scale=((2660 - 1088) / 1000, 2.6, 2.6))
    p.attach(rope, m)                                   # its upper end goes up through the roof
    p.block('Bolts/Wheel', BOLT_X - 50, BOLT_X + 50, *mirrored(s, BOLT_Y - 44, BOLT_Y - 34), 2560, ROOF, False)
    p.block('Bolts/Wheel', BOLT_X - 50, BOLT_X + 50, *mirrored(s, BOLT_Y + 34, BOLT_Y + 44), 2560, ROOF, False)
    p.add('Bolts/Wheel', 'SM_Crane_Sheave', BOLT_X - 100, s * BOLT_Y, 2620)
    cable('Bolts', (CRANK_X + 60, y, z + 150), (BOLT_X - 196, s * (BOLT_Y + 8), 2600), 2.2)
    for q in (-39, 31):                                 # it runs in these, only above the window. Below it stands in a socket
        p.block('Bolts/Guides', BOLT_X - 9, BOLT_X + 19, s * BOLT_Y + q, s * BOLT_Y + q + 8, TALL + 24, 2230, False)
    for q in (TALL + 60, 1640, 2190):
        for e in (-60, 34):
            p.block('Bolts/Guides', BOLT_X + 2, FRONT + 1, s * BOLT_Y + e, s * BOLT_Y + e + 26, q, q + 30, False)
    p.block('Bolts/Socket', BOLT_X - 30, BOLT_X + 30, s * BOLT_Y - 46, s * BOLT_Y + 46, 0, 38)
    p.light_row(f'Row_Bolt_{i}', [(POST - 78, -24 + 48 * i, 2.6, 180)], fix=None, length=38, high=0.22, interval=0.1, thud=True, power_sound='Power_Up' if i else 'None', max_lights=0)
    crank = p.crank(f'Blinds_Crank_{i}', CRANK_X, y, z + 110, 180, driven=L(f'Blinds_Bolt_{i}'), turns=5, rows=[
        (L('Blinds_Relay'), ACT.POWER_ON, 0.4), (L(f'Row_Hall_{i}'), ACT.POWER_ON, 0.6), *([] if i else [(L(f'Row_Screens_front_{k}'), ACT.POWER_ON, 1.0 + 0.4 * k) for k in range(3)])])

post = p.mover('Blinds_Post', 'SM_Center_Post', POST, 0, -SUNK, (0, 0, SUNK), 38, sounds='lift', acceleration=30.0, sound_radius=6000.0)
p.mover('Blinds_Cover', 'SM_Center_Bar', POST - 10, 0, 1.9, (0, 108, 0), 40, sounds='lift', scale=(0.86, 0.98, 0.032), acceleration=40.0, sound_radius=4000.0)   # stays open
p.relay('Blinds_Relay', POST, 0, -120, 2, [(L('Blinds_Cover'), ACT.MOVE_TO_END, 0.8), (L('Blinds_Post'), ACT.MOVE_TO_END, 4.2)], lamps=['Row_Bolt_0', 'Row_Bolt_1'])
for x0, x1, y0, y1 in ((HX0 - 16, HX0, -HY - 16, HY + 16), (HX1, HX1 + 16, -HY - 16, HY + 16), (HX0, HX1, -HY - 16, -HY), (HX0, HX1, HY, HY + 16)):
    p.block('Bolts/Hatch', x0, x1, y0, y1, -3, 1.4, False)

# --- 5. The blinds ----------------------------------------------------------------------------------------------------------

blinds = p.spawn(unreal.StratumBlinds, 'Blinds_Window', f'{p.tag}/Mechanisms', 5735, 0, TALL / 2 + 1, 180)
p.put(blinds, slats=SLATS, slat_mesh=p.mesh('SM_Center_Slat'), slat_size=unreal.Vector(5, TALL - 8, 100), overlap=-GAP, vertical=True, open_angle=82.0, gather=True, open_time=OPENS, wave_time=6.0,
      loop_volume=1.2, sound_radius=9000.0)
for z0, z1 in ((0, 3), (TALL + 2, TALL + 26)):          # rails they run in
    for x in (5726, 5738):
        p.block('Front/Track', x, x + 6, -1560, 1560, z0, z1, False)

gate = p.mover('Blinds_Gate', 'SM_Center_Gate', 5860, 0, 0, (0, 0, -112), 50, sounds='door', acceleration=60.0)
p.rail('Front/Rail', 5860, -WINDOW, 5860, -128, 0)
p.rail('Front/Rail', 5860, 128, 5860, WINDOW, 0)

# --- 6. Far away --------------------------------------------------------------------------------------------------------------

p.far_tag = FAR
EYE, KM = planet.EYE, planet.KM
SEEN_FROM = (EYE, (-43000, 0, 2500), (0, 0, 0), (END + 1000, 0, 165), (11000, 6500, 42000), (9000, -3000, -6000))      # also from the places before and after
folds, wakes = [], []


def far(name, at=(0, 0, 0), rotation=None, wake=True, folded=True, scale=None, mesh=None):
    """One of the meshes of build_kit_planet.py, folded away and dark. The boxes around them are not where they are drawn: they have to be large enough to contain whoever looks."""
    label = p.name_of(name)
    a = p.spawn(unreal.StaticMeshActor, label, f'{p.tag}/Far', *at, rotation=rotation, scale=scale)
    p.scenery.remove(a)                                 # the faders need it
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(p.mesh(f'SM_Planet2_{mesh or name}'))
    quiet(c)
    for i, value in enumerate((0.0, 1.0 if folded else 0.0)):
        c.set_default_custom_primitive_data_float(i, value)
    if name != 'Far_Veil':
        box, k_ = p.mesh(f'SM_Planet2_{mesh or name}').get_bounds(), scale[0] if scale else 1.0
        o, e = box.origin * k_, box.box_extent * k_
        # A turned box is at most as thin as its smallest side
        low = min(e.x, e.y, e.z) if rotation else None
        away = [max(abs(q[k] - at[k] - (0 if rotation else v)) for q in SEEN_FROM) for k, v in enumerate((o.x, o.y, o.z))]
        if rotation:
            need = (math.hypot(*away) + math.hypot(o.x, o.y, o.z)) / max(low, 1.0)
        else:
            need = max(d / max(v, 1.0) for d, v in zip(away, (e.x, e.y, e.z)))
        c.set_editor_property('bounds_scale', float(max(1.0, 1.15 * need)))
    folds.append((name, a, 1.0 if folded else 0.0))
    if wake:
        wakes.append((name, a))
    return a


far('Far_Ground')
for name in ('Far_Roads', 'Far_Towns', 'Far_Roads_Cold', 'Far_Towns_Cold', 'Far_Lights', 'Far_Runs'):
    far(name)
for name in ('Far_Sky', 'Far_Towers', 'Far_Threads', 'Far_Lamps', 'Far_Cage', 'Far_Wall', 'Far_Machines'):
    far(name, wake=False)
far('Far_Veil', (WALL - 12, 0, TALL / 2), wake=False, folded=False, scale=(1, 2 * WINDOW / 100, TALL / 100))


def seated(frame):
    x, y, z = (unreal.Vector(*v) for v in frame)
    return unreal.MathLibrary.make_rotation_from_axes(x, y, z)


machines = []


def machine(i, turn):
    """Turns around its own Z axis. What one sees hangs on a drifter that is as small as a brick, because only a mesh of its own can get its light from a fader."""
    km, frame = planet.on_site(i)
    at, rotation = [EYE[k] + KM * km[k] for k in range(3)], seated(frame)
    label = p.name_of(f'Drive_Arm_{i}')
    d = p.drifter(label, 'SM_Block', *at, turn=turn, rotation=rotation)
    p.scenery.remove(d)
    p.put(d, powered=False, start_time=6.0)
    reach = planet.SITES[i][2]
    for a in (far(f'Far_Arm_{i}', at, rotation, wake=False, scale=(reach, reach, reach), mesh='Far_Arm'), far(f'Far_Arm_Lamps_{i}', at, rotation)):
        a.root_component.attach_to(d.get_editor_property('mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
    machines.append(label)


for i in range(planet.MOVING):
    machine(i, (2.6, -1.8, 3.4, -3.0, 1.6, 2.2)[i % 6])
p.far_tag = None

unfold, wake = [], []
for name, a, start in folds:
    f = p.spawn(unreal.StratumFader, p.name_of(f'Fold_{name}'), f'{p.tag}/Mechanisms', 6200, 0, 400)
    p.put(f, data_index=1, time=0.1, **{'from': start, 'to': 1.0 - start})
    p.link(f, target=L(a.get_actor_label()))
    unfold.append((L(f.get_actor_label()), ACT.POWER_ON, 0.0))
for name, a in wakes:                                   # one number for everything, so all lights belong together
    f = p.spawn(unreal.StratumFader, p.name_of(f'Wake_{name}'), f'{p.tag}/Mechanisms', 6900, 2600, 900)
    p.put(f, data_index=0, time=planet.WAKE[1] - planet.WAKE[0], start_sound='Wake' if name == 'Far_Ground' else 'None')
    p.link(f, target=L(a.get_actor_label()))
    wake.append((L(f.get_actor_label()), ACT.POWER_ON, WAKES))
for i, (sound, x, y, z) in enumerate((('Structure_Groan_1', 9500, 5200, -800), ('Structure_Groan_3', 8800, -2600, 1500))):       # what one hears of the machines, a number that no material reads
    f = p.spawn(unreal.StratumFader, p.name_of(f'Groan_{i}'), f'{p.tag}/Mechanisms', x, y, z)
    p.put(f, data_index=6, time=0.1, start_sound=sound)
    p.link(f, target=L(p.name_of('Far_Wall')))
    wake.append((L(f.get_actor_label()), ACT.POWER_ON, MACHINES + 5.6 * i))
music = p.spawn(unreal.StratumMusicMoment, 'Blinds_Music', f'{p.tag}/Mechanisms', 6900, 2600, 700)
p.put(music, music='Music_Planet', volume=1.0, fade_in=0.0, duck=0.65)

# --- 7. Levers -----------------------------------------------------------------------------------------------------------------

p.bounce('Blinds', 10.0, POST, 0, 300)                  # as long as the blinds need to open
lever = p.lever('Lever_Blinds', POST - 13, 0, HANDLE - SUNK, 180, [
    *unfold, (L('Blinds_Window'), ACT.POWER_ON, 0.5), (L('Bounce_Blinds'), ACT.POWER_ON, 1.0), (L('Row_Out'), ACT.POWER_ON, OPENS - 1.0), (L('Blinds_Globe'), ACT.POWER_ON, 3.0),
    (L('Blinds_Post'), ACT.MOVE_TO_START, 3.0)])         # it goes back into the floor, else it stands in front of everything
p.attach(lever, post)

LX, LY = 7362, 2080                                     # at the railing, to the left of the pit and as low as the railing: nothing of it stands in front of the planet
SEE = (7290, 2620)                                      # where one sees most of it
p.block('Outside/Lever', LX, LX + 20, LY - 14, LY + 14, BALCONY, BALCONY + 104)
p.block('Outside/Lever', LX - 12, LX + 21, LY - 26, LY + 26, BALCONY, BALCONY + 8, False)
for q in (-20, 16):                                     # plates that hold it, and bolts
    p.block('Outside/Lever/Plates', LX - 1, LX + 19, LY + q, LY + q + 4, BALCONY + 7, BALCONY + 34, False)
    p.block('Outside/Lever/Plates', LX - 9, LX - 5, LY + q, LY + q + 4, BALCONY + 7, BALCONY + 10.5, False)
p.block('Outside/Lever/Plates', LX - 2.4, LX + 1, LY - 11, LY + 11, BALCONY + 42, BALCONY + 66, False)                 # a lid
# What it is connected to: a box beside it, lower than the railing, and lines from there along the edge into the wall
p.block('Outside/Lever/Box', LX - 14, LX + 16, LY - 92, LY - 40, BALCONY + 10, BALCONY + 62)
p.block('Outside/Lever/Box', LX - 16, LX + 18, LY - 94, LY - 38, BALCONY + 61, BALCONY + 65, False)
p.block('Outside/Lever/Plates', LX - 16.5, LX - 13, LY - 88, LY - 44, BALCONY + 14, BALCONY + 58, False)
p.block('Outside/Lever/Plates', LX - 19, LX - 16, LY - 54, LY - 50, BALCONY + 30, BALCONY + 42, False)
for q in (-88, -48):
    p.block('Outside/Lever/Plates', LX - 10, LX + 12, LY + q, LY + q + 4, BALCONY - 1, BALCONY + 11, False)
for i, h in enumerate((22, 32, 42)):
    p.add('Outside/Lever/Lines', 'SM_Cable', LX + 4 - 4 * (i % 2), LY - 41, BALCONY + h, yaw=90, scale=(0.028, 0.42, 0.42))
for i in range(3):
    x, y = LX - 6 + 8 * i, 1960 + 6.5 * i
    p.add('Outside/Lever/Lines', 'SM_Cable', x, y, BALCONY + 2.6, yaw=90, scale=((LY - 90 - y) / 1000, 0.4, 0.4))
    p.add('Outside/Lever/Lines', 'SM_Cable', WALL + 20, y, BALCONY + 2.6, scale=((x + 2 - WALL - 20) / 1000, 0.4, 0.4))
for x in range(6020, LX - 60, 220):
    p.block('Outside/Lever/Plates', x, x + 5, 1955, 1979, BALCONY - 1, BALCONY + 5.6, False)
p.lever('Lever_Towers', LX, LY, BALCONY + 80, 180, [
    (L('Blinds_Music'), ACT.POWER_ON, 0.0), (L('Row_Hall_2'), ACT.POWER_ON, SCREENS + 0.6), *((L(f'Row_Screens_last_{k}'), ACT.POWER_ON, SCREENS + 0.3 * k) for k in range(3)), *wake,
    (L('Blinds_Contact'), ACT.MOVE_TO_END, 0.3), (L('Row_Thread_Blinds'), ACT.POWER_ON, MACHINES + 3.0),
    *((L(name), ACT.POWER_ON, MACHINES + 0.8 * i) for i, name in enumerate(machines)),
    (L('Blinds_Gate'), ACT.MOVE_TO_END, 2.0), (L('Row_In'), ACT.POWER_ON, 3.0), (L('Row_Pier'), ACT.POWER_ON, 5.0),
    (L('Carrier_Rise'), ACT.MOVE_TO_END, CARRIER)])     # half a town comes up past the balcony. Belongs to `rise`

# The line of docs/spoilers/REASON.md ends above the sphere on the balcony, one piece is missing. The lever closes it: then the line is live, from here back towards home
p.thread('Blinds', 'Row_Thread_Blinds', start=(5985, 2085, 1010), interval=0.9)
TX, TY = 5985, 2085
for z0, z1, wide in ((985, 1012, 74), (968, 986, 58), (806, 824, 58), (732, 807, 96)):                  # both sides of the gap, the lower one stands on the plate of the sphere
    p.block('Thread/Box', WALL - 4 if wide > 60 else TX - wide / 2, TX + wide / 2, TY - wide / 2, TY + wide / 2, z0, z1, collide=False)
for z in (948, 832):                                                                                   # the rail on which the contact waits beside it
    p.block('Thread/Box', TX - 6, TX + 6, TY + 20, TY + 150, z - 5, z + 5, collide=False)
p.block('Thread/Box', WALL - 4, TX + 8, TY + 140, TY + 156, 820, 960, collide=False)
contact = p.mover('Blinds_Contact', 'SM_Block', TX, TY + 104, 896, (0, -104, 0), 120, sounds=None, scale=(0.26, 0.4, 1.5), acceleration=300.0, stop_sound='Power_Up', sound_radius=2500.0)
contact.get_editor_property('moving_mesh').set_material(0, place_lib.lib.load_asset(f'{place_lib.KIT}/M_Thread_Copper'))

# --- 8. In front of the hall -------------------------------------------------------------------------------------------------------

for k, (z, h) in enumerate(((-2000, 970), (-1030, 970), (-60, 1160), (1100, 1150), (2250, 1150))):       # the front, with the holes for window and doors
    for i in range(8):
        y = -3500 + 1000 * i
        if k != 2 or abs(y) > 2000:
            p.add('Outside/Front', rp.wall_name('sand', i, k), WALL, y, z, scale=(0.6, 1, h / 1000), collide=True)
p.block('Outside/Front', WALL - 62, WALL - 1, -2002, 2002, -90, -59)


def landing(group, y0, y1, z, x1=6560, rails=(), braces=True):
    """A plate that comes out of the front, with beams below it."""
    p.block(group, WALL - 10, x1, y0, y1, z - 34, z)
    for y in (y0 + 40, y1 - 40):
        p.block(f'{group}/Beams', WALL - 10, x1 - 14, y - 13, y + 13, z - 74, z - 33, False)
        if braces:
            p.turned(f'{group}/Beams', WALL + 235, y, z - 262, 660, 22, 24, 0, pitch=40, collide=False)
    p.block(f'{group}/Beams', x1 - 40, x1 - 12, y0 + 8, y1 - 8, z - 66, z - 33, False)
    for a, b, c, d in rails:
        p.rail(f'{group}/Rail', a, b, c, d, z)


# Left: up in two lanes
G = 'Outside/Left'
shelf(G, -2700, -1440, 0, 360, (-2590, -2290, -1905, -1510), rails=[(-2700, -1440)])
p.rail(f'{G}/Rail', WALL + 30, -1449, 6241, -1449, 0)
stair(G, INNER, -2700, 0, -90)
landing(G, -3860, -3500, 500, rails=[(WALL + 30, -3851, 6551, -3851), (6551, -3851, 6551, -3500)])
stair(G, OUTER, -3500, 500, 90)
landing(G, -2700, -2340, 1000, rails=[(WALL + 30, -2349, 6551, -2349), (6551, -2349, 6551, -2700)], braces=False)
stair(G, INNER, -2700, 1000, -90)
landing(G, -3860, -3500, TOP, rails=[(WALL + 30, -3851, 6551, -3851), (6551, -3851, 6551, -3500)], braces=False)
p.block(G, 6280, 6520, -3501, -1700, TOP - 30, TOP - 0.6)                                # over to the window
p.block(G, WALL - 10, 6520, -1701, -1459, TOP - 32, TOP - 0.3)
for y in (-2560, -2060, -1580):
    p.block(f'{G}/Beams', WALL - 10, 6500, y - 14, y + 14, TOP - 76, TOP - 29, False)
for x in (6300, 6486):
    p.block(f'{G}/Beams', x, x + 16, -3490, -1470, TOP - 58, TOP - 29, False)
p.rail(f'{G}/Rail', 6511, -3500, 6511, -1468, TOP)
p.rail(f'{G}/Rail', 6289, -2690, 6289, -1700, TOP)
p.rail(f'{G}/Rail', 6511, -1468, 6156, -1468, TOP)
p.rail(f'{G}/Rail', WALL + 30, -1692, 6280, -1692, TOP)

for y, k in ((-3180, 2.2), (-3285, 1.4)):               # two of the loose ropes from the tower (Towers/Foot_Ropes of place_rise.py) were tied to it, outside of the railing
    p.block(f'{G}/Holders', 6498, 6638, y - 12 * k - 4, y + 12 * k + 4, TOP - 62, TOP - 32, False)
    for q in (-1, 1):
        p.block(f'{G}/Holders', 6604 - 9 * k, 6604 + 9 * k, *sorted((y + q * 6 * k, y + q * 8.4 * k)), TOP - 33, TOP + 7 * k, False)
        p.block(f'{G}/Holders', 6518, 6604 - 9 * k + 1, *sorted((y + q * 6.4 * k, y + q * 8 * k)), TOP - 33, TOP - 20, False)

# Across, above the window. Somebody has taken two pieces out of it
G = 'Outside/Top'
shelf(G, -1460, -560, TOP, 260, (-1350, -1010, -640), rails=[(-1460, -960)])
shelf(G, -300, 560, TOP - 40, 260, (-215, 190, 470), rails=[(-80, 330)])
shelf(G, 820, 2302, TOP, 310, (900, 1330, 1610, 2190), rails=[(1180, 2300)])
for y0, y1, z in ((-560, -300, TOP), (560, 820, TOP)):  # what is left of them: rods in the wall
    for q in (0.3, 0.7):
        y = y0 + (y1 - y0) * q
        p.block(f'{G}/Broken', WALL - 10, WALL + r.uniform(16, 38), y - 3, y + 3, z - 20, z - 14, False)

# Right: down to the balcony, and from there to the lowest level
G = 'Outside/Right'
stair(G, INNER, 3100, 1000, -90)
landing(G, 3100, 3460, 1000, rails=[(WALL + 30, 3451, 6551, 3451), (6551, 3451, 6551, 3100)], braces=False)
stair(G, OUTER, 2300, 500, 90)
stair(G, INNER, 3100, 0, -90)
p.block(G, WALL - 10, 6560, 1440, 2301, -40, 0)
p.block(G, 6240, 6560, 2300, 3101, -40, -0.4)
landing(G, 3100, 3460, 0, rails=[(WALL + 30, 3451, 6551, 3451), (6551, 3451, 6551, 1449)])
p.rail(f'{G}/Rail', WALL + 30, 1449, 6551, 1449, 0)
for y in (1500, 2240):
    p.block(f'{G}/Beams', WALL - 10, 6546, y - 13, y + 13, -84, -39, False)
    p.turned(f'{G}/Beams', WALL + 235, y, -272, 660, 22, 24, 0, pitch=40, collide=False)
G = 'Outside/Balcony'
BX = 7400
p.block(G, WALL - 10, BX, 1940, 2300, BALCONY - 40, BALCONY)
p.block(G, 6558, BX, 2299, 3460, BALCONY - 40.6, BALCONY - 0.6)
for y in (1990, 3400):
    p.block(f'{G}/Beams', WALL - 10, BX - 20, y - 17, y + 17, BALCONY - 92, BALCONY - 39, False)
for y in (2450, 2900):
    p.block(f'{G}/Beams', 6570, BX - 20, y - 13, y + 13, BALCONY - 74, BALCONY - 39, False)
for x in (6600, 7360):
    p.block(f'{G}/Beams', x, x + 26, 1950, 3450, BALCONY - 82, BALCONY - 39, False)
for s, edge in ((-1, 1940), (1, 3460)):                 # it hangs on two ropes, outside of the railing: a beam comes out below the floor, and two plates on it hold the pin
    y = edge + s * 52
    tied(f'{G}/Rods', (BX - 34, y, BALCONY - 34), (WALL + 58, y, 2660), 3.0)
    p.block(f'{G}/Rods', BX - 66, BX - 2, *sorted((edge - s * 24, y + s * 32)), BALCONY - 96, BALCONY - 62, False)
    p.block(f'{G}/Rods', BX - 60, BX - 8, *sorted((edge - s * 20, edge + s * 4)), BALCONY - 63, BALCONY - 44, False)
    p.block(f'{G}/Rods', WALL - 6, WALL + 32, y - 62, y + 62, 2560, 2760, False)
    for q in (-25, 25):
        p.block(f'{G}/Rods', BX - 58, BX - 10, y + q - 4, y + q + 4, BALCONY - 63, BALCONY - 14, False)
        p.block(f'{G}/Rods', WALL + 30, WALL + 80, y + q - 4, y + q + 4, 2634, 2686, False)
        for e in (-78, 78):
            p.block(f'{G}/Rods', WALL + 31, WALL + 36, y + 1.9 * q - 6, y + 1.9 * q + 6, 2660 + e - 6, 2660 + e + 6, False)
p.rail(f'{G}/Rail', WALL + 30, 1949, BX - 9, 1949, BALCONY)
p.rail(f'{G}/Rail', BX - 9, 1949, BX - 9, 3451, BALCONY)
p.rail(f'{G}/Rail', BX - 9, 3451, 6569, 3451, BALCONY)
p.rail(f'{G}/Rail', 6569, 3451, 6569, 2300, BALCONY)

# The pier
G = 'Outside/Pier'
k = (END - WALL + 20) / 3
for i in range(3):
    p.add(G, 'SM_Walkway', WALL - 20 + k * i, 0, -0.5, scale=(k / 1000, 1, 1), collide=True)
    p.add(G, 'SM_Truss', WALL - 20 + k * i, 0, -221, scale=(k / 1000, 1, 1))
for y in (-194, 194):                                   # the rails begin half a meter before their first post
    p.block(f'{G}/Struts', WALL - 20, WALL - 15, y - 2.5, y + 2.5, 0, 113, False)
for y in (-150, 150):
    p.turned(f'{G}/Struts', 6930, y, -940, 2500, 44, 44, 0, pitch=33, collide=False)
for s in (-1, 1):                                       # in the opening at its end lies the platform of the next place
    p.rail(f'{G}/Rail', END - 9, s * 188, END - 9, s * 128, 0)
    p.block(f'{G}/Buffers', END - 34, END - 2, *mirrored(s, 150, 196), -60, -14, False)

# --- 9. The globe, spheres, somebody was here ----------------------------------------------------------------------------------------

GX, GZ = 3250, 1760
p.add('Globe', 'SM_Center_Globe_Hoop', GX, 0, GZ, yaw=20)
globe = p.drifter('Blinds_Globe', 'SM_Center_Globe', GX, 0, GZ, yaw=150, turn=3.0)
p.scenery.remove(globe)
p.put(globe, powered=False, start_time=9.0)
p.attach(p.single('Blinds_Globe_Frame', 'SM_Center_Globe_Frame', GX, 0, GZ, yaw=150, folder='Globe'), globe, part='mesh')

p.sphere('Sphere_Center', X4, -1010, L4, 0, view=0, later=[(L('Lever_Blinds'), 0)], lamps=['Row_Screens_4a_2'], touch=380)
p.sphere('Sphere_Outside', WALL + 27, 2110, BALCONY, 0, view=0, later=[(L('Lever_Towers'), 70)], touch=420)
p.block('Outside/Balcony', WALL - 10, WALL + 27.5, 2030, 2190, BALCONY - 1, BALCONY + 230)       # an even plate in front of the relief

p.add('Things', 'SM_Center_Telescope', 7165, 3170, BALCONY, yaw=-24, collide=True)      # it points at the part that nobody has touched yet

# --- 10. Screens and lamps -----------------------------------------------------------------------------------------------------------------

last = {0: [], 1: [], 2: []}
levels = sorted({level for level, _ in screens})
for (level, kind), places in sorted(screens.items()):
    if level != 'front':                                # some wait for Lever_Towers
        waits = [q for i, q in enumerate(places) if i % 3 == 2]
        last[kind] += waits
        places = [q for q in places if q not in waits]
    screens[level, kind] = places
for kind, places in last.items():
    screens['last', kind] = places
for level in (*levels, 'last'):
    for kind in range(3):
        if not screens.get((level, kind)):              # the dice gave none of this kind
            continue
        row = p.spawn(unreal.StratumLightRow, f'Row_Screens_{level}_{kind}', f'{p.tag}/Light', 0, 0, 0)
        row.set_editor_property('lamp_mesh', p.mesh('SM_Center_Screen'))
        row.set_editor_property('lamps', [unreal.Transform(location=list(at), rotation=unreal.Rotator(yaw=yaw), scale=[1, size, size]) for at, yaw, size in screens.get((level, kind), [])])
        row.get_editor_property('lamp_instances').set_default_custom_primitive_data_float(0, float(kind))
        p.put(row, interval=0.22, thud=False, max_lights=0, power_sound='Power_Up' if kind == 0 and level != 'last' else 'None')
def screens_wake(level):
    return [(L(f'Row_Screens_{level}_{k}'), ACT.POWER_ON, 0.25 * k) for k in range(3) if screens.get((level, k))]


for level, z, x0, x1 in (('4', L4, X4, X3), ('3', L3, X3, X2), ('2', L2, X2, X1)):      # they wake up where one walks, first one half and then the other
    first = -1 if level in '42' else 1
    for half, y0, y1 in (('a', *mirrored(first, 700, SIDE)), ('b', *mirrored(-first, -350, 700))):
        if level != '4' or half != 'a':
            p.trigger(f'Blinds_Screens_{level}{half}', x0, x1, y0, y1, z - 20, z + 250, screens_wake(level + half))
        else:
            p.trigger(f'Blinds_Screens_{level}{half}', x0, x1, -1700, -700, z - 20, z + 250, screens_wake(level + half))
p.trigger('Blinds_Screens_1', X1, 5700, -1100, 1400, -20, 250, screens_wake('1'))


def hall_row(label, xs, **more):
    """Lamps on the long beams below the roof"""
    p.light_row(label, [(x, y, ROOF - 191, 90) for x, y in xs], fix='ceiling', length=170, high=0.7, interval=0.5, thud=True, cold=True, **more)


hall_row('Row_Hall_0', [(1500, -600), (2350, 600), (3850, -600)], max_lights=1, light_intensity=30, light_radius=2300.0, light_color=unreal.Color(r=205, g=225, b=255, a=255))
hall_row('Row_Hall_1', [(3100, -600), (4400, 600), (4920, -600)], max_lights=0)                    # these only glow, the light of the slit is worth more
hall_row('Row_Hall_2', [(1500, 600), (2350, -600), (3100, 600), (4400, -600), (4920, 600)], max_lights=0)
for label, y in (('Row_Out', -DOOR), ('Row_In', DOOR)):         # above the doors, when it goes on there
    p.light_row(label, [(FRONT - 2 if y < 0 else WALL + 5, y, 400, 180 if y < 0 else 0)], fix='wall', length=190, high=0.9, interval=0.1, thud=True, max_lights=1, light_intensity=24, light_radius=1500.0)
p.light_row('Row_Pier', [(END - 1100 + 510 * i, 197 * (1 if i % 2 else -1), 60, 180 * (i % 2) + 90) for i in range(3)], fix=None, length=120, high=0.5, interval=0.7, thud=True, max_lights=1,
            light_intensity=22, light_radius=1400.0)

# The light of the lamp field, in lines through the blinds. The only one with shadows
p.spot('Blinds_Sun', 11500, -4500, 4200, (4900, 0, 0), 18000, 14000, 22, 13, True, SUNLIGHT)
if LOW_SUN:     # straight below the other one, so that both draw the same lines. Its cone covers only the window
    p.spot('Blinds_Sun_Low', 11500, -4500, 1740, (WALL, 0, 430), 16000, 16000, 10.8, 8.6, True, SUNLIGHT)
# Down through the slit in the roof onto the globe, the ribs and the first desks
p.spot('Hall_Slit', 3080, 192, ROOF + 28, (3230, -60, -302), 420, 3700, 47, 16, False, (190, 215, 255))
p.ceiling_lamp('Cellar_In', 330, 0, L4 - 60, 0, 0, 100, 160, light=False, dead=True)
p.wall_lamp('Cellar_1', 520, CY, 236, -90, 17, 1300, 150, trail=True, reach=900)
p.wall_lamp('Cellar_Aisle', 1040, CY, 236, -90, 22, 1300, 150, trail=True, reach=1300)           # behind the free end of the first row: from the entrance the light shows the way
p.wall_lamp('Cellar_High', 1270, -CY, 520, 90, 9, 1150, 150, color=COLD)           # behind the cables that go up from the first tray. Without it they were black bars in front of nothing
p.wall_lamp('Cellar_2', 1830, -CY, 236, 90, 13, 1300, 150, trail=True, reach=900)
p.wall_lamp('Cellar_3', 2620, CY, 236, -90, 12, 1200, 150, trail=True, reach=900)
p.wall_lamp('', 1040, -CY, 236, 90, dead=True, length=150)
p.wall_lamp('Cellar_Way', 3550, -CY, 230, 90, 10, 1000, 130, trail=True, reach=900)
p.wall_lamp('Stairs_1', 3440, S0, 240, 90, 11, 1100, 150, trail=True, reach=900)
p.wall_lamp('Stairs_2', 2360, S0, 700, 90, 11, 1200, 150, trail=True, reach=1000)
p.wall_lamp('Stairs_3', 1520, S0, 1100, 90, 11, 1200, 150, trail=True, reach=1000)
for i, y in enumerate((-255, 765)):         # on the steps between the levels, between two ribs and below the pipes: from below one saw nothing but a dark slope
    p.wall_lamp(f'Step_2_{i}', X2 + 60, y, L2 + (236, 148)[i], 0, (7, 3.2)[i], 950, (104, 56)[i], trail=True, reach=900)          # two of a kind at the same height looked like a pair of eyes
    p.wall_lamp(f'Step_3_{i}', X3 + 60, y - 170, L3 + 236, 0, 5, 900, 104, trail=True, reach=900)
p.post_lamp('Level_4', 860, 1480, L4, 0, 17, 1900, 240, trail=True, reach=1100)
p.post_lamp('Level_3', 2130, -1560, L3, 0, 16, 1800, 240, trail=True, reach=1100)
p.post_lamp('Level_2', 3080, 1560, L2, 0, 16, 1800, 240, trail=True, reach=1100)
p.post_lamp('At_Crank_0', 5160, -1160, L3, 180, 8.1, 1500, 240, color=COLD)
p.post_lamp('At_Crank_1', 5160, 1160, L2, 180, 8.1, 1500, 240, color=COLD)
p.wall_lamp('Left', WALL, -DOOR, 345, 0, 6.8, 1500, 150, color=COLD)                                 # above the door, behind whoever comes out: nothing stands in the first look
p.post_lamp('Left_1', 6500, -3815, 500, 90, 14, 1500, 240, trail=True, reach=1500)
p.post_lamp('Top', 6480, -1505, TOP, 180, 15, 1600, 240, trail=True, reach=1500)
p.post_lamp('Right', 6500, 3415, 1000, 90, 14, 1500, 240, trail=True, reach=1500)
p.post_lamp('Balcony', 6620, 3400, BALCONY, 0, 13, 1500, 240, trail=True, reach=1500)
p.post_lamp('Below', 6500, 3415, 0, 90, 6.3, 1600, 240, color=COLD)

# --- Sound --------------------------------------------------------------------------------------------------------------------------------------

p.sound('Blinds_Hall', 'Planet_Hall_Loop', 3300, 0, 1500, 0.55, 5200)
p.sound('Blinds_Cellar', 'Hum_Loop', 1400, 0, 160, 0.5, 1900, 0.8)
p.sound('Blinds_Slit', 'Wind_Loop', 5650, 0, 300, 0.35, 2200, 0.9)
p.sound('Blinds_Front', 'Wind_Open_Loop', 6900, -600, 900, 0.6, 6500, 0.9)
p.sound('Blinds_Deep', 'Rumble_Loop', 7600, 1500, -900, 0.4, 6000, 0.6)

# --- Zones ----------------------------------------------------------------------------------------------------------------------------------------

p.here(-30, X4, -820, 820, -200, 1200, 'blinds cellar')
p.here(X4 - 60, WALL, -2420, 2020, -260, ROOF + 60, 'blinds hall')
p.here(WALL - 10, END + 700, -4000, 4000, -3400, 3500, 'blinds outside')
CLEAR = dict(fog_density=0.0)                           # the planet and everything around it have their mist in their materials
p.mood('Hall', -20, WALL, -2420, 2020, -260, ROOF + 60, blend=2.5, ambient_intensity=0.16, ambient_color=(165, 187, 225), sun_intensity=0.0, **CLEAR)
p.mood('Outside', WALL + 1, END + 700, -4000, 4000, -3400, 3500, blend=1.5, ambient_intensity=0.13, exposure=2.35, **CLEAR)          # the planet has to be bright after the dark hall, also since the whole game is darker
p.fall_zone('Fall_Blinds_Left', WALL, 9900, -4000, -1470, -3400, 1300, (INNER, -1580, 0), -90)
p.fall_zone('Fall_Blinds_Top', WALL, 6700, -1469, 1900, -3400, 1300, (6000, -1580, TOP), 90)
p.fall_zone('Fall_Blinds_Right', WALL, 9900, 1901, 4000, -3400, 1300, (6250, 2110, BALCONY), 0)
p.fall_zone('Fall_Blinds_Pier', 6701, 9900, -1469, 1900, -3400, 1300, (6300, 0, 0), 0)

# --- The load area --------------------------------------------------------------------------------------------------------------------------------------


def areas():
    """As in place_lib.py. What is far away is always loaded because of the faders and has an area of its own: the planet is also seen from the town and through the hole in the ceiling
    of `rise`, where nothing else of this place is needed, and has to be gone at once behind the door there. A place with a layer goes only after some seconds."""
    a = p.spawn(unreal.StratumLoadArea, f'Area_{p.place}', f'{p.tag}/Mechanisms')
    p.put(a, data_layer=p.asset, far_tag='None')            # actors that are there keep what nobody sets
    p.link(a, zones=[L(z) for z in p.zones])
    a = p.spawn(unreal.StratumLoadArea, 'Area_planet', f'{p.tag}/Mechanisms')
    p.put(a, far_tag=FAR)
    p.link(a, zones=[L(z) for z in (*p.zones, 'Here_rise_0', 'Here_rise_1', *(f'Zone_Planet_{i}' for i in range(4)))])


p.areas = areas

# --- Doors ------------------------------------------------------------------------------------------------------------------------------------------------

p.door('Blinds_Door_Out', 5845, -DOOR, 0, 0, needs=L('Lever_Blinds'), stays=True)
p.door('Blinds_Door_In', 5845, DOOR, 0, 180, needs=L('Lever_Towers'), stays=True)

# --- Route ------------------------------------------------------------------------------------------------------------------------------------------------

p.go('walk', 250, 0, 0)
p.go('shot', '01_Cellar', 8, 14)
p.go('walk', 520, 480, 0)
p.go('walk', 1050, 540, 0)
p.go('walk', 1060, -480, 0)
p.go('walk', 1600, -540, 0)
p.go('walk', 2050, 200, 0)
p.go('walk', 2060, 540, 0)
p.go('walk', 2640, 540, 0)
p.go('shot', '02_CellarLow', -30, 4)
p.go('walk', 2760, 235, 0)
p.go('walk', 3300, 230, 0)
p.go('walk', 3860, 0, 0)
p.go('shot', '03_Slit', 0, -4)
p.go('walk', 3760, -400, 0)
p.go('walk', 3760, -1900, 0)
p.go('walk', 3760, -2175, 0)
p.go('walk', 3300, -2175, 0)
p.go('walk', 2530, -2175, 400)
p.go('walk', 1710, -2175, 800)
p.go('walk', 890, -2175, L4)
p.go('walk', 860, -1850, L4)
p.go('walk', 940, -1010, L4)
p.go('expect', 'Sphere_Center')
p.go('shot', '04_Hall', 6, -8)
p.go('walk', 1300, -200, L4)
p.go('walk', 1300, 700, L4)
p.go('shot', '05_ScreensWake', -28, -12)
p.go('walk', 1500, 1400, L4)
p.go('walk', 1760, 1400, L4)
p.go('walk', 2520, 1400, L3)
p.go('walk', 2500, 500, L3)
p.go('walk', 2500, -900, L3)
p.go('walk', 2560, -1590, L3)
p.go('shot', '06_LevelThree', 34, 4)
p.go('walk', 2950, -1600, L3)
p.go('walk', 4400, -1600, L3)
p.go('walk', 5130, -1600, L3)
p.go('crank', 'Blinds_Crank_0')
p.go('wait', 'Blinds_Bolt_0', 1)
p.go('shot', '07_FirstBolt', 52, 8)
p.go('walk', 5190, -1270, L3)
p.go('walk', 4400, -1270, L2)
p.go('walk', 3960, -1270, L2)
p.go('walk', 3600, -1200, L2)
p.go('walk', 3600, 300, L2)
p.go('shot', '08_LevelTwo', 180, 24)
p.go('walk', 3600, 1300, L2)
p.go('walk', 3700, 1600, L2)
p.go('walk', 5130, 1600, L2)
p.go('crank', 'Blinds_Crank_1')
p.go('wait', 'Blinds_Post', 1)
p.go('shot', '09_LeverComesUp', -102, -20)
p.go('walk', 5190, 1270, L2)
p.go('walk', 4400, 1270, 0)
p.go('walk', 4500, 400, 0)
p.go('walk', POST - 90, 0, 0)
p.go('shot', '10_Closed', 0, 12)
p.go('use', 'Lever_Blinds')
p.go('sleep', 5.0)
p.go('shot', '11_Opening', 4, 14)
p.go('open', 'Blinds_Window')
p.go('sleep', 0.5)
p.go('shot', '12_Open', 8, 6)
p.go('walk', POST, -420, 0)
p.go('walk', 5480, -420, 0)
p.go('walk', 5500, -1300, 0)
p.go('walk', 5620, -DOOR, 0)
p.go('wait', 'Blinds_Door_Out', 1)
p.go('walk', INNER, -DOOR, 0)
p.go('shot', '13_Outside', 24, 2)
p.go('walk', INNER, -2650, 0)
p.go('walk', INNER, -3600, 500)
p.go('walk', OUTER, -3650, 500)
p.go('walk', OUTER, -2600, 1000)
p.go('walk', INNER, -2550, 1000)
p.go('walk', INNER, -3600, TOP)
p.go('walk', OUTER, -3650, TOP)
p.go('walk', OUTER, -1580, TOP)
p.go('walk', 6030, -1580, TOP)
p.go('walk', 6030, -900, TOP)
p.go('shot', '14_Across', 40, -6)
p.go('jump', 6030, -590, 6030, -250, TOP - 40)
p.go('walk', 6030, 100, TOP - 40)
p.go('jump', 6030, 530, 6030, 880, TOP)
p.go('walk', 6040, 2250, TOP)
p.go('walk', INNER, 3200, 1000)
p.go('walk', OUTER, 3280, 1000)
p.go('walk', OUTER, 2200, BALCONY)
p.go('walk', 6260, 2120, BALCONY)
p.go('expect', 'Sphere_Outside')
p.go('walk', 6900, 2120, BALCONY)
p.go('walk', LX - 75, LY, BALCONY)
p.go('shot', '15_Balcony', 22, -2)
p.go('use', 'Lever_Towers')
p.go('walk', *SEE, BALCONY)
p.go('sleep', 24.0)
p.go('shot', '16_LightArrives', 24, -4)
p.go('sleep', 26.0)
p.go('shot', '17_Spreading', 26, -4)
p.go('sleep', 26.0)
p.go('shot', '18_BeyondTheEdge', 26, 16)
p.go('shot', '19_Machines', 40, -10)
p.go('walk', 6900, 2120, BALCONY)
p.go('shot', '20_LookingBack', -166, 24)
p.go('walk', 6400, 2120, BALCONY)
p.go('walk', INNER, 2200, BALCONY)
p.go('walk', INNER, 3200, 0)
p.go('walk', OUTER, 3280, 0)
p.go('walk', OUTER, 1900, 0)
p.go('walk', 6150, DOOR, 0)
p.go('wait', 'Blinds_Door_In', 1)
p.go('walk', 5620, DOOR, 0)
p.go('walk', 5480, 1250, 0)
p.go('walk', 5480, 350, 0)
p.go('walk', 5560, 0, 0)
p.go('shot', '21_ToThePier', 0, 2)
p.go('walk', 6500, 0, 0)
p.go('walk', 7600, 0, 0)
p.go('shot', '22_HallFromOutside', 176, 14)
p.go('walk', END - 60, 0, 0)

p.reflection('Blinds_Cellar', 1050, 0, 170, 1700)
p.reflection('Blinds_Cellar_Low', 3200, 0, 170, 900)
p.reflection('Blinds_Stairs', 2530, -2175, 560, 1500)
p.reflection('Blinds_Hall', 3000, 0, 1500, 3600)
p.reflection('Blinds_Front', 5000, 0, 200, 1500)
p.reflection('Blinds_Outside', 6950, 2500, 720, 3600)
p.bench('600_BlindsHall', 1300, 200, L4 + 165, 0, -10)
p.bench('601_BlindsClosed', POST - 90, 0, 165, 0, 12)
p.bench('602_BlindsWindow', 5500, 0, 165, 8, 4)
p.bench('603_BlindsBalcony', *SEE, BALCONY + 165, 24, -4)
p.bench('604_BlindsBalconyUp', *SEE, BALCONY + 165, 15, 45)
p.bench('605_BlindsBalconyDown', *SEE, BALCONY + 165, 25, -55)
p.bench('606_BlindsAcross', 6030, -900, TOP + 165, 50, -14)
p.bench('607_BlindsBack', 7600, 0, 165, 176, 14)
RESULT = p.finish()
