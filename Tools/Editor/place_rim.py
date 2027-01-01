"""Stratum 1, the ledge: out of the first door, along the wall of the shaft, up through a half buried tank, over the corner on a broken bridge,
down through older structure, and out to the pillar. Units are cm, coordinates of the shaft (its middle is 0/0, the walls are at 10000).

  z 0       first ledge, Door_Short, the first gap        z 480     curved bridge over the corner, ledge at the +Y wall
  z 0-1000  inside the tank: ladder, beam, Lever_Tank     z -980    out of the wall again, down to -2400 and out on the pier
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
importlib.reload(rp)
import shaft_look as look
importlib.reload(look)
from place_lib import ACT, COLD, L

p = place_lib.Place('rim')
r = p.rng
W = 10000                                   # the walls


def d(angle, reach=1.0):
    return reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle))


# --- 1. The first ledge, z 0 ---------------------------------------------------------------------

GAP_1 = (1310, 1510)                        # 2 m wide, 1 m deep
p.ledge('First', '+x', -W, -1900, GAP_1[0], 0, rails=[(-1890, 300), (760, 1150)])
p.ledge('First', '+x', -W, GAP_1[1], 2010, 0)
p.ledge('First', '+x', -W, GAP_1[0] - 160, GAP_1[1] + 260, -160, 300)           # whoever misses lands here
for i, h in enumerate((33, 66, 99, 130)):                                        # and climbs out over broken pieces of the ledge
    p.block('First/Steps', -W + 40, -W + 290, GAP_1[1] - 25 - 36 * (3 - i) - 40, GAP_1[1] - 1 - 36 * (3 - i) + (0 if i < 3 else 0), -160, -160 + h)
p.block('First/End', -W, -W + 370, -1930, -1890, -200, 260)                     # the ledge ends at an older wall
p.block('First/End', -W, -W + 150, -1980, -1900, -400, 640)
for x, y, s, z0, z1 in ((-W + 96, -1862, 0.42, -400, 640), (-W + 176, -1866, 0.28, -400, 330), (-W + 300, -1876, 0.2, -200, 262)):      # pipes in front of its edge
    p.add('First/End', 'SM_Pipe', x, y, z0, yaw=90, scale=(s, s, (z1 - z0) / 1000))
for z in (120, 232, 470):
    p.block('First/End', -W, -W + (344 if z < 300 else 170), -1900, -1832, z - 9, z + 9, collide=False)
p.block('First/End', -W - 5, -W + 420, -1990, -1880, 258, 300, collide=False)
p.block('First/End', -W - 5, -W + 200, -2000, -1870, 636, 690, collide=False)

# Door_Short: the way back from the lift. No handle on this side
SHORT = -1500
p.block('Short', -W - 60, -W, -2005, SHORT - 120, -5, 1005)
p.block('Short', -W - 60, -W, SHORT + 120, -995, -5, 1005)
p.block('Short', -W - 60, -W, SHORT - 120, SHORT + 120, 290, 1005)
p.add('Short', 'SM_Portal', -W, SHORT, 0, collide=True)
p.door('Door_Short', -W - 85, SHORT, 0, 0, 240, 290, opens='control')
p.block('Short/Slot', -W - 160, -W - 60, SHORT - 170, SHORT - 126, -20, 640)
p.block('Short/Slot', -W - 160, -W - 60, SHORT + 126, SHORT + 170, -20, 640)
p.block('Short/Slot', -W - 160, -W - 108, SHORT - 170, SHORT + 170, 300, 640)
p.block('Short/Slot', -W - 160, -W - 60, SHORT - 170, SHORT + 170, 640, 680)
p.block('Short', -W - 160, -W + 5, SHORT - 126, SHORT + 126, -40, -1)
for z, y0, y1 in ((420, -2005, -995), (760, -2005, -995)):
    p.block('Short/Ribs', -W, -W + 18, y0, y1, z - 26, z + 26, collide=False)

p.sphere('Sphere_Rim', -W, 880, 0, 0, view=90, touch=320, later=[(L('Lever_Ring'), -90)])
p.add('First/Things', 'SM_Fishing_Pole', -W + 352, 700, 0, yaw=0)
p.add('First/Things', 'SM_Fishing_Line', -W + 352, 700, 0, yaw=0)
p.rows('First/Things', rp.thing('SM_Stool', -W + 285, 742, 0, 20))

# --- 2. The tank, half buried in the wall --------------------------------------------------------------

TX, TY, IN, K = -W, 3200, 12, 1310 / 1200       # middle, radius inside in meters, outside compared to inside
LOW, HIGH = -1000, 1500                         # its wall. The dome is above
IN_A, OUT_A = -81.25, 81.25                     # where one comes in at z 0, and gets out at z 1000
MID = 500


def outer(rows):
    """Pieces for a radius of 12 m, moved out to the outer side of the tank."""
    return [(n, TX + (x - TX) * K, TY + (y - TY) * K, z, yaw, pitch, (s[0] * K, s[1] * K, s[2]), c) for n, x, y, z, yaw, pitch, s, c in rows]


into, _ = rp.door(IN, IN_A, z=-LOW, x=TX, y=TY, base=LOW)
out, _ = rp.door(IN, OUT_A, z=1000 - LOW, x=TX, y=TY, base=LOW)
hole = (-32.5, -7.5, 560 - LOW, 900 - LOW)      # broken out, with a view of the ring
openings = [into, out, hole]
p.rows('Tank/Inside', rp.round_room(IN, HIGH - LOW, openings, TX, TY, LOW, seed=3, style='shaft'))
wider = (*hole[:2], hole[2] - 3, hole[3] + 3)      # both walls are as thick as they overlap, so their edges must not lie in one plane: it flickered over the hole
p.rows('Tank/Outside', outer(rp.round_room(IN, HIGH - LOW, [into, out, wider], TX, TY, LOW, side='Out', seed=5, sectors=[*range(17, 24), *range(0, 7)], style='shaft')))
for (a, b, z0, z1) in (into, out):
    # Two round frames with the same opening, 238 wide, and between them one lining that covers their open backs. Inside, a block of concrete holds the frame in front of
    # everything that runs along the wall: pipes end in it and don't cross the door
    a, z = (a + b) / 2, LOW + z0

    def lining(r0, r1, u0, u1, low, high, collide=True):
        """A block at this door: from and to in distance from the middle of the tank, along the wall, and in height over the sill"""
        (x, y), (ux, uy) = d(a, (r0 + r1) / 2), d(a + 90, (u0 + u1) / 2)
        p.turned('Tank/Frames', TX + x + ux, TY + y + uy, z + high, r1 - r0, u1 - u0, high - low, a, collide=collide)

    p.rows('Tank/Frames', [rp.on_wall('SM_Portal', IN, a, TX, TY, z, 'In', out=65)] + outer([rp.on_wall('SM_Portal', IN, a, TX, TY, z, 'Out', (1 / K, 1 / K, 1), out=8)]))
    for side in (-1, 1):
        lining(1120, 1270, *sorted((125 * side, 270 * side)), -3, 295)
        lining(1180, 1291, *sorted((118 * side, 126 * side)), -3, 288.5, collide=False)
    lining(1120, 1270, -270, 270, 295, 400)
    lining(1180, 1291, -126, 126, 288, 296, collide=False)
    lining(1112, 1210, -279, 279, 400, 414, collide=False)
    # One sill through both frames, because the tops of both walls and of the ledges lie in one plane there
    lining(1087, 1366, -121, 121, -3.5, 1.5, collide=False)
for k in range(24):
    p.add('Tank/Dome', *rp.on_wall('SM_Dome_12', IN, (k + 0.5) * rp.ARC, TX, TY, HIGH))
p.rows('Tank/Dome_Outside', outer([rp.on_wall('SM_Dome_12', IN, (k + 0.5) * rp.ARC, TX, TY, HIGH + 25) for k in range(24)]))
for z in (LOW + 60, -180, 820, HIGH - 30):      # hoops around it
    p.ring_of_blocks('Tank/Hoops', TX, TY, z + 20, 1352, 34, 40, 36,
                     lambda a: abs(rp.wrapped(a)) > 95 or any(low - 6 < rp.wrapped(a) < high + 6 and LOW + z0 - 90 < z < LOW + z1 + 90 for low, high, z0, z1 in openings))

p.rows('Tank/Floor', rp.ring_ledge(IN, 0, 0, 360, [(-65, -35), (100, 120)], TX, TY))
p.rows(place_lib.CLIP, rp.ring_ledge_clip(IN, 0, 0, 360, [(-65, -35), (100, 120)], TX, TY))
p.rows('Tank/Floor', rp.ring_ledge(IN, LOW + 40, 0, 360, x=TX, y=TY, rail=False))                 # far below, around a hole
for i in range(5):
    y = TY - 700 + i * 350
    long = math.sqrt(1190 ** 2 - (y - TY) ** 2)
    p.block('Tank/Grate', TX - long, TX + (long if i % 2 else -120 + 260 * i), y - 22, y + 22, LOW - 40, LOW + 4, collide=False)
p.block('Tank/Grate', TX - 1290, TX - 420, TY - 1000, TY + 1000, LOW - 130, LOW - 60)

p.rows('Tank/Upper', rp.ring_ledge(IN, MID, 180, 210, x=TX, y=TY))
p.rows(place_lib.CLIP, rp.ring_ledge_clip(IN, MID, 180, 210, x=TX, y=TY))
p.rows('Tank/Upper', rp.ring_ledge(IN, MID, 225, 285, [(252, 271)], TX, TY))
p.rows(place_lib.CLIP, rp.ring_ledge_clip(IN, MID, 225, 285, [(252, 271)], TX, TY))
p.rows('Tank/Upper', rp.ring_ledge(IN, 1000, 60, 105, [(71, 91)], TX, TY))
p.rows(place_lib.CLIP, rp.ring_ledge_clip(IN, 1000, 60, 105, [(71, 91)], TX, TY))
for a in (60, 105):                              # ends of the ledges that lead nowhere
    x, y = d(a, 1035)
    p.turned(place_lib.CLIP, TX + x, TY + y, 1110, 330, 8, 110, a)
    for h in (38, 74, 110):
        p.turned('Tank/Rail', TX + x, TY + y, 1000 + h, 300, 5, 5, a, collide=False)
# The beam over the missing part
(x0, y0), (x1, y1) = d(207.5, 1035), d(227.5, 1035)
beam = math.dist((x0, y0), (x1, y1))
p.add('Tank/Beam', 'SM_Beam', TX + x0, TY + y0, MID + 7, yaw=math.degrees(math.atan2(y1 - y0, x1 - x0)), scale=(beam / 1000, 0.9, 0.8), collide=True)

x, y = d(180, 1050)
p.ladder('Ladder_Tank', TX + x, TY + y + 20, 0, 90, MID)
ox, oy = d(OUT_A, 1)
lift = 430
low_x, low_y = -ox * 908, -oy * 908              # the lower end of the ramp lies on the ledge
p.mover('Tank_Ramp', 'SM_Tank_Ramp', TX + low_x, TY + low_y, MID + 3 + lift, (0, 0, -lift), 75, OUT_A, 'weight', acceleration=40.0)
p.lever('Lever_Tank', *(lambda q: (TX + q[0], TY + q[1]))(d(242.5, 1164)), MID + 125, 62.5, [(L('Tank_Ramp'), ACT.MOVE_TO_END, 0.5)])
p.add('Tank/Lever', 'SM_Post_Wall', TX + d(242.5, 1164)[0], TY + d(242.5, 1164)[1], MID, yaw=62.5, collide=True)
p.add('Tank/Lever', 'SM_Pipe', TX + d(242.5, 1172)[0], TY + d(242.5, 1172)[1], MID + 212, yaw=62.5, scale=(0.045, 0.045, (HIGH + 20 - MID - 212) / 1000))       # up to the winch that holds the ramp
# Its two plates sit on a frame of iron that reaches back into the wall, which lies up to 40 cm behind them
for r_, u, z, deep_, wide, high in (*((1172, 32, z, 6, 132, 9) for z in (88, 166)), *((1173, u, 105, 7, 9, 210) for u in (-32, 95)), *((1203, u, z, 62, 8, 9) for u in (-32, 32, 95) for z in (88, 166))):
    (x, y), (ux, uy) = d(242.5, r_), d(332.5, u)
    p.turned('Tank/Lever_Frame', TX + x + ux, TY + y + uy, MID + z + (high / 2 if high < 100 else 105), deep_, wide, high, 242.5, collide=False)
p.turned('Tank/Plate', TX + d(225, 1190)[0], TY + d(225, 1190)[1], 200, 44, 130, 215, 225)          # behind the sphere, the wall is hollow
p.sphere('Sphere_Tank', TX + d(225, 1168)[0], TY + d(225, 1168)[1], 0, 45, view=128)

# What was in the tank: black water, half of what once stirred it, and the line up to which it was full (WATER_ONCE, see shaft_look.py). From the ledge one sees the wheel of
# paddles as a black shape in front of a lamp that hangs low over the water: a front, a middle and a back
WATER, WATER_ONCE = -560, 300
DEEP_LAMP = (62, 830)                             # angle and distance from the middle of the lamp over the water
p.single('Rim_Water', 'SM_Water_Disc', TX, TY, WATER, scale=(1.21, 1.21, 1), folder='Water')
p.drifter('Rim_Agitator', 'SM_Rim_Agitator', TX, TY, WATER, turn=2.2)
ACROSS = (150, 330)                              # the beam that holds it, over the ledge where nobody has to walk
for side in (-1, 1):
    (ax, ay), (bx, by) = d(ACROSS[0], 1196), d(ACROSS[1], 1196)
    ox_, oy_ = d(ACROSS[0] + 90, 44 * side)
    p.turned('Tank/Across', TX + (ax + bx) / 2 + ox_, TY + (ay + by) / 2 + oy_, WATER + 916 + 56, 2392, 22, 56, ACROSS[0])       # solid: one can jump onto it from the ramp
for t in range(-1050, 1051, 150):
    if t:
        p.turned('Tank/Across', TX + d(ACROSS[0], t)[0], TY + d(ACROSS[0], t)[1], WATER + 916 + 40, 14, 88, 24, ACROSS[0])
for a in ACROSS:
    p.turned('Tank/Across', TX + d(a, 1176)[0], TY + d(a, 1176)[1], WATER + 916, 60, 190, 130, a)
for a, reach, k in ((20, 640, 0.5), (118, 830, 0.35), (285, 700, 0.3)):          # it still drips from the dome
    p.add('Tank/Drops', 'SM_Drops', TX + d(a, reach)[0], TY + d(a, reach)[1], 1560, scale=(k, k, 1))

# Outside of the hole somebody had a balcony. Its railing, a ladder and a crane arm with a hook stand black in front of the mist: without them the hole is only a pale plate
def outside(angle, reach):
    x, y = d(angle, reach)
    return TX + x, TY + y


p.turned('Tank/Balcony', *outside(-20, 1405), 556, 200, 640, 26, -20)
for a in (-31, -20, -9):
    p.turned('Tank/Balcony', *outside(a, 1400), 512, 210, 20, 30, a, pitch=24, collide=False)
for a0, a1 in ((-32, -23), (-19, -8)):                  # one piece of the railing is gone
    p.rail('Tank/Balcony', *outside(a0, 1490), *outside(a1, 1490), 556)
for q in (-24, 24):                                     # the ladder that led up to it
    x, y = outside(-28.5, 1478)
    p.turned('Tank/Balcony', x + d(-20, q)[1] * -1, y + d(-20, q)[0], 1240, 6, 6, 760, -20, collide=False)
for k in range(24):
    p.turned('Tank/Balcony', *outside(-28.5, 1478), 520 + 30 * k, 3, 46, 3, -20, collide=False)
p.turned('Tank/Balcony', *outside(-11.5, 1440), 1010, 16, 16, 470, -20, collide=False)         # the crane: post, arm, brace, rope and hook
p.turned('Tank/Balcony', *outside(-15.5, 1444), 1000, 16, 230, 16, -14, collide=False)
p.turned('Tank/Balcony', *outside(-13.6, 1442), 945, 150, 9, 9, 76, pitch=-42, collide=False)
p.turned('Tank/Balcony', *outside(-19.2, 1448), 985, 3, 3, 170, -20, collide=False)
p.add('Tank/Balcony', 'SM_Shaft_Hook', *outside(-19.2, 1448), 822, yaw=-20, scale=(0.035, 0.035, 0.035))

# The winch on top holds the ramp. Around it the wall steps back
def on_dome(group, x0, x1, y0, y1, top, parts):
    """A block that stands on the dome, seen from the middle of the tank: cut into strips along Y, and each of them ends between the two shells. Nothing of it shows inside"""
    ball, low = 1740.0, HIGH + 480 - 1740.0                 # see dome() in build_kit_round.py
    for i in range(parts):
        a, b = y0 + (y1 - y0) * i / parts, y0 + (y1 - y0) * (i + 1) / parts
        near = math.hypot(0 if x0 < 0 < x1 else min(abs(x0), abs(x1)), 0 if a < 0 < b else min(abs(a), abs(b)))
        far = min(math.hypot(max(abs(x0), abs(x1)), max(abs(a), abs(b))), 1310)
        inside = low + math.sqrt(ball ** 2 - min(near, 1200) ** 2)
        outside = low + 25 + math.sqrt((ball + 60) ** 2 - (far / K) ** 2)
        if inside + 12 > outside - 3:
            p.problems.append(f'{group}: the strip at {a:.0f} is too wide for the dome, {inside:.0f} {outside:.0f}')
        p.block(group, TX + x0, TX + x1, TY + a, TY + b, HIGH - 100 if near > 1204 else inside + 12, top, collide=False)


on_dome('Tank/Winch', -340, 300, -760, 760, 2060, 14)
p.block('Tank/Winch', TX - 340, TX + 300, TY - 760, TY + 760, 2060, 2520, collide=False)
p.block('Tank/Winch', TX - 340, TX + 380, TY - 420, TY + 420, 2060, 2360, collide=False)
for y in (-560, 560):
    p.block('Tank/Winch', TX + 300, TX + 346, TY + y - 60, TY + y + 60, 1902, 2700, collide=False)
p.add('Tank/Winch', 'SM_Pipe', TX + 150, TY - 700, 2440, pitch=0, scale=(0.35, 0.35, 0.9))
on_dome('Tank/Recess', -760, -700, -1210, 1210, 2010, 26)
for y0, y1 in ((1950, TY - 1206), (TY + 1206, 5050)):
    p.block('Tank/Recess', TX - 760, TX - 4, y0, y1, 1400, 2010, collide=False)
p.block('Tank/Recess', TX - 760, TX, 1990, 5010, 2000, 2050, collide=False)
for z in range(-1000, 2000, 1000):               # the wall beside it
    p.add('Tank/Wall', 'SM_Wall_Shaft_B', TX, 4800, z, yaw=0, scale=(1, 0.42, 1), collide=True)
    p.add('Tank/Wall', 'SM_Wall_Shaft_C', TX, 1406, z, yaw=0, scale=(1, 0.812, 1), collide=True)
    for x, y, s in ((46, 1099, 0.44), (30, 1160, 0.24), (34, 1319, 0.36)):         # over the ones that are part of the concrete, one passes close by
        p.add('Tank/Pipes', 'SM_Pipe', TX + x, y, z, yaw=0, scale=(s, s, 1.0))
# It ends before the round frames of the tank and steps back there, so that they are free
for y0, y1, z in ((1800, 1965, 0), (4435, 4602, 1000)):
    p.block('Tank/Wall', TX - 115, TX - 60, y0, y1, -1000, 2000)
    p.block('Tank/Wall', TX - 65, TX - 12, y0 + 5, y1 - 5, z - 45, z - 3)            # the ledge goes on up to it

# --- 3. Drops, each a little deeper than the one before ----------------------------------------------------

STEPS = ((4400, 4800, 1000), (4950, 5300, 880), (5490, 5850, 700), (6050, 6760, 480))        # from y, to y, height
for i, (y0, y1, z) in enumerate(STEPS):
    if i < 3:
        p.ledge('Drops', '+x', -W, y0, y1, z, rails=[(y0 + (60 if i else 130), y1 - 60)] if i < 2 else (), every=280)
        continue
    # The last one carries the bridge. Its brackets and the beam below its edge stay clear of the truss, which hangs on a cross beam
    p.block('Drops', -W - 20, -W + 640, y0, y1, z - 40, z)
    p.block('Drops', -W + 588, -W + 626, y0 + 6, 6275, z - 74, z - 39)
    for y in (6090, 6185):
        for wide, low, high, reach in ((22, 100, 39, 580), (17, 158, 99, 352), (12, 230, 157, 160)):
            p.block('Drops', -W - 10, -W + reach, y - wide, y + wide, z - low, z - high, collide=False)
    p.turned('Drops', -9560, 6330, z - 39, 44, 340, 47, 55, collide=False)
BRIDGE_Z = 480
p.sphere('Sphere_Break', -W, 6620, BRIDGE_Z, 0, view=48, touch=520, later=[(L('Lever_Ring'), -46)])        # reaches the end of the bridge: at the very end one comes back over it

# --- 4. The curved bridge over the corner. Its middle is gone ---------------------------------------------------

way = rp.way((-9560, 6330, BRIDGE_Z), 55, (2300, -30), 3280)
rows = rp.curve(way, 'bridge', 80)
parts, _ = rp.layout(way, 'bridge', 80)
_, a0, heading, turn, a1 = next(q for q in parts if q[0] == 'turn')
turns = [q for q in parts if q[0] == 'turn']
gone = turns[1]                                 # 14 m
P1, P2 = gone[1], gone[4]
H = math.degrees(math.atan2(P2[1] - P1[1], P2[0] - P1[0]))
H1, H2 = gone[2], gone[2] + gone[3]
LAST, END, END_H = parts[-1][1:]
# The last straight truss ends where the ledge begins
p.rows('Bridge', [q for q in rows if (not (math.dist(q[1:3], P2[:2]) < 1 and 'Curve' in q[0]) or abs(rp.wrapped(q[4] - (H1 + gone[3] + 180))) > 1)
                  and not (q[0] == 'SM_Truss' and math.dist(q[1:3], LAST[:2]) < 1)])
p.add('Bridge', 'SM_Truss', LAST[0], LAST[1], BRIDGE_Z - 220, yaw=END_H, scale=(0.88, 1, 1))
hx, hy = d(H)
p.add('Bridge/Torn', 'SM_Deck_Broken', *P1, yaw=H1, collide=True)
# Of the truss only the ends of its four beams are left, bent down and outwards. Nothing reaches over the tray or across Ladder_Break. (side, height, length, pitch, turn)
for at, yaw, ends in ((P1, H1, ((-150, 410, 330, -13, -4), (150, 410, 210, -23, 7), (-150, 110, 60, -31, -8), (150, 110, 130, -18, 3))),
                      (P2, H2 + 180, ((-150, 410, 190, -11, -9), (150, 410, 260, -20, 5), (-150, 110, 95, -24, -3), (150, 110, 50, -34, 9)))):
    for side, z, long, pitch, turn in ends:
        x, y = (at[k] + d(yaw + 90, side)[k] - d(yaw, 8)[k] for k in (0, 1))
        p.add('Bridge/Torn', 'SM_Beam', x, y, z + 12.5, yaw=yaw + turn, pitch=pitch, scale=(long / 1000, 0.42, 0.63), collide=True)
    for side, on, long, pitch in ((-150, 70, 215, -64), (150, 26, 150, -78)):             # and two of its braces
        x, y = (at[k] + d(yaw + 90, side)[k] + d(yaw, on)[k] for k in (0, 1))
        p.add('Bridge/Torn', 'SM_Beam', x, y, 392, yaw=yaw, pitch=pitch, scale=(long / 1000, 0.17, 0.25))
p.add('Bridge/Things', 'SM_Rope', *(P1[k] + d(H1, 330)[k] - d(H1 + 90, 196)[k] for k in (0, 1)), BRIDGE_Z + 38, yaw=H1 - 90)

# Below it runs a bundle of hoses from wall to wall, with a grating on top
TRAY = BRIDGE_Z - 380
HUNG = BRIDGE_Z - 150
t0, t1 = (-W - P1[0]) / hx, (W - P1[1]) / hy


def along(t, side=0.0):
    return P1[0] + hx * t - hy * side, P1[1] + hy * t + hx * side


for side, size, down in ((-62, 0.95, 87), (58, 1.0, 89), (0, 0.6, 190)):            # below the trusses, and with their feet down: these went through tray and truss
    n = 6
    for i in range(n):
        x, y = along(t0 - 60 + (t1 - t0 + 120) * (i + 1) / n, side)
        p.add('Bridge/Hoses', 'SM_Pipe', x, y, TRAY - down, yaw=H, pitch=90, scale=(size, size, (t1 - t0 + 120) / n / 1000), collide=True)
FROM, TO = -70, math.dist(P1, P2) - 5             # it begins behind the last cross beam of the truss
x, y = along((FROM + TO) / 2)
p.turned('Bridge/Tray', x, y, TRAY, TO - FROM, 170, 10, H)
for i in range(7):
    t = FROM + 60 + (TO - FROM - 120) * i / 6
    p.turned('Bridge/Tray', *along(t), TRAY - 9, 16, 210, 18, H, collide=False)
for side in (-79, 79):
    for u0, u1 in ((270, TO - 210),):
        p.rail('Bridge/Tray_Rail', *along(u0, side), *along(u1, side), TRAY)
for t in (FROM + 30, TO - 30):                  # it hangs on the bridge
    for side in (-88, 88):
        x, y = along(t, side)
        p.turned('Bridge/Tray', x, y, BRIDGE_Z - 60, 6, 6, BRIDGE_Z - 50 - TRAY, H, collide=False)
hang, HL = 750, 230                              # a piece of the walkway that got stuck half way down, long enough for a jump and for a careful step
p.turned('Bridge/Hanging', *along(hang), HUNG, 2 * HL, 190, 16, H)
for side in (-84, 84):
    for u in (-HL + 15, 60):
        p.turned('Bridge/Hanging', *along(hang + u, side), BRIDGE_Z + 1500, 5, 5, 1500 + BRIDGE_Z - HUNG + 2, H, collide=False)
        x, y = along(hang + u, side)
        p.block('Bridge/Hanging', x - 13, x + 13, y - 20, W + 5, BRIDGE_Z + 1499, BRIDGE_Z + 1525 + (2 if u > 0 else 0), collide=False)     # from the wall
    p.turned('Bridge/Hanging', *along(hang, side), HUNG - 15, 2 * HL, 12, 14, H, collide=False)
p.turned(place_lib.CLIP, *along(TO + 12), BRIDGE_Z - 20, 10, 260, BRIDGE_Z - 20 - TRAY, H)       # who jumps too far lands on the tray all the same
p.thread('Rim', 'Row_Thread_Rim', start=(900, W, 960), interval=0.4)        # it hangs in the corner on the right, torn off the walls. Lever_Ring makes it live again
for x, y, yaw, pitch in ((-W + 130, 8420, -78, 14), (-9240, W - 120, 202, -17), (-8180, W - 135, 172, 24)):       # the brackets it was torn from
    p.add('Thread/Torn', 'SM_Thread_Holder', x, y, 1150 - 30 * pitch / 14, yaw=yaw, pitch=pitch, roll=pitch)
LAD = along(TO - 14)
p.ladder('Ladder_Break', *LAD, TRAY, H + 180, BRIDGE_Z - TRAY)

# --- 5. The ledge on the wall at +Y, z 478 to -30 --------------------------------------------------------------------

Z = BRIDGE_Z - 2
p.ledge('East', '-y', W, -6300, -3390, Z, rails=[(-6290, -5632), (-4704, -3400)])
# The bridge meets it at an angle. Iron plates lie over the open corner, on two beams, and the railing goes on up to that of the ledge
EDGE_Y = W - 360


def from_end(t, side):
    """In the direction of the bridge from its end, and to the left of its middle"""
    return tuple(END[k] + d(END_H, t)[k] + d(END_H + 90, side)[k] for k in (0, 1))


def up_to(y, side):
    """How far it is from the end of the bridge to this y"""
    return (y - from_end(0, side)[1]) / d(END_H)[1]


for i, back in enumerate((30, 43, 34, 39)):
    side = -169 + 62 * i
    long = up_to(EDGE_Y + 34, side - 30) + back
    # 2 cm high on the bridge and 2 cm on the ledge, which lies a little lower
    p.add('Bridge/Plates', 'SM_Beam', *from_end(-back, side), BRIDGE_Z + 2, yaw=END_H, pitch=-math.degrees(math.atan2(2, long)), scale=(long / 1000, 61 / 60, 0.06), collide=True)
for side in (-185, -60):
    p.add('Bridge/Plates', 'SM_Beam', *from_end(0, side), Z - 0.7, yaw=END_H, scale=(up_to(EDGE_Y + 10, side) / 1000, 0.34, 1.0), collide=True)
p.add('Bridge/Plates', 'SM_Beam', -5215, EDGE_Y + 48, BRIDGE_Z - 58.5, yaw=-90, scale=(0.288, 0.5, 0.8), collide=True)           # from the ledge below the free corner of the bridge
p.rail('Bridge/Plates_Rail', *from_end(0, -194), *from_end(up_to(EDGE_Y + 9, -194), -194), BRIDGE_Z)
# Through a mass that grew over the ledge
p.block('East/Mass', -3400, -2150, 9560, 9702, Z - 620, Z + 900)
p.block('East/Mass', -3400, -2150, 9702, 10010, Z + 262, Z + 1300)
p.block('East/Mass', -3400, -2150, 9702, 10010, Z - 620, Z)
p.block('East/Mass', -3310, -2980, 9470, 9700, Z - 900, Z + 520)
p.block('East/Mass', -2700, -2260, 9380, 9700, Z - 380, Z + 1080)
p.block('East/Mass', -2960, -2720, 9420, 9700, Z + 300, Z + 700, collide=False)
for x in (-3220, -2905, -2590, -2275):
    p.block('East/Mass_Ribs', x - 14, x + 14, 9702, 9716, Z, Z + 262, collide=False)
    p.block('East/Mass_Ribs', x - 14, x + 14, 9702, 9999, Z + 246, Z + 263, collide=False)
for x, y, s, roll in ((-2900, 9560, 0.2, 90), (-2450, 9380, 0.17, 0)):
    p.add('East/Mass', 'SM_Layer_B', x, y + 4, Z - 200, yaw=-90, scale=(s, s, s))
for x, s in ((-3150, 0.5), (-2500, 0.62)):
    p.add('East/Mass', 'SM_Hanging_C', x, 9640, Z - 600, yaw=90, scale=(s, s, s))
# Gaps over the depth
p.ledge('East', '-y', W, -2160, -1180, Z, rails=[(-2150, -1400)])
p.ledge('East', '-y', W, -960, -300, Z - 60, rails=[(-800, -450)])
p.ledge('East', '-y', W, -60, 610, Z - 8, every=300)
p.add('East/Stair', 'SM_Stair', 1400, 9796, -30.5, yaw=180, collide=True)                # its railing stays clear of what runs along the wall
p.block('East/Stair', 640, 1400, 9975, 10005, -160, 440, collide=False)
for x in (760, 1010, 1260):
    p.block('East/Stair', x - 20, x + 20, 9690, 10005, -400, -30 + (1400 - x) * 0.6 - 25, collide=False)
p.ledge('East', '-y', W, 1395, 3400, -30, rails=[(1500, 2590)])                  # then 9.5 m are gone
p.ledge('East', '-y', W, 4350, 6300, -30, rails=[(4800, 5150), (6050, 6290)])
# A place to look at the ring
p.block('Balcony', 2600, 3400, 9060, 9645, -70, -30)
for x in (2660, 3340):
    p.block('Balcony', x - 25, x + 25, 9100, 9645, -120, -69, collide=False)
    p.turned('Balcony', x, 9580, -330, 990, 26, 26, 90, pitch=-30, collide=False)          # from the wall up to its outer edge
p.rail('Balcony/Rail', 2609, 9640, 2609, 9069, -30)
p.rail('Balcony/Rail', 2609, 9069, 3391, 9069, -30)
p.rail('Balcony/Rail', 3391, 9069, 3391, 9184, -30)              # between them one steps onto Lift_Home of place_ring.py. It hangs here without power until the very end
p.rail('Balcony/Rail', 3391, 9356, 3391, 9640, -30)
p.rows('Balcony/Things', rp.thing('SM_Chair_Wood', 2900, 9230, -30, -52))
p.rows('Balcony/Things', rp.thing('SM_Thermos', 2965, 9195, -30, 10))
# The post with the button of that platform (Home/Call in place_ring.py) got its power over the floor. The cable is torn, so one knows why nothing happens
for part in ('SM_Rim_Torn', 'SM_Rim_Torn_Copper'):
    p.single(f'Rim_{part[7:]}', part, 3379, 9420, -30, yaw=180, folder='Balcony')
p.add('Balcony/Cable', 'SM_Cable', 3363, 9750, -26, yaw=90, scale=(0.232, 0.6, 0.6))
p.add('Balcony/Cable', 'SM_Cable', 3363, 9978, -26, yaw=-90, pitch=90, scale=(0.16, 0.6, 0.6))
p.block('Balcony/Cable', 3339, 3387, 9958, 10004, 128, 190)

# Opposite of the balcony. It lights the platform beside it, and at the very end the way home from there begins with it
p.sphere('Sphere_Balcony', 3000, W, -30, -90, view=180, touch=320, later=[(L('Lever_Hoist'), 0), (L('Lever_Ring'), 180)])

# --- 5b. The hall of the hoist, behind the wall ---------------------------------------------------------------------------------
# The gangway over the next gap hangs 6 m too high. What holds it up is a weight in the hall, and the top of that weight is the only way over the well there.
# On the other side a passage leads around a wheel of 24 m and climbs to a gallery with the brake. Then the gangway sinks, the weight rises as far as the gallery, and is a bridge once more: back to the
# door, over a stair that one could see from the beginning. Nothing is ever cut off: before the brake the way back leads below, afterwards above.

FL, GAL, CEIL, WELL_Z = -30, 610, 1400, -1500        # floor of the hall, its gallery, its ceiling, the bottom of the well
HX0, HX1, HY0, HY1 = 1000, 4700, W + 60, 12640
WELL = (10900, 11700)                                # the well goes from wall to wall
HOIST_X, HOIST_T = 3000, GAL - FL                    # middle of the weight, and how far everything moves
IN_X, WINDOW = (1520, 1760), (3480, 4280, 330, 960)
SKIN = ('SM_Wall_Shaft_A', 'SM_Wall_Shaft_B', 'SM_Wall_Shaft_C')


def wall(group, side, plane, u0, u1, z0, z1, holes=(), thick=60, skin=True):
    """A wall whose face lies at `plane` and looks towards `side`. `holes`: (u0, u1, z0, z1). `skin`: the panels of the shaft on its face."""
    out, yaw = 1 if side[0] == '+' else -1, {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    us = sorted({u0, u1, *(u for h in holes for u in h[:2])})
    for a, b in zip(us, us[1:]):
        at = z0
        for low, high in sorted((h[2], h[3]) for h in holes if h[0] <= a and b <= h[1]) + [(z1, z1)]:
            if low - at > 1:
                q = sorted((plane - out * (6 if skin else 0), plane - out * thick))
                p.block(group, *((*q, a, b) if side[1] == 'x' else (a, b, *q)), at, low)
                if skin:
                    nu, nz = max(1, round((b - a) / 1000)), max(1, round((low - at) / 1000))
                    for i in range(nu):
                        for k in range(nz):
                            u = a + (b - a) * (i + 0.5) / nu
                            p.add(group + '_Skin', SKIN[(i + 2 * k + int(a)) % 3], *((plane, u) if side[1] == 'x' else (u, plane)), at + (low - at) * k / nz, yaw=yaw,
                                  scale=(0.55, (b - a) / nu / 1000, (low - at) / nz / 1000), collide=True)
            at = max(at, high)


# The wall towards the shaft. In front of the window it is plain, the gangway slides along it
# The long lift has a hole in the opposite wall, far below. While that place isn't loaded, this shows a deep hall in it. From inside of the lift it cannot be seen
MOUTH = p.single('Rim_Mouth', 'SM_Shaft_Mouth', -W - 104, -4000, -13000, folder='Far')
for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
    MOUTH.static_mesh_component.set_editor_property(key, False)

# 50 thick: at 60 their backs would lie in the plane of the wall of the hall
wall('Hoist/Front', '-y', W, 985, 3380, -1005, 1005, [(*IN_X, FL, 260)], thick=50)
wall('Hoist/Front', '-y', W, 3380, 4370, -1005, 1005, [WINDOW], thick=50, skin=False)
wall('Hoist/Front', '-y', W, 4370, 4985, -1005, 1005, thick=50)
wall('Hoist/Front', '-y', W, 3000, 5000, 1005, 2000, thick=50)      # behind the box of the ropes, one sees it from far below
for x in (IN_X[0] - 22, IN_X[1] + 22):               # frame of the door
    p.block('Hoist/Frame', x - 24, x + 24, W - 66, W + 66, FL - 20, 306)
p.block('Hoist/Frame', IN_X[0] - 70, IN_X[1] + 70, W - 74, W + 65, 258, 330)
p.block('Hoist/Frame', IN_X[0], IN_X[1], W - 20, W + 70, FL - 44, FL - 0.5)
for x in WINDOW[:2]:
    p.block('Hoist/Frame', x - 26, x + 26, W - 12, W + 78, WINDOW[2] - 40, WINDOW[3] + 40, collide=False)
for z in (WINDOW[2] - 20, WINDOW[3] + 20):
    p.block('Hoist/Frame', WINDOW[0] - 60, WINDOW[1] + 60, W - 10, W + 86, z - 22, z + 22, collide=False)
for x in (3740, 4010):                               # what is left of its bars
    p.block('Hoist/Frame', x - 7, x + 7, W + 22, W + 36, WINDOW[2], 520 if x < 4000 else 410, collide=False)
    p.block('Hoist/Frame', x - 7, x + 7, W + 22, W + 36, 860 if x < 4000 else 700, WINDOW[3], collide=False)

# The gangway with its guides, and the box its ropes run into
GX0, GX1 = 3400, 4350
gangway = p.mover('Hoist_Gangway', 'SM_Walkway', GX0 + 4, 9812, FL + HOIST_T, (0, 0, -HOIST_T), 62, 0, 'weight', scale=((GX1 - GX0 - 8) / 1000, 0.85, 1), acceleration=30.0)
for i, (x, y) in enumerate(((GX0 + 40, 9650), (GX0 + 40, 9976), (GX1 - 40, 9650), (GX1 - 40, 9976))):
    a = p.single(f'Hoist_Gangway_Rope_{i}', 'SM_Block', x, y, FL + HOIST_T + 515, scale=(0.05, 0.05, 10.5))
    if gangway:
        p.attach(a, gangway)
# Lamps below it, towards the window. From the lever one doesn't see the gangway, but one sees how its light goes down past the window
for i, x in enumerate((GX0 + 240, GX1 - 240)):
    for part, mesh, z, scale in (('Bulb', 'SM_LightStrip', 96, (1, 0.5, 0.8)), ('Case', 'SM_Block', 80, (0.16, 2.2, 0.12)), ('Arm', 'SM_Block', 66, (0.07, 0.6, 0.18))):
        a = p.single(f'Hoist_Gangway_{part}_{i}', mesh, x, 9958, FL + HOIST_T - z, yaw=90, scale=scale)
        if gangway:
            p.attach(a, gangway)
a = p.lamp('Hoist_Gangway_Lamp', (GX0 + GX1) / 2, 9930, FL + HOIST_T - 130, 18, 740, strip=0, color=COLD)          # short: beside it hangs the platform without power, which nobody should walk to
if gangway:
    p.attach(a, gangway)
for x in (GX0 + 45, GX1 - 45):
    p.block('Hoist/Guides', x - 16, x + 16, 9985, W + 4, -180, 1001, collide=False)
for x0, x1 in ((GX0 - 40, GX0 + 34), (GX1 - 34, GX1 + 40)):      # it comes to rest on these
    p.block('Hoist/Guides', x0, x1, 9655, W + 5, -170, FL - 59)
p.block('Hoist/Head', GX0 - 30, GX1 + 30, 9600, W + 10, 1000, 1690, collide=False)
for z in (1040, 1330, 1640):
    p.block('Hoist/Head', GX0 - 52, GX1 + 52, 9578, W + 9, z - 24, z + 24, collide=False)
for x in (GX0 + 120, (GX0 + GX1) / 2, GX1 - 120):
    p.block('Hoist/Head', x - 22, x + 22, 9586, W + 8, 990, 1700, collide=False)
for x in (GX0 + 45, GX1 - 45):          # its braces stand on the guides: beside them is the window, and no wall
    p.turned('Hoist/Head', x, 9800, 870, 502, 22, 26, 90, pitch=-42, collide=False)
p.add('Hoist/Head', 'SM_Pipe', GX0 - 120, W - 40, 1000, yaw=-90, scale=(0.45, 0.45, 0.8))

# Its shell
wall('Hoist/Wall', '+y', HY0, HX0, HX1, WELL_Z, CEIL, [(*IN_X, FL, 260), WINDOW], thick=4, skin=False)
p.block('Hoist/Wall', HX0, HX1, HY0 - 4, HY0 + 16, 1000, CEIL)              # up there the backs of the panels of the shaft come through
wall('Hoist/Wall', '+x', HX0, HY0, HY1, WELL_Z, CEIL, [(11780, 12020, GAL, 870)])
PALE = (10700, 12040, 790, 1316)                     # an opening at the height of the two wheels. Behind it stands mist, in front of it the wheels are black
wall('Hoist/Wall', '-x', HX1, HY0, HY1, WELL_Z, CEIL, [PALE])
for y in range(PALE[0] + 268, PALE[1] - 100, 268):
    p.block('Hoist/Pale', HX1 + 8, HX1 + 30, y - 9, y + 9, PALE[2] - 4, PALE[3] + 4, collide=False)
for z in (PALE[2] + 8, (PALE[2] + PALE[3]) / 2, PALE[3] - 8):
    p.block('Hoist/Pale', HX1 + 4, HX1 + 27, PALE[0] - 4, PALE[1] + 4, z - 10, z + 10, collide=False)
for x0, x1, y0, y1, z0, z1 in ((HX1 + 60, 6400, 10480, 12260, 763, 781), (HX1 + 60, 6400, 10480, 12260, 1470, 1500), (6400, 6440, 10480, 12260, 763, 1500),
                               (HX1 + 59, 6440, 10440, 10480, 763, 1500), (HX1 + 59, 6440, 12260, 12300, 763, 1500)):
    p.block('Hoist/Behind', x0, x1, y0, y1, z0, z1, collide=False)
for x, y, wide in ((5250, 10960, 46), (5600, 11560, 60), (5150, 11930, 34)):
    p.block('Hoist/Behind', x - wide, x + wide, y - wide, y + wide, 781, 1470, collide=False)
p.single('Hoist_Wheel_Dead', 'SM_Loft_Wheel', 5330, 11300, 1010, pitch=90, scale=(0.36, 0.36, 0.36), folder='Hoist')       # one more, that nothing turns any longer
p.haze('Hoist_Pale', 6150, 11370, 1090, 230, 1120, 470, (0.085, 0.122, 0.165), noise=-0.8)
wall('Hoist/Wall', '-y', HY1, HX0, HX1, WELL_Z, CEIL, [(4200, 4440, FL, 230)])
p.block('Hoist/Shell', HX0 - 60, HX1 + 60, HY0 - 56, HY1 + 60, CEIL, CEIL + 60)
p.block('Hoist/Shell', HX0 - 60, HX1 + 60, HY0 - 56, HY1 + 60, WELL_Z - 60, WELL_Z)
for x in range(1400, 4700, 660):                     # girders below the ceiling
    p.block('Hoist/Girders', x - 26, x + 26, HY0, HY1, CEIL - 80, CEIL + 1, collide=False)         # 7 cm above the teeth of the wheels
for y0, y1 in ((HY0, WELL[0]), (WELL[1], HY1)):
    p.block('Hoist/Floor', HX0, HX1, y0, y1, FL - 60, FL)
    p.block('Hoist/Floor', HX0, HX1, *((y1 - 90, y1 - 12) if y0 == HY0 else (y0 + 12, y0 + 90)), FL - 130, FL - 58, collide=False)
    for x in range(1260, 4700, 640):                 # it stands on walls that go down into the dark
        p.block('Hoist/Floor', x - 45, x + 45, y0, y1 - 30 if y0 == HY0 else y1, WELL_Z, FL - 59, collide=False)
for y in (WELL[0] - 6, WELL[1] + 6):                 # railings, open where the weight is
    for u0, u1 in ((HX0 + 10, HOIST_X - 318), (HOIST_X + 318, HX1 - 10)):
        p.rail('Hoist/Rail', u0, y, u1, y, FL)

# The weight on its two ropes
SHEAVE_K = 0.4                                       # size of its two wheels, and the radius at which the rope lies in them
SHEAVE = 612 * SHEAVE_K + 5
weight = p.mover('Hoist_Weight', 'SM_Shaft_Weight', HOIST_X, sum(WELL) / 2, FL, (0, 0, HOIST_T), 62, 0, 'weight', acceleration=30.0)
for i, x in enumerate((HOIST_X - 262, HOIST_X + 262)):
    a = p.single(f'Hoist_Weight_Rope_{i}', 'SM_Hoist_Rope', x, sum(WELL) / 2, FL + 760, scale=(1, 1, 14.4), data=(p.to_map(0, 0, CEIL - 340 + 25)[2],))    # not drawn above its wheel
    if weight:
        p.attach(a, weight)
    # Its rope runs over a wheel of 5.5 m that turns exactly as far as the weight rises, and down again on the other side
    out = -1 if i == 0 else 1
    wx, wy = x + out * SHEAVE, sum(WELL) / 2
    a = p.spawn(unreal.StratumTurntable, f'Hoist_Sheave_{i}', f'{p.tag}/Mechanisms', wx, wy + 56 * SHEAVE_K, CEIL - 340, rotation=unreal.Rotator(roll=90, pitch=0, yaw=0))
    leaf = a.get_editor_property('moving_mesh')
    leaf.set_static_mesh(p.mesh('SM_Loft_Wheel'))
    leaf.set_relative_scale3d(unreal.Vector(SHEAVE_K, SHEAVE_K, SHEAVE_K))
    p.put(a, stops=[0.0, out * math.degrees(HOIST_T / SHEAVE)], speed=math.degrees(62 / SHEAVE), ramp_time=62 / 30)
    for y in (wy - 74, wy + 98):
        p.block('Hoist/Sheaves', wx - 24, wx + 24, y - 11, y + 11, CEIL - 374, CEIL, collide=False)
    p.block('Hoist/Sheaves', wx - 15, wx + 15, wy - 86, wy + 110, CEIL - 355, CEIL - 325, collide=False)
    p.single(f'Hoist_Sheave_Rope_{i}', 'SM_Hoist_Rope_Arc', wx, wy, CEIL - 340, folder='Hoist')
    p.single(f'Hoist_Sheave_Rope_Down_{i}', 'SM_Hoist_Rope', wx + out * SHEAVE, wy, (WELL_Z + CEIL - 340) / 2, scale=(1, 1, (CEIL - 340 - WELL_Z) / 100), material='M_Crane_Rope', folder='Hoist')
    # A rail beside the weight, with a pale mark every meter and a long one every five: they pass by while it rises. It ends below the wheel, which needs the room to turn
    gx = HOIST_X + out * 344
    p.block('Hoist/Guides', gx - 10, gx + 10, wy - 16, wy + 16, WELL_Z, 818, collide=False)
    p.block('Hoist/Guides', gx - 15, gx + 15, wy - 22, wy + 22, 812, 824, collide=False)
    for k in range(-14, 9):
        wide = 34 if k % 5 == 0 else 18
        p.block('Hoist/Marks', gx - 11.5, gx + 11.5, wy - wide, wy + wide, k * 100 - 5, k * 100 + 5, collide=False)
    p.add('Hoist/Marks', 'SM_LightStrip', gx - out * 13, wy, GAL + 40, yaw=90 + out * 90, scale=(0.4, 0.09, 0.5))
# Its own lamp: it hangs on the rope and rises together with it
lamp = p.lamp('Hoist_Weight_Lamp', HOIST_X - 244, sum(WELL) / 2, FL + 238, 14, 1900, strip=0, color=COLD)
bulb = p.single('Hoist_Weight_Bulb', 'SM_LightStrip', HOIST_X - 252, sum(WELL) / 2, FL + 252, yaw=0, scale=(1, 0.22, 0.8))
if weight:
    p.attach(lamp, weight)
    p.attach(bulb, weight)
p.rows('Hoist/Pipes', [('SM_Pipe', x, y, z, yaw, 0.0, (s, s, 1.0), False) for x, y, yaw, s in ((HX1 - 70, 10700, 180, 0.7), (HX1 - 60, 10590, 180, 0.45), (HX0 + 66, 12400, 0, 0.6)) for z in (-1500, -600, 400)])

# The gallery: far side with the brake, near side with the stair down to the door
def deck(x0, x1, y0, y1, posts):
    p.block('Hoist/Gallery', x0, x1, y0, y1, GAL - 24, GAL)
    for y in (y0 + 14, y1 - 14):
        p.block('Hoist/Gallery', x0 + 3, x1 - 3, y - 11, y + 11, GAL - 62, GAL - 23, collide=False)
    for x, y in posts:
        p.block('Hoist/Gallery', x - 15, x + 15, y - 15, y + 15, FL, GAL - 61)
        p.block('Hoist/Gallery', x - 28, x + 28, y - 28, y + 28, FL, FL + 6, collide=False)


FAR, NEAR = (WELL[1], WELL[1] + 360), (WELL[0] - 380, WELL[0])
deck(HX0, 4300, *FAR, [(x, FAR[1] - 15) for x in (1300, 1950, 2600, 3420, 4250)])
deck(2100, 3400, *NEAR, [(x, NEAR[0] + 16) for x in (2130, 2700, 3380)])
deck(2952, 3400, HY0, NEAR[0], [(3380, HY0 + 200)])
for y, u0, u1 in ((FAR[0] + 6, HX0 + 8, HOIST_X - 318), (FAR[0] + 6, HOIST_X + 318, 4290), (FAR[1] - 6, HX0 + 8, 4290), (NEAR[1] - 6, 2110, HOIST_X - 318), (NEAR[1] - 6, HOIST_X + 318, 3390), (NEAR[0] + 6, 2110, 2944)):
    p.rail('Hoist/Rail', u0, y, u1, y, GAL)
p.rail('Hoist/Rail', 4294, FAR[0] + 8, 4294, FAR[1] - 8, GAL)
p.rail('Hoist/Rail', 2106, NEAR[0] + 8, 2106, NEAR[1] - 8, GAL)
p.rail('Hoist/Rail', 3394, HY0 + 8, 3394, NEAR[1] - 8, GAL)
STAIR = HOIST_T / 500                                # SM_Stair is 800 long and rises 500
FOOT = 2950 - 800 * STAIR
p.add('Hoist/Stair', 'SM_Stair', FOOT, 10290, FL - 0.5, yaw=0, scale=(STAIR, 1.05, STAIR), collide=True)
for k in (0.45, 0.8):
    p.block('Hoist/Gallery', FOOT + 1024 * k - 14, FOOT + 1024 * k + 14, 10150, 10430, FL, FL + HOIST_T * k - 46, collide=False)

BRAKE = (3400, FAR[0] + 84)                          # one stands on its +X side: behind it the weight comes up, and to the left the gangway sinks past the window
p.add('Hoist/Brake', 'SM_Post_Pipes', *BRAKE, GAL, yaw=0, collide=True)
MASTED = (BRAKE[0] - 8, BRAKE[1], GAL + 345)         # from its pipes one goes on up, and there the ropes to the shoes on both wheels begin. High enough that nobody walks into them
p.block('Hoist/Brake', MASTED[0] - 2.5, MASTED[0] + 2.5, MASTED[1] - 2.5, MASTED[1] + 2.5, GAL + 160, MASTED[2] + 12, collide=False)
p.block('Hoist/Brake', MASTED[0] - 13, MASTED[0] + 13, MASTED[1] - 6, MASTED[1] + 6, MASTED[2] - 10, MASTED[2] + 10, collide=False)
# The back of the lever: a box with a lid, four screws, and the clamp in which the rod up to the ropes starts. One walks past it before one sees the lever
x, y = BRAKE
p.block('Hoist/Brake', x - 21.5, x - 2.8, y - 11.9, y + 11.9, GAL + 99, GAL + 152, collide=False)
p.block('Hoist/Brake', x - 23.5, x - 21.4, y - 9.6, y + 9.6, GAL + 102, GAL + 149, collide=False)
for u in (-7.6, 7.6):
    for z in (105, 146):
        p.block('Hoist/Brake', x - 24.6, x - 23.4, y + u - 1.1, y + u + 1.1, GAL + z - 1.1, GAL + z + 1.1, collide=False)
p.block('Hoist/Brake', x - 14.5, x - 1.5, y - 7, y + 7, GAL + 153, GAL + 178, collide=False)
for out in (-1, 1):
    wx, wy = HOIST_X + out * (262 + SHEAVE), sum(WELL) / 2
    top, end = CEIL - 330, (wx, wy + 126, CEIL - 440)
    p.block('Hoist/Brake', wx - 9, wx + 9, wy + 112, wy + 124, end[2] - 14, top, collide=False)          # the arm of the shoe
    p.block('Hoist/Brake', wx - 44, wx + 44, wy + 30, wy + 113, end[2] - 26, end[2] + 6, collide=False)
    flat = math.dist(MASTED[:2], end[:2])
    p.add('Hoist/Brake', 'SM_Cable', *MASTED, yaw=math.degrees(math.atan2(end[1] - MASTED[1], end[0] - MASTED[0])), pitch=math.degrees(math.atan2(end[2] - MASTED[2], flat)),
          scale=(math.dist(MASTED, end) / 1000, 0.32, 0.32))
p.lever('Lever_Hoist', *BRAKE, GAL + 125, 0, [(L('Hoist_Gangway'), ACT.MOVE_TO_END, 0.6), (L('Hoist_Weight'), ACT.MOVE_TO_END, 0.6),
                                                 (L('Hoist_Sheave_0'), ACT.MOVE_TO_END, 0.6), (L('Hoist_Sheave_1'), ACT.MOVE_TO_END, 0.6)])
p.rows('Hoist/Things', rp.thing('SM_Stool', BRAKE[0] + 640, FAR[0] + 280, GAL, 40))
p.rows('Hoist/Things', rp.thing('SM_Thermos', BRAKE[0] + 640, FAR[0] + 280, GAL + 45, 10))

# The passage behind it. Half way it is broken, but there is no rock behind its wall: something turns there, and the way goes around it
PY, BREAK = 13300, (2660, 2900)                      # the middle of the passage, and the hole in the floor


def room(group, x0, x1, y0, y1, z0, z1, **holes):
    """Four walls, floor and ceiling. `holes`: left, right (x0 and x1), front, back (y0 and y1): [(u0, u1, z0, z1)]"""
    for side, plane, u0, u1, key in (('+x', x0, y0, y1, 'left'), ('-x', x1, y0, y1, 'right'), ('+y', y0, x0 - 60, x1 + 60, 'front'), ('-y', y1, x0 - 60, x1 + 60, 'back')):
        wall(group, side, plane, u0, u1, z0 - 60, z1 + 60, holes.get(key, ()), skin=False)
    p.block(group, x0, x1, y0, y1, z0 - 60, z0)
    p.block(group, x0, x1, y0, y1, z1, z1 + 60)


p.block('Hoist/Passage', 4140, 4500, HY1 + 58, 12761, FL - 60, FL)
room('Hoist/Passage', 4040, 4600, 12760, 13520, FL, 270, front=[(4200, 4440, FL, 230)], left=[(PY - 120, PY + 120, FL, 230)])
for x in (4110, 4320, 4530):
    p.block('Hoist/Passage_Ribs', x - 12, x + 12, 12760, 13520, 240, 271, collide=False)
p.rows('Hoist/Passage', rp.curve([(3980, PY, FL), (3160, PY, FL)], 'corridor', ribs=300))
# What is left of the broken part: one wall and two torn floors. Behind them it is full of rubble, the way goes out through the hole
p.block('Hoist/Passage', 2399, 3161, PY - 180, PY - 120, FL - 40, 270)
p.block('Hoist/Passage', BREAK[1], 3161, PY - 121, PY + 150, FL - 46, FL)
p.block('Hoist/Passage', 2399, BREAK[0], PY - 121, PY + 128, FL - 46, FL)
for x0, x1, y1 in ((2960, 3161, PY + 70), (2760, 2961, PY - 30), (2399, 2640, PY + 100)):
    p.block('Hoist/Passage', x0, x1, PY - 121, y1, 230, 270, collide=False)
for x, y, top, long, wide, thick, yaw, pitch in ((2440, PY + 10, 150, 250, 190, 34, 80, 40), (2500, PY - 70, 90, 190, 120, 28, 20, -28), (2430, PY + 60, 228, 180, 130, 30, 110, 12)):
    p.turned('Hoist/Rubble', x, y, top, long, wide, thick, yaw, pitch=pitch)
p.block('Hoist/Rubble', 2370, 2399, PY - 180, PY + 180, FL - 40, 270)
for i in range(11):                                  # iron out of the torn edges
    side = i % 2
    p.turned('Hoist/Iron', (BREAK[1] - 22) if side else (BREAK[0] + 22), PY - 100 + 23 * i, FL - 12 - 5 * (i % 3), 70 + 9 * (i % 4), 2.4, 2.4, 180 * side + 9 * (i % 3 - 1), pitch=-9 * (i % 3), collide=False)
p.add('Hoist/Iron', 'SM_Pipe', 2399, PY - 96, 190, yaw=0, pitch=-90, scale=(0.16, 0.16, 0.762))

# Around the broken part it is closed, down to the ground of the cave: nobody looks out of the world through the torn floor
SX0, SX1, SY0, SY1 = 2371, 3162, PY - 180, PY + 233
p.block('Hoist/Break', SX0 - 31, SX0, SY0 - 60, SY1, -1760, 1000)
p.block('Hoist/Break', SX0 - 31, SX1 + 60, SY0 - 60, SY0, -1760, 1000)
for y0, y1, z0, z1 in ((SY0, PY - 158, -1760, 1000), (PY + 158, SY1, -1760, 1000), (PY - 158, PY + 158, -1760, FL - 8), (PY - 158, PY + 158, 262, 1000)):
    p.block('Hoist/Break', SX1, SX1 + 60, y0, y1, z0, z1)
p.block('Hoist/Break', SX0 - 31, SX1 + 60, SY0 - 60, SY1, 960, 1000.5)
p.block('Hoist/Break', SX0 - 31, SX1 + 60, SY0 - 60, SY1, -1760.5, -1700)
p.haze('Hoist_Break', (SX0 + SX1) / 2, PY + 20, -1050, 330, 190, 520, (0.030, 0.042, 0.056), noise=-1.0)

# The cave of the wheel: 36 x 40 m, and a gallery all the way around the wheel, 1.5 m from its teeth
CAVE = (640, 4300, PY + 290, 17600, -1700, 1750)
WX, WY, WZ, WK = 2440, 15300, 330, 1.75
OUT_X = (2000, 2240)                                 # where the gallery goes back into the wall
wall('Hoist/Cave', '+y', CAVE[2], CAVE[0], CAVE[1], CAVE[4], CAVE[5], [(*OUT_X, FL, 230), (2430, 3130, -420, 640), (2720, 3130, 640, 900)], thick=58, skin=False)
wall('Hoist/Cave', '+x', CAVE[0], *CAVE[2:])
wall('Hoist/Cave', '-x', CAVE[1], *CAVE[2:])
wall('Hoist/Cave', '-y', CAVE[3], *CAVE[:2], *CAVE[4:])
p.block('Hoist/Cave', *CAVE[:4], CAVE[5], CAVE[5] + 60, collide=False)
p.block('Hoist/Cave', *CAVE[:4], CAVE[4] - 60, CAVE[4], collide=False)
for x in (CAVE[0], CAVE[1]):                         # ribs, so that its walls have a size
    for y in range(14200, 17500, 800):
        p.block('Hoist/Cave', *sorted((x, x + (70 if x < WX else -70))), y - 60, y + 60, CAVE[4], CAVE[5], collide=False)
p.drifter('Hoist_Wheel', 'SM_Hoist_Wheel', WX, WY, WZ, turn=5.0, scale=(WK, WK, WK), rotation=unreal.Rotator(roll=90, pitch=0, yaw=0))
for y in (WY - 330, WY + 330):                       # what carries it
    p.block('Hoist/Cave', WX - 70, WX + 70, y - 85, y + 85, CAVE[4], WZ + 50, collide=False)
    p.block('Hoist/Cave', WX - 150, WX + 150, y - 70, y + 70, WZ - 90, WZ + 90, collide=False)
p.block('Hoist/Cave', WX - 34, WX + 34, WY - 400, WY + 400, WZ - 34, WZ + 34, collide=False)
# A second one far behind it, half in the pit. No lamp reaches it, so it turns black in front of the mist that rises there
p.drifter('Hoist_Wheel_Back', 'SM_Hoist_Wheel', WX + 280, 16960, WZ - 960, turn=-9.0, scale=(0.95, 0.95, 0.95), rotation=unreal.Rotator(roll=90, pitch=0, yaw=0))
for y in (16960 - 190, 16960 + 190):
    p.block('Hoist/Cave', WX + 230, WX + 330, y - 45, y + 45, CAVE[4], WZ - 930, collide=False)
p.block('Hoist/Cave', WX + 254, WX + 306, 16960 - 240, 16960 + 240, WZ - 986, WZ - 934, collide=False)
# Work lamps on both bearings shine along its spokes, and cold light from the corner of the roof runs over the teeth: its shape is what one should see first
for i, (side, over) in enumerate(((-1, 1), (1, -1))):
    x, y = WX + over * 250, WY + side * 372
    p.block('Hoist/Lamps', x - 6, x + 6, y - 6, y + 6, WZ - 60, WZ + 226, collide=False)
    p.block('Hoist/Lamps', *sorted((WX, x + over * 6)), y - 8, y + 8, WZ - 76, WZ - 58, collide=False)
    p.lamp(f'Hoist_Axle_{i}', x, y, WZ + 236, 43, 2300, yaw=90, strip=130, offset=0, color=COLD)
    p.haze(f'Hoist_Axle_{i}', x, y, WZ + 236, 210, 210, 180, (0.016, 0.022, 0.030), noise=-1.6)
# It hangs from the ceiling in front of the wheel and looks down so steeply that its upper edge never touches the ceiling or a wall close to it
ex, ey, ez = WX - 600, WY - 700, CAVE[5] - 100
p.spot('Hoist_Edge', ex, ey, ez, (WX, WY, ez - 922), 520, 4200, 40, 10, shadows=False)
turn = math.degrees(math.atan2(WY - ey, WX - ex))
ax, ay = d(turn, math.sqrt(0.5))
p.add('Hoist/Lamps', 'SM_LightStrip', ex, ey, ez, yaw=turn, pitch=-45, scale=(1, 0.3, 2.2))
p.add('Hoist/Lamps', 'SM_Block', ex - 34 * ax, ey - 34 * ay, ez + 34 * math.sqrt(0.5), yaw=turn, pitch=-45, scale=(0.56, 1.36, 0.7))
for side in (-74, 74):                               # the fork that holds it
    x, y = ex - 34 * ax + d(turn + 90, side)[0], ey - 34 * ay + d(turn + 90, side)[1]
    p.block('Hoist/Lamps', x - 4, x + 4, y - 4, y + 4, ez + 14, CAVE[5] + 1, collide=False)

# What drives it, on the floor of the cave: a pinion in its teeth, an axle in two bearings, a box with gears and a motor three times as high as a person. Beside it the light of
# whoever looked after it, and a way over the floor to a drum with a rope for the hook over the motor. Nobody can get down there, it is made to be seen from the gallery
PIT, PINION, MESH = CAVE[4], -55.0, 13.3333          # the floor, where the pinion sits, and its turn at which its teeth meet the gaps of the wheel (SM_Hoist_Pinion)
PX, PZ = WX + d(PINION, 851.5 * WK)[0], WZ + d(PINION, 851.5 * WK)[1]
BASE = PZ - 540                                      # top of the block of concrete under all of it
pinion = p.drifter('Hoist_Pinion', 'SM_Hoist_Pinion', PX, WY, PZ, turn=-5.0 * 40 / 12, scale=(WK, WK, WK), rotation=unreal.Rotator(roll=90, pitch=-MESH, yaw=0))
if pinion:                                      # the same iron as the wheel, its texture in the size of the pinion
    pinion.get_editor_property('mesh').set_material(0, unreal.EditorAssetLibrary.load_asset(f'{place_lib.KIT}/M_Hoist_Iron_Pinion'))
p.block('Hoist/Drive', 2740, PX + 340, 13760, 15720, PIT, BASE, collide=False)
p.block('Hoist/Drive', 2700, PX + 380, 13720, 15760, PIT, PIT + 45, collide=False)
for y in (WY - 300, WY + 300):
    p.add('Hoist/Drive', 'SM_Crane_Bearing', PX, y, BASE, yaw=90, scale=(0.9, 0.9, 0.9))
y0, y1 = WY - 860, WY - 600                          # the box: a lower and an upper half, screwed together at the height of the axle
for x0, x1, a0, a1, z0, z1 in ((PX - 190, PX + 190, y0, y1, BASE + 20, PZ - 9), (PX - 225, PX + 225, y0 - 22, y1 + 22, PZ - 12, PZ + 12), (PX - 172, PX + 172, y0 + 12, y1 - 12, PZ + 9, PZ + 190),
                               (PX - 120, PX + 120, y0 + 40, y1 - 40, PZ + 186, PZ + 226), (PX - 230, PX + 230, y0 - 14, y1 + 14, BASE, BASE + 26)):
    p.add('Hoist/Drive', 'SM_Bar', (x0 + x1) / 2, (a0 + a1) / 2, (z0 + z1) / 2, scale=((x1 - x0) / 100, (a1 - a0) / 100, (z1 - z0) / 100))
for x in (PX - 130, PX, PX + 130):                   # ribs on both halves
    p.add('Hoist/Drive', 'SM_Bar', x, (y0 + y1) / 2, (BASE + PZ) / 2, scale=(0.14, (y1 - y0 + 30) / 100, (PZ - BASE - 40) / 100))
    p.add('Hoist/Drive', 'SM_Bar', x, (y0 + y1) / 2, PZ + 100, scale=(0.12, (y1 - y0 + 4) / 100, 2.0))
for y in (y0 - 32, y1 + 2):                          # where the axles go in
    p.add('Hoist/Drive', 'SM_Pipe', PX, y, PZ, roll=90, scale=(1.05, 1.05, 0.03))
p.add('Hoist/Drive', 'SM_Crane_Motor', PX, y0 - 338, PZ, yaw=-90, roll=180, scale=(1.64, 1.64, 1.64))                  # in the hall of the crane it hangs, here it stands
p.add('Hoist/Drive', 'SM_Bar', 2830, 14850, BASE + 100, scale=(0.7, 1.6, 2.0))                                          # its switches, with two small lights
for y in (14815, 14885):
    p.add('Hoist/Drive', 'SM_LightStrip', 2793, y, BASE + 165, yaw=180, scale=(0.4, 0.03, 0.3))
for i, y in enumerate((14830, 14850, 14870)):        # and the cables from there to the motor
    p.add('Hoist/Drive', 'SM_Pipe', 2860 + 8 * i, y, BASE + 4, roll=-90, scale=(0.05, 0.05, 0.76 - 0.02 * i))
    p.add('Hoist/Drive', 'SM_Pipe', 2860 + 8 * i, y - 760 + 20 * i, BASE + 4, yaw=180, pitch=90, scale=(0.05, 0.05, (PX - 130 - 2860) / 1000))
# The place of whoever looked after it
for name, x, y, z, yaw in (('SM_Table_Folding', 2808, 14130, 0, 0), ('SM_Toolbox_Open', 2804, 14108, 74, 12), ('SM_Kettle', 2816, 14160, 74, 40), ('SM_Stool', 2905, 14205, 0, 20),
                           ('SM_Bucket_Tall', 2800, 14270, 0, 0), ('SM_Jerrycan', 2836, 14290, 0, 25), ('SM_Jerrycan', 2806, 14322, 0, -10), ('SM_Crate_Wood', 2830, 14420, 0, 8),
                           ('SM_Hose_Coil', 2960, 14330, 0, 0), ('SM_Bucket_Dented', 3000, 14400, 0, 70)):
    p.rows('Hoist/Service', [(*row[:7], False) for row in rp.thing(name, x, y, BASE + z, yaw)])
p.post_lamp('Hoist_Work', 2786, 13990, BASE, 0, 32, 1500, 240, color=COLD)
for x0, a0, x1, a1 in ((2748, 13768, PX + 330, 13768), (2748, 13768, 2748, 14510), (2748, 14730, 2748, 15710), (PX + 332, 13768, PX + 332, 15710)):
    p.rail('Hoist/Service', x0, a0, x1, a1, BASE)
p.add('Hoist/Service', 'SM_Walkway', 1960, 14620, BASE - 0.5, scale=(0.78, 0.6, 1))
STEP = (BASE - PIT) / 500
p.add('Hoist/Service', 'SM_Stair', 1960 - 800 * STEP, 14620, PIT - 0.5, scale=(STEP, 0.66, STEP))
for x in (2060, 2400, 2660):
    p.block('Hoist/Service', x - 10, x + 10, 14540, 14700, PIT, BASE - 30, collide=False)
for y in (13606, 13646):                             # a ladder that once came down from the gallery. Its upper part is gone
    p.block('Hoist/Service', 3498, 3503, y - 2.5, y + 2.5, BASE - 1, BASE + 960, collide=False)
for k in range(28):
    p.block('Hoist/Service', 3499, 3502, 13607, 13645, BASE + 30 + 33 * k, BASE + 33 + 33 * k, collide=False)
# The drum, the rope over two wheels below the ceiling, and the hook over the motor
RX, RY, RZ = 1180, 14250, PIT + 330
for part in ('SM_Crane_Drum', 'SM_Crane_Drum_Rope', 'SM_Crane_Drum_Rims'):
    p.add('Hoist/Service', part, RX, RY, RZ, pitch=90, scale=(0.55, 0.55, 0.55))
for x in (RX - 335, RX + 335):
    p.add('Hoist/Service', 'SM_Crane_Bearing', x, RY, PIT, scale=(0.55, 0.55, 0.55))
LINE_Y, LINE_Z = RY + 281 * 0.55, CAVE[5] - 190
for x, out in ((RX, 1), (PX, -1)):
    p.add('Hoist/Service', 'SM_Crane_Sheave', x + 90 * out, LINE_Y, LINE_Z)
    for side in (-26, 26):
        p.block('Hoist/Service', x + 90 * out - 12, x + 90 * out + 12, LINE_Y + side - 4, LINE_Y + side + 4, LINE_Z - 24, CAVE[5] + 1, collide=False)
HOOK_Z = PZ + 560
p.add('Hoist/Service', 'SM_Cable', RX, LINE_Y, RZ, pitch=90, scale=((LINE_Z - RZ) / 1000, 0.8, 0.8))
p.add('Hoist/Service', 'SM_Cable', RX + 90, LINE_Y, LINE_Z + 90, scale=((PX - RX - 180) / 1000, 0.8, 0.8))
p.add('Hoist/Service', 'SM_Cable', PX, LINE_Y, LINE_Z, pitch=-90, scale=((LINE_Z - HOOK_Z) / 1000, 0.8, 0.8))
p.add('Hoist/Service', 'SM_Shaft_Hook', PX, LINE_Y, HOOK_Z, yaw=30, scale=(0.055, 0.055, 0.055))
# Behind the wheel: a spare rope wheel on beams, a tank for oil on its feet, pipes along the wall, and a lamp low behind all of it
p.single('Hoist_Wheel_Spare', 'SM_Loft_Wheel', 1700, 16560, PIT + 130 * 0.62 + 30, yaw=17, scale=(0.62, 0.62, 0.62), folder='Hoist')
for y in (16330, 16560, 16790):
    p.block('Hoist/Service', 1260, 2140, y - 16, y + 16, PIT, PIT + 30, collide=False)
p.add('Hoist/Service', 'SM_Pipe', 2720, 16700, PIT + 325, yaw=180, pitch=90, scale=(3, 3, 0.62))
p.add('Hoist/Service', 'SM_Pipe', 3345, 16700, PIT + 440, yaw=180, pitch=90, scale=(0.3, 0.3, 0.45))       # out of the tank and up the wall
for y, z, s in ((17420, 75, 0.95), (17270, 42, 0.5)):
    for i in range(4):
        p.add('Hoist/Service', 'SM_Pipe', 720 + 885 * i, y, PIT + z, yaw=180, pitch=90, scale=(s, s, 0.885))
for x, s in ((3600, 0.8), (3780, 0.45)):
    for i in range(3):
        p.add('Hoist/Service', 'SM_Pipe', x, 17600 - 111 * s, PIT + 1150 * i, yaw=-90, scale=(s, s, 1.15))
p.wall_lamp('Hoist_Floor', 2480, CAVE[3] - 60, PIT + 330, -90, 36, 2500, 200, color=COLD)
GE, GW, GF, GB = 3930, 950, 13830, 16330             # middle lines of the gallery: east, west, front, back
HOP = (2560, 2320)                                   # a piece is missing at the back


def bridge(x0, y0, x1, y1):
    long, yaw = math.dist((x0, y0), (x1, y1)), math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(1, round(long / 1000))
    for i in range(n):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        p.add('Hoist/Bridge', 'SM_Walkway', x, y, FL, yaw=yaw, scale=(long / n / 1000, 0.66, 1), collide=True)


bridge(3131, GF, GE - 160, GF)
bridge(GE, GF + 160, GE, GB - 160)
bridge(GE - 160, GB, HOP[0], GB)
bridge(HOP[1], GB, GW + 160, GB)
bridge(GW, GB - 160, GW, GF + 160)
bridge(GW + 160, GF, OUT_X[0] - 20, GF)
for x, y, sx, sy in ((GE, GF, 1, -1), (GE, GB, 1, 1), (GW, GB, -1, 1), (GW, GF, -1, -1)):           # corners
    p.block('Hoist/Bridge', x - 160, x + 160, y - 160, y + 160, FL - 30, FL)
    p.block('Hoist/Bridge', x - 150, x + 150, y - 150, y + 150, FL - 58, FL - 29, collide=False)
    p.rail('Hoist/Rail', x + sx * 153, y - 158, x + sx * 153, y + 158, FL)
    p.rail('Hoist/Rail', x - 158, y + sy * 153, x + 158, y + sy * 153, FL)
    for q in (-1, 1):
        p.block('Hoist/Rods', x + sx * 150 - 6, x + sx * 150 + 6, y + q * 150 - 6, y + q * 150 + 6, FL - 60, CAVE[5], collide=False)
for x, y in ((GE, WY - 200), (GW, WY - 200), (3100, GB), (1700, GB)):                             # and it hangs on rods in between
    along_y = y != GB
    for q in (-146, 146):
        p.block('Hoist/Rods', x + (q if along_y else 0) - 5, x + (q if along_y else 0) + 5, y + (0 if along_y else q) - 5, y + (0 if along_y else q) + 5, FL - 70, CAVE[5], collide=False)
    p.block('Hoist/Rods', x - (155 if along_y else 12), x + (155 if along_y else 12), y - (12 if along_y else 155), y + (12 if along_y else 155), FL - 84, FL - 59, collide=False)
p.block('Hoist/Bridge', BREAK[1] - 60, 3130, PY + 149, GF + 160, FL - 34, FL)         # out of the hole
p.rail('Hoist/Rail', BREAK[1] - 52, CAVE[2] + 10, BREAK[1] - 52, GF + 152, FL)
p.rail('Hoist/Rail', BREAK[1] - 52, GF + 152, 3130, GF + 152, FL)
p.block('Hoist/Bridge', OUT_X[0] - 20, OUT_X[1] + 60, PY + 219, GF + 160, FL - 34, FL)       # and back in
p.rail('Hoist/Rail', OUT_X[1] + 52, CAVE[2] + 10, OUT_X[1] + 52, GF + 152, FL)
p.rail('Hoist/Rail', OUT_X[0] - 20, GF + 152, OUT_X[1] + 60, GF + 152, FL)
# Behind the gallery: mist that rises out of the pit, the wheel stands black in front of it. Both are far wider than the cave, the walls cut them off long before their rim, or they read as
# round patches. The one at the back is gone before it gets to the ceiling, and thin enough that one still sees the wall
p.haze('Hoist_Cave', WX + 30, 17280, -1500, 5200, 260, 3200, (0.042, 0.061, 0.083), noise=-0.9)
p.haze('Hoist_Cave_Front', WX + 30, 13740, 1550, 4600, 120, 1380, (0.016, 0.023, 0.031), noise=-1.0)      # and one for the look back from the far side, high above the heads

# Up to the gallery of the hall
room('Hoist/Climb', 540, 2300, PY - 220, PY + 220, FL, 900, back=[(*OUT_X, FL, 230)], front=[(600, 840, GAL, 850)])
p.block('Hoist/Climb', 540, 1960 - 1024 - 60, PY - 220, PY + 220, FL, GAL)       # full below the landing
p.add('Hoist/Climb', 'SM_Stair', 1900, PY, FL - 0.5, yaw=180, scale=(STAIR, 1.05, STAIR), collide=True)
for x in (1000, 1480, 1960):
    p.block('Hoist/Climb', x - 14, x + 14, PY - 220, PY + 220, 850, 901, collide=False)
p.rows('Hoist/Passage', rp.curve([(720, PY - 279, GAL), (720, 12240, GAL)], 'corridor', ribs=260))
room('Hoist/Climb', 560, HX0 - 60, 11680, 12180, GAL, 870, right=[(11780, 12020, GAL, 870)], back=[(600, 840, GAL, 870)])

p.haze('Hoist_Well', 2300, sum(WELL) / 2, -1500, 1500, 330, 700, (0.070, 0.100, 0.135), noise=-1.0)
p.lamp('Hoist_Well', 3900, sum(WELL) / 2, -1000, 70, 1850, color=COLD, strip=0)
p.fall_zone('Fall_Tank_Behind', -9480, -9110, 2150, 2520, 150, 340, (-9775, 2361, 476), 180)     # a ledge that nobody gets off again, one can jump down to it from the frame of the door
p.fall_zone('Fall_Tank_Wall', TX - 1200, TX - 1050, 3390, 3640, 110, 340, (-10856, 2612, 0), 128)      # the same on the other side, below the end of the upper ledge
p.fall_zone('Fall_Tank_Below', TX - 905, TX + 905, TY - 905, TY + 905, -220, 70, (-10856, 2612, 0), 128)      # what holds the ledge from below: one gets there from Tank/Across, but not up again. The middle of the body counts
p.fall_zone('Fall_Hoist_Well', HX0, HX1, WELL[0] - 10, WELL[1] + 10, WELL_Z - 200, FL - 60, (2500, 10640, FL), 45)
p.fall_zone('Fall_Hoist_Break', CAVE[0], CAVE[1], PY - 130, 15290, -2200, FL - 60, (3420, PY, FL), 180)
p.fall_zone('Fall_Hoist_Hop', CAVE[0], CAVE[1], 15290, CAVE[3], -2200, FL - 60, (GE, GB, FL), 180)
p.fall_zone('Fall_Hoist_Gap', 3390, 4360, 8600, W, -1440, FL - 40, (3150, W - 190, FL), 0)
p.sphere('Sphere_Gangway', 4660, W, FL, -90, view=0, later=())

# --- 6. Down through older structure behind the wall, z -30 to -980 ------------------------------------------------------

EAST_Y = W - 185
DX, UX = 5600, 5450                              # doors into the wall and out of it again
for x0, x1, z0, z1 in ((4985, DX - 120, -30, 1005), (DX + 120, 7015, -30, 1005), (DX - 120, DX + 120, 260, 1005), (4985, UX - 120, -1005, -30), (UX + 120, 7015, -1005, -30), (UX - 120, UX + 120, -690, -30)):
    p.block('Old/Front', x0, x1, W, W + 60, z0, z1)
p.add('Old/Frames', 'SM_Portal', DX, W, -30, yaw=-90, collide=True)
for x, wide, top in ((UX - 141, 44, -668), (UX + 139, 40, -640)):        # the lower one is only a hole that somebody propped up
    p.block('Old/Frames', x - wide / 2, x + wide / 2, W - 40, W + 74, -985, top)
p.turned('Old/Frames', UX, W + 10, -648, 380, 96, 36, 0, pitch=2.5)
p.turned('Old/Frames', UX + 214, W - 30, -780, 420, 24, 24, 0, pitch=-71, collide=False)
for z in (420, 700, -400, -560):
    p.block('Old/Front_Ribs', 4985, 7015, W - 16, W, z - 24, z + 24, collide=False)
for x in (6200, 6480, 6540):
    p.add('Old/Front_Ribs', 'SM_Pipe', x, W - 24, -30 if x > 6300 else 330, yaw=-90, scale=(0.35, 0.35, 0.62))
Y0, Y1, X0, X1 = W + 60, W + 1500, 4900, 7100    # the cavity
p.block('Old/Shell', X0 - 60, X0, Y0, Y1, -1700, 700)
p.block('Old/Shell', X1, X1 + 60, Y0, Y1, -1700, 700)
p.block('Old/Shell', X0 - 60, X1 + 60, Y1, Y1 + 60, -1700, 700)
p.block('Old/Shell', X0 - 60, X1 + 60, Y0, Y1 + 60, 700, 760)
p.block('Old/Shell', X0 - 60, X1 + 60, Y0 - 10, Y1 + 60, -1760, -1700)
p.block('Old/Shell', X0 - 60, X1 + 60, Y0 - 60, Y0, -1760, -1005)
# Repairs: plates over holes in the walls, and on the floors where they gave way. Flat enough to walk over
for kind, x, y, z, yaw in (('B', 2700, HY0, 560, 90), ('A', 3180, HY0, 1130, 90), ('C', 4470, HY0, 700, 90), ('A', 4560, HY0, 250, 90), ('B', HX1, 10380, 330, 180), ('C', HX1, 11150, 470, 180),
                           ('A', HX1, 12330, 930, 180), ('B', 4985 + 190, W, 320, -90), ('A', 5290, W, -760, -90), ('C', 6760, W, -500, -90)):
    p.add('Hoist/Patches' if y != W else 'Old/Patches', f'SM_Rim_Patch_{kind}', x, y, z, yaw=yaw)
for kind, x, y, z, turn in (('A', -W + 200, -420, 0, 12), ('C', -W + 170, 1020, 0, 95), ('B', 5830, 10190, -30, 78), ('C', 2300, EAST_Y, -30, 4), ('A', 5000, EAST_Y - 20, -30, -8), ('B', -5150, EAST_Y, Z, 88)):
    p.add('First/Patches' if x < -9000 else 'Old/Patches' if y > W else 'East/Patches', f'SM_Rim_Patch_{kind}', x, y, z - 1.2, yaw=turn, pitch=90)
SLABS = ((5380, 6250, Y0 - 62, 10480, -30), (6420, 7100, 10060, 10860, -255), (5960, 7100, 11060, Y1, -495), (4900, 5740, 10900, Y1, -735), (4900, 6250, Y0 - 62, 10700, -980))
for i, (x0, x1, y0, y1, z) in enumerate(SLABS):
    p.block('Old/Slabs', x0, x1, y0, y1, z - 45, z)
    for k in range(3):                          # what is left of the beams that carried them
        y = y0 + (y1 - y0) * (0.2 + 0.3 * k)
        p.block('Old/Slab_Beams', x0 + 20, x1 - 20 - 60 * (k % 2), y - 14, y + 14, z - 90, z - 44, collide=False)
    for _ in range(4):                          # iron that sticks out of the broken edge
        u = r.uniform(0.1, 0.9)
        x = x0 if i in (1, 2) else x1
        p.turned('Old/Iron', x + (-18 if i in (1, 2) else 18), y0 + (y1 - y0) * u, z - r.uniform(12, 30), r.uniform(40, 90), 2.4, 2.4, r.uniform(-20, 20), r.uniform(-25, 15), collide=False)
for x, y in ((X0 + 130, 10800), (X1 - 130, 10950), (6330, Y1 - 120), (X0 + 130, Y1 - 130), (X1 - 140, Y1 - 150)):
    p.block('Old/Posts', x - 55, x + 55, y - 55, y + 55, -1700, 700)
    for z in (-1300, -640, 60, 520):
        p.block('Old/Posts', x - 66, x + 66, y - 66, y + 66, z - 18, z + 18, collide=False)
for x, y, s in ((X0 + 2, 10900, 0.3), (X1 - 2, 11000, 0.33)):
    p.add('Old/Layers', 'SM_Layer_A', x, y, -1100, yaw=0 if x < 6000 else 180, scale=(s, s, s))
p.add('Old/Layers', 'SM_Layer_A', 6000, Y1 - 2, -900, yaw=-90, scale=(0.1, 0.4, 0.4))          # flat: the way to the next slab leads past it, one meter away
for x, y, s, z0 in ((4990, 10260, 0.55, -1700), (5110, 10200, 0.35, -1700), (7010, 11300, 0.5, -1700), (6930, 11420, 0.3, -1700)):       # pipes from the bottom to the ceiling
    for z in range(z0, 700, 800):
        p.add('Old/Pipes', 'SM_Pipe', x, y, z, yaw=0 if x < 6000 else 180, scale=(s, s, 0.8), collide=True)
for x, y, s, high in ((5400, 11300, 0.24, 0.24), (6750, 11300, 0.2, 0.19)):      # 36 m long at full size, nothing at the height of a head
    p.add('Old/Layers', 'SM_Hanging_B', x, y, 704, yaw=90, scale=(s, s, high))
for x, y, z in ((5647, 11345, -735), (5228, 11340, -735), (6602, 11333, -495), (6956, 11338, -495)):      # its hoses that reach the slabs are in the way of whoever walks there
    p.block(place_lib.CLIP, x - 8, x + 8, y - 8, y + 8, z, z + 250)
# On the first slab: what fell, a hose that still leads across the gap, and the bars of its broken edge
for mesh, x, y, yaw, k in (('SM_Rubble', 6120, 10130, 30, 0.8), ('SM_Rubble', 5480, 10345, 200, 0.55), ('SM_Rebar', 5760, 10370, 5, 0.9)):
    p.add('Old/Rubble', mesh, x, y, -30, yaw=yaw, scale=(k, k, k))
# Three hoses side by side, wide enough to walk on: over the slab, and at 35 degrees down to the next one
for y in (10430, 10445, 10460):
    p.add('Old/Hoses', 'SM_Pipe', 5395, y, -22.8, yaw=180, pitch=90, scale=(0.12, 0.12, 0.853))
    p.add('Old/Hoses', 'SM_Pipe', 6246, y, -22.4, yaw=180, pitch=125, scale=(0.12, 0.12, 0.43))
for x in (5560, 5900, 6190):                         # straps, they hold the three together
    p.block('Old/Hoses', x - 3, x + 3, 10421.5, 10468.5, -29, -14.8, collide=False)
for u in (110, 290):
    p.turned('Old/Hoses', 6250 + 0.819 * u, 10445, -14.6 - 0.574 * u, 6, 47, 15, 0, pitch=-35, collide=False)
p.block(place_lib.CLIP, 5395, 6250, 10423, 10467, -29.5, -15.6)
p.add(place_lib.CLIP, 'SM_Block', 5822, 10403.1, -27.5, roll=-18.5, scale=(8.55, 0.4535, 0.1), collide=True)     # up onto them from the side
p.turned(place_lib.CLIP, 6421, 10445, -135.3, 417.5, 44, 8, 0, pitch=-35)
for x0, x1, top in ((6424, 6492, -194), (6492, 6538, -226)):                 # nobody gets wedged in the corner below them
    p.block(place_lib.CLIP, x0, x1, 10424, 10466, -255, top)
p.fall_zone('Fall_Old', X0, X1, Y0, Y1, -1900, -1040, (5600, 10200, -30), 45)      # there is no way out of the pit below the slabs
p.haze('Rim_Old', 6050, 10800, -1560, 1000, 680, 560, (0.10, 0.135, 0.18), noise=-1.2)
p.lamp('Rim_Old_Below', 6100, 10900, -1450, 60, 1900, color=COLD, strip=0)

# --- 7. Outside again: down along the wall and out to the pillar, z -980 to -2400 ------------------------------------------

p.ledge('Down', '-y', W, 4690, 5900, -980, rails=[(4900, 5890)])
p.add('Down/Stair', 'SM_Stair', 3900, 9780, -1480.5, yaw=0, collide=True)             # 30 cm from the middle of the ledge: panels of the wall stand out up to 62 cm, and its handrail has to pass them
p.ledge('Down', '-y', W, 2700, 3905, -1480, rails=[(2950, 3890)])
p.ledge('Down', '-y', W, 1300, 2460, -1630, rails=[(1500, 2250)])
p.ledge('Down', '-y', W, 95, 1040, -1810)
p.add('Down/Stair', 'SM_Stair', -700, 9780, -2310.5, yaw=0, collide=True)
p.ledge('Down', '-y', W, -960, -695, -2310, every=200)
p.ledge('Down', '-y', W, -2300, -955, -2400, 460, rails=[(-2290, -1720), (-1280, -970)])
for x0, z in ((3900, -1480), (-700, -2310)):
    for x in (x0 + 140, x0 + 390, x0 + 640):
        p.block('Down/Stair_Posts', x - 20, x + 20, 9660, 10005, z - 330, z + (x - x0) * 0.6 - 25, collide=False)
p.sphere('Sphere_Pier', -1900, W, -2400, -90, view=-90)
PIER = (9545, 5200)
n = 4
for i in range(n):
    y = PIER[0] - (PIER[0] - PIER[1]) * i / n
    p.add('Pier', 'SM_Walkway', -1500, y, -2400.5, yaw=-90, scale=((PIER[0] - PIER[1]) / n / 1000, 1, 1), collide=True)
    p.add('Pier', 'SM_Truss', -1500, y, -2621, yaw=-90, scale=((PIER[0] - PIER[1]) / n / 1000, 1, 1))
for y in (8400, 6700):                          # it hangs from above
    for x in (-1715, -1285):
        p.turned('Pier/Rods', x, y, 1600, 7, 7, 4180, 0, collide=False)
    p.block('Pier/Rods', -1740, -1260, y - 22, y + 22, -2596, -2566, collide=False)
for y in (8400, 6700):
    p.block('Pier/Rods', -1800, -1200, y - 40, y + 40, 1590, 1660, collide=False)
    p.block('Pier/Rods', -1560, -1440, y - 40, W, 1660, 1740, collide=False)

# --- Lamps -----------------------------------------------------------------------------------------------------------------------
# Orange ones stand beside the way and are dark until the player has come close (on_trail() in place_lib.py). White ones light the halls and are on from the start: they show from
# far away where a hall goes on, how deep it is and where its floors end

AIR = (330, 62)                                 # the lit air around a lamp on a wall: size, and how far from its glass. Not for walls with a room behind them, it would come out on the other side
for hall, zones in (('Tank', (0, 1, 2)), ('Hoist', (3, 4)), ('Old', (3,))):
    p.trail_zones[hall] = [f'Here_rim_{i}' for i in zones]


def hung(label, x, y, z, yaw, intensity=12, radius=1400, reach=750):
    """A lamp of the trail over the gallery around the wheel, on two thin rods from the ceiling of the cave. `yaw`: across its length."""
    c, s = d(yaw)
    p.housing((x, y, z + 9.5), (0, 0, -1), (-s, c, 0), yaw, 110, 0.5, 0, 0.0, -90.0)
    for q in (-46, 46):
        p.turned('Hoist/Rods', x - s * q, y + c * q, CAVE[5], 3, 3, CAVE[5] - z - 10, yaw, collide=False)
    p.on_trail(label, 'SM_Lamp_Trail', (x, y, z), (x, y, z - 30), intensity, radius, yaw, -90.0, scale=(1.2, 0.275, 0.5), trail='Hoist', reach=reach)


# The first ledge. The one at the door only comes on when the player walks on: before that they look into the shaft, where nothing orange is lit yet
p.wall_lamp('Short', -W + 60, -1250, 300, 0, 9, 900, 120, trail=True, reach=650)
p.wall_lamp('Short_2', -W + 60, SHORT + 420, 330, 0, 0, 900, 120, high=0.8, light=False, trail=True, reach=650)          # only its glass, the one beside it has the light
p.wall_lamp('Door', -W + 60, 1140, 330, 0, 14, 1700, 160, trail=True, reach=480)
p.wall_lamp('Tank_Door', -W + 60, 1720, 340, 0, 16, 1700, 150, trail=True)
# The tank
for label, a, z, strength, radius, near in (('Tank_1', 252, 350, 10, 1500, 800), ('Tank_Ladder', 171, 330, 10, 1300, 650), ('Tank_2', 190, 860, 17, 1900, 850), ('Tank_Lever', 235, MID + 330, 10, 1100, 700),
                                            ('Tank_3', 98, 1330, 15, 1700, 900)):
    x, y = d(a, 1172)
    p.bracket_lamp('Tank/Lamps', label, TX + x, TY + y, z, a - 180, 70 if a == 190 else 60, strength, radius, trail='Tank', near=near)
# One lamp deep in the tank, on a pole in the water: it shines up the round wall, and the ledge and the paddles stand black in front of it
sx, sy = d(DEEP_LAMP[0], DEEP_LAMP[1])
p.lamp('Rim_Tank_Deep', TX + sx, TY + sy, WATER + 105, 94, 1900, strip=0, color=COLD)
p.add('Tank/Lamps', 'SM_LightStrip', TX + sx, TY + sy, WATER + 105, yaw=DEEP_LAMP[0] + 180, scale=(1, 0.35, 1.0))
p.turned('Tank/Lamps', TX + sx, TY + sy, WATER + 142, 26, 170, 14, DEEP_LAMP[0], collide=False)
p.turned('Tank/Lamps', TX + d(DEEP_LAMP[0], DEEP_LAMP[1] + 14)[0], TY + d(DEEP_LAMP[0], DEEP_LAMP[1] + 14)[1], WATER + 130, 12, 12, 260, DEEP_LAMP[0], collide=False)
p.haze('Rim_Tank_Below', TX + d(DEEP_LAMP[0], 760)[0], TY + d(DEEP_LAMP[0], 760)[1], WATER + 150, 420, 520, 210, (0.019, 0.027, 0.036), noise=-1.2, yaw=DEEP_LAMP[0])
# Pale light falls through the hole and right across the tank
(ax, ay), (bx, by) = d(-20, 1190), d(158, 1060)
p.haze('Rim_Tank_Beam', TX + (ax + bx) / 2, TY + (ay + by) / 2, 430, 1240, 240, 170, (0.034, 0.049, 0.066), noise=-0.8, yaw=-21, pitch=17)
p.lamp('Rim_Tank_Pale', TX + d(-20, 1010)[0], TY + d(-20, 1010)[1], 700, 55, 1900, color=COLD, strip=0)
wx, wy = d(-20, 1760)
p.light_area(p.haze('Rim_Tank_Window', TX + wx, TY + wy, 800, 70, 900, 720, (0.009, 0.013, 0.018), noise=-0.5, yaw=-20), ['Here_rim_1'])      # pale air outside of the hole in its wall,
# behind the balcony. Only for those inside: from the first door it covered a seventh of the picture and nobody saw it
# Along the drops, over the bridge and along the ledge
p.wall_lamp('Drops', -W + 60, 5080, 1180, 0, 24, 2200, 180, trail=True, reach=800, air=AIR)
p.wall_lamp('Break', -W + 60, 6250, 800, 0, 24, 2300, 200, trail=True, reach=800, air=AIR)
for i, (t, side) in enumerate(((0.55, -186), (0.8, 186))):
    q = parts[-1]
    x, y = (q[1][k] + (q[2][k] - q[1][k]) * t - d(q[3] - 90)[k] * side for k in (0, 1))
    if i:
        p.post_lamp('Bridge_1', x, y, BRIDGE_Z, q[3], 22, 2200, 260, trail=True, reach=900, air=(240, 0))
    else:                                       # 5 m away from the other one. Dark on the way there
        p.post_lamp('Return_Bridge', x, y, BRIDGE_Z, q[3], 22, 2200, 260, trail='Return', reach=1100, air=(240, 0))
# Whoever comes home at the end walks this way a second time, and all of its lamps are on already. So others between them wait for that, without power until the last lever
p.trail_power.add('Return')
p.wall_lamp('Return_Balcony', 3120, W - 60, 300, -90, 14, 1200, 140, trail='Return', reach=900)
p.wall_lamp('Return_Stair', 1250, W - 60, Z + 260, -90, 16, 1700, 150, trail='Return', reach=1000)
p.wall_lamp('Return_Ledge', -380, W - 60, Z + 330, -90, 20, 2000, 170, trail='Return', reach=1000, air=AIR)
p.ceiling_lamp('Return_Mass', -2330, W - 145, Z + 150, 0, 9, 1100, 120, trail='Return', reach=900)
p.wall_lamp('Return_East', -3700, W - 60, Z + 330, -90, 20, 2000, 170, trail='Return', reach=1000, air=AIR)
p.lamp('Rim_Tray', *along(TO - 160, -60), TRAY + 250, 3.2, 1100, strip=0, color=COLD)
p.wall_lamp('East_1', -4600, W - 60, Z + 330, -90, 22, 2200, 180, trail=True, reach=900, air=AIR)
p.wall_lamp('Mass', -2780, W - 40, Z + 200, -90, 7, 900, 80, high=0.7, trail=True, reach=750)
p.wall_lamp('Gaps', -1060, W - 60, Z + 330, -90, 24, 2200, 180, trail=True, reach=950, air=AIR)
p.wall_lamp('Stair_1', 300, W - 60, Z + 330, -90, 16, 1900, 160, trail=True, reach=850)
p.wall_lamp('Hoist_Door', 1960, W - 60, 330, -90, 20, 1500, 170, trail=True, reach=800)
p.wall_lamp('Balcony', 2640, W - 60, 300, -90, 18, 1100, 140, trail=True)                         # for the chair and the sphere. Not for the platform beside it, which has no power until the very end
# The hall of the hoist. White: its lever, what comes in through the opening behind the two wheels, the far end, and low behind the weight, so that posts and weight stand in front of it
p.post_lamp('Hoist_Lever', BRAKE[0] + 240, FAR[1] - 40, GAL, -90, 28, 2400, 250, color=COLD)
p.lamp('Rim_Hoist_Pale', HX1 - 130, 11370, 1070, 210, 2300, color=COLD, strip=0)
p.wall_lamp('Hoist_West', HX0, 11330, 330, 0, 50, 1450, 170, color=COLD)
p.wall_lamp('Hoist_Low', 3240, HY1 - 60, FL + 62, -90, 40, 1700, 170, color=COLD)
# The way through it
p.wall_lamp('Hoist_In', 1980, HY0, 250, 90, 14, 1300, 130, trail='Hoist')
p.wall_lamp('Hoist_Near', 2700, NEAR[0] + 32, 130, 90, 9, 1100, 100, high=0.7, slope=90, trail='Hoist')          # upright on a post of the gallery
p.wall_lamp('Hoist_Far', 3900, HY1 - 40, 230, -90, 14, 1400, 130, trail='Hoist')
p.wall_lamp('Hoist_Passage', 4560, 13000, 190, 180, 12, 1400, 110, high=0.8, trail='Hoist')
p.ceiling_lamp('Hoist_Passage_2', 3600, PY, 100, 0, 8, 950, 90, trail='Hoist', reach=600)
p.wall_lamp('Hoist_Passage_3', 3050, PY - 100, 170, 90, 9, 1000, 90, high=0.8, trail='Hoist', reach=600)          # over the torn edge
p.wall_lamp('Hoist_Out', 3330, CAVE[2] + 20, 190, 90, 14, 1400, 110, high=0.8, trail='Hoist')                      # outside, over the gap between the wall and the gallery. Somebody fell there in the dark
p.post_lamp('Hoist_Corner', GE + 140, GF - 60, FL, 180, 12, 1500, 250, trail='Hoist')
hung('Hoist_Side', GE, 15060, FL + 262, 90)
p.post_lamp('Hoist_Cave', GE + 140, GB + 60, FL, 180, 16, 1900, 250, trail='Hoist')
hung('Hoist_Hop', sum(HOP) / 2, GB, FL + 270, 0, reach=900)
p.post_lamp('Hoist_Corner_2', GW - 140, GB + 60, FL, 0, 14, 1600, 250, trail='Hoist')
hung('Hoist_Side_2', GW, 15060, FL + 262, 90)
p.post_lamp('Hoist_Corner_3', GW - 140, GF - 60, FL, 0, 12, 1400, 250, trail='Hoist')
p.wall_lamp('Hoist_Back', OUT_X[0] - 80, CAVE[2] + 20, 190, 90, 12, 1200, 110, high=0.8, trail='Hoist')
p.wall_lamp('Hoist_Stair', 2120, PY - 200, 190, 90, 11, 1200, 110, high=0.8, trail='Hoist')                        # opposite of the opening: it shows the foot of the stair
p.wall_lamp('Hoist_Climb', 580, PY, GAL + 215, 0, 16, 2100, 120, high=0.8, shadows=True, trail='Hoist', reach=900)
p.ceiling_lamp('Hoist_Gallery', 720, 12500, GAL + 120, 90, 8, 950, 90, trail='Hoist', reach=700)
p.wall_lamp('Hoist_Gallery_1', 580, 11900, GAL + 190, 0, 10, 1200, 110, high=0.8, trail='Hoist')                   # opposite of the opening to the hall
for i, x in enumerate((1950, 2760)):
    p.post_lamp(f'Hoist_Gallery_{i + 2}', x, FAR[1] - 40, GAL, -90, 11, 1300, 230, trail='Hoist')
p.wall_lamp('Hoist_Return', 3180, HY0, GAL + 230, 90, 10, 1200, 110, high=0.8, trail='Hoist')
# Down through the older structure. White ones hang low on the walls behind the slabs, so their broken edges stand black in front of them and one sees the next one
p.wall_lamp('Old_Door', DX - 420, W - 60, 300, -90, 22, 1500, 180, trail=True)
p.wall_lamp('Old_In', 6060, Y0 + 20, 190, 90, 11, 1200, 110, high=0.8, trail='Old')
p.wall_lamp('Old_Room', X1, 10480, -70, 180, 15, 1500, 130, color=COLD)
p.wall_lamp('Old_1', 5700, Y1 - 60, -470, -90, 9, 1300, 120, shadows=True, trail='Old', reach=900)
p.wall_lamp('Old_3', 6560, Y1, -330, -90, 15, 1300, 150, color=COLD)
p.wall_lamp('Old_2', UX, Y0 + 60, -636, 90, 16, 1500, 160, trail='Old', reach=850)                        # above the way out
for label, x, z, strength, radius in (('Down_1', 5180, -640, 22, 1500), ('Down_Stair', 3480, -1130, 18, 1500), ('Down_2', 2580, -1180, 20, 1500), ('Down_3', 1180, -1380, 18, 1700), ('Down_4', -180, -1750, 18, 1900)):
    p.wall_lamp(label, x, W - 60, z, -90, strength, radius, 180, trail=True, reach=850)
p.wall_lamp('Pier', -1250, W - 60, -2060, -90, 24, 2200, 180, trail=True, reach=900, air=AIR)
p.post_lamp('Pier_1', -1500 + 186, 7100, -2400, 0, 20, 2300, 260, trail=True, reach=1000, air=(240, 0))

# --- Sound, zones ---------------------------------------------------------------------------------------------------------------

p.sound('Rim_Wind', 'Wind_Open_Loop', -8800, 1500, 300, 0.5, 6000)
p.sound('Rim_Tank', 'Hum_Loop', TX, TY, -500, 0.4, 1800, 0.6)
p.sound('Rim_Tank_Deep', 'Cavern_Loop', TX - 300, TY, -700, 0.5, 2400)
p.sound('Rim_Old', 'Wind_Loop', 6000, 10800, -900, 0.4, 1800, 0.7)
p.sound('Rim_Hoist', 'Hum_Loop', 3000, 11300, -600, 0.5, 2400, 0.55)
p.sound('Rim_Hoist_Wheel', 'Cavern_Loop', WX, WY, 200, 0.6, 3000, 0.8)
p.sound('Rim_Hoist_Turning', 'Rumble_Loop', WX, WY, 100, 0.3, 2600, 0.55)
p.sound('Rim_Pier', 'Wind_Open_Loop', -1500, 7500, -2300, 0.45, 4000, 0.9)
p.here(-10400, -8200, -2400, 1900, -4000, 1700, 'rim first ledge')
p.here(-11400, -8300, 1900, 4400, -4000, 1900, 'rim tank')
p.here(-10400, -5000, 4400, 10400, -4500, 2200, 'rim bridge')
p.here(-5000, 7300, 8300, 12000, -5000, 1600, 'rim east')
p.here(300, 4840, 11900, 17800, -4000, 1800, 'rim hoist')
p.here(-2300, -700, 5000, 8300, -6000, -1500, 'rim pier')
p.mood('Tank', TX - 1200, TX + 1100, TY - 1150, TY + 1150, LOW - 100, 1900, 'inside', priority=1, blend=2.0, fog_density=0.005)
p.mood('Hoist', 480, 4760, HY0 + 40, CAVE[3], WELL_Z, CAVE[5], 'inside', priority=1, blend=2.0, fog_density=0.005)
p.mood('Old', X0, X1, Y0 + 40, Y1, -1700, 700, 'inside', priority=1, blend=2.0, fog_density=0.005)

# --- Route --------------------------------------------------------------------------------------------------------------------------

EDGE = -W + 185                                # middle of the ledges
EAST = W - 190
p.go('walk', EDGE, 500, 0)
p.go('shot', '01_FirstView', 13, 22)
p.go('shot', '02_Short', -110, 0)
p.go('walk', EDGE, 880, 0)
p.go('expect', 'Sphere_Rim')
p.go('shot', '03_Tank', 90, 6)
p.go('jump', EDGE, GAP_1[0] - 40, EDGE, GAP_1[1] + 90, 0)
p.go('walk', EDGE, 2010, 0)
for x, y, z in rp.ledge_points(IN, 0, IN_A, -135, TX, TY):
    p.go('walk', x, y, z)
p.go('expect', 'Sphere_Tank')
p.go('shot', '04_InTheTank', 45, 12)
p.go('shot', '05_Hole', 45, -28)
for x, y, z in rp.ledge_points(IN, 0, -135, -177, TX, TY)[1:]:
    p.go('walk', x, y, z)
LX, LY = TX + d(180, 1050)[0], TY + 20
for a in (172, 176):
    x, y = d(a, 1050)
    p.go('walk', TX + x, TY + y, 0)
p.go('climb', LX, LY, 0, MID, 90)
for x, y, z in rp.ledge_points(IN, MID, 186, 206, TX, TY):
    p.go('walk', x, y, z)
for a in (209, 217, 226, 234, 242.5):
    x, y = d(a, 1035 if a < 230 else 1060)
    p.go('walk', TX + x, TY + y, MID)
p.go('use', 'Lever_Tank')
p.go('shot', '06_Ramp', 60, 15)
p.go('wait', 'Tank_Ramp', 1)
for a in (250, 261.25):
    x, y = d(a, 1040)
    p.go('walk', TX + x, TY + y, MID)
p.go('walk', TX - ox * 300, TY - oy * 300, MID + 500 * (908 - 300) / 1840)
p.go('shot', '07_OnTheRamp', -15, 8)
p.go('walk', TX + ox * 700, TY + oy * 700, 1000 - 500 * (932 - 700) / 1840)
p.go('walk', TX + ox * 1030, TY + oy * 1030, 1000)
p.go('walk', EDGE, 4640, 1000)
p.go('shot', '08_Drops', 60, -8)
for (_, y1, _), (y0, _, z) in zip(STEPS, STEPS[1:]):
    p.go('jump', EDGE, y1 - 40, EDGE, y0 + 90, z)
p.go('walk', EDGE, 6500, BRIDGE_Z)
p.go('expect', 'Sphere_Break')
p.go('walk', -9600, 6330, BRIDGE_Z)
p.go('shot', '09_Bridge', 45, 0)
for x, y, z in rp.curve_points(way[:2] + [way[2]], 'bridge', 80, 500):
    if (x - P1[0]) * hx + (y - P1[1]) * hy < -10 and (x - way[0][0]) * hx + (y - way[0][1]) * hy > 50:
        p.go('walk', x, y, z)
p.go('walk', *(P1[k] + d(H1, 380)[k] for k in (0, 1)), BRIDGE_Z)
p.go('shot', '10_Broken', H, -20)
p.go('walk', *(P1[k] + d(H1, 400)[k] for k in (0, 1)), BRIDGE_Z)
p.go('jump', *(P1[k] + d(H1, 440)[k] for k in (0, 1)), *along(hang - 60), HUNG)
p.go('walk', *along(hang + 120), HUNG)
p.go('jump', *along(hang + HL - 30), *along(hang + HL + 200), TRAY)
p.go('walk', *along(TO - 80), TRAY)
p.go('climb', *LAD, TRAY, BRIDGE_Z, H + 180)
for x, y, z in rp.curve_points(way, 'bridge', 80, 500):
    if (x - P2[0]) * hx + (y - P2[1]) * hy > 150 and y < W - 260:
        p.go('walk', x, y, z)
p.go('walk', -5200, EAST, Z)
p.go('shot', '11_BackToTheTank', 218, 4)
p.go('walk', -3500, EAST, Z)
p.go('walk', -2100, 9850, Z)
p.go('jump', -1220, EAST, -860, EAST, Z - 60)
p.go('jump', -340, EAST, 40, EAST, Z - 8)
p.go('walk', 560, EAST, Z - 8)
p.go('shot', '12_Stair', 0, -12)
p.go('walk', 1480, EAST, -30)
p.go('walk', 3000, EAST, -30)
p.go('expect', 'Sphere_Balcony')
p.go('walk', 3080, 9200, -30)
p.go('shot', '13_Ring', -31, 45)
p.go('shot', '14_Pillar', -110, -10)
p.go('walk', 3130, 9270, -30)                   # the platform that goes nowhere, see place_ring.py
p.go('shot', '14b_DeadPlatform', 4, 8)
p.go('walk', 3620, 9290, -30)
p.go('use', 'Button_Lift_Home')
p.go('still', 'Lift_Home')
p.go('shot', '14c_RailsUp', 100, 68)
p.go('walk', 3250, 9270, -30)
p.go('walk', 3000, EAST, -30)
p.go('walk', 3200, EAST, -30)
p.go('shot', '15_GangwayUp', 0, 28)
DOOR_X = sum(IN_X) / 2
p.go('walk', DOOR_X, EAST, -30)
p.go('walk', DOOR_X, 10290, FL)
p.go('shot', '16_Hoist', 38, 4)
p.go('walk', DOOR_X, 10720, FL)
p.go('walk', HOIST_X, 10720, FL)
p.go('shot', '17_Weight', 100, -10)
p.go('walk', HOIST_X, 11980, FL)
p.go('walk', 4320, 12380, FL)
p.go('walk', 4320, PY, FL)
p.go('walk', 3300, PY, FL)
p.go('walk', BREAK[1] + 90, PY, FL)
p.go('shot', '18_Behind', 108, 6)
p.go('walk', BREAK[1] + 60, 13700, FL)
p.go('walk', 3131, GF, FL)
p.go('walk', GE, GF, FL)
p.go('walk', GE, 14600, FL)
p.go('shot', '18b_Teeth', 135, 12)
p.go('walk', GE, GB, FL)
p.go('walk', HOP[0] + 50, GB, FL)
p.go('shot', '18c_BehindTheWheel', -100, 14)
p.go('jump', HOP[0] + 40, GB, HOP[1] - 90, GB, FL)
p.go('walk', GW, GB, FL)
p.go('walk', GW, GF, FL)
p.go('walk', sum(OUT_X) / 2, GF, FL)
p.go('walk', sum(OUT_X) / 2, PY, FL)
p.go('walk', 1930, PY, FL)
p.go('walk', 860, PY, GAL)
p.go('walk', 720, PY, GAL)
p.go('walk', 720, 11900, GAL)
p.go('walk', 1100, 11900, GAL)
p.go('shot', '19_Gallery', -14, -14)
p.go('walk', BRAKE[0] + 60, FAR[0] + 230, GAL)
p.go('walk', BRAKE[0] + 145, BRAKE[1] + 6, GAL)
p.go('use', 'Lever_Hoist')
p.go('sleep', 3.0)
p.go('shot', '20_Rises', -165, 0)
p.go('wait', 'Hoist_Weight', 1)
p.go('wait', 'Hoist_Gangway', 1)
p.go('shot', '21_Window', -80, 0)
p.go('walk', BRAKE[0] + 60, FAR[0] + 230, GAL)
p.go('walk', HOIST_X, FAR[0] + 170, GAL)
p.go('walk', HOIST_X, sum(WELL) / 2, GAL)
p.go('shot', '22_OnTheWeight', -60, -24)
p.go('walk', HOIST_X, NEAR[1] - 180, GAL)
p.go('walk', 3170, NEAR[1] - 180, GAL)
p.go('walk', 3170, 10290, GAL)
p.go('walk', 2980, 10290, GAL)
p.go('walk', FOOT - 40, 10290, FL)
p.go('walk', DOOR_X, 10290, FL)
p.go('walk', DOOR_X, EAST, -30)
p.go('walk', 3200, EAST, -30)
p.go('shot', '23_GangwayDown', 0, 0)
p.go('walk', 4660, EAST, -30)
p.go('expect', 'Sphere_Gangway')
p.go('walk', DX, EAST, -30)
p.go('walk', DX, 10300, -30)
p.go('walk', 5990, 10345, -30)
p.go('shot', '24_Old', 48, -24)
p.go('walk', 6150, 10300, -30)
p.go('jump', 6215, 10320, 6560, 10380, -255)
p.go('walk', 6700, 10790, -255)
p.go('jump', 6700, 10825, 6700, 11160, -495)
p.go('walk', 6120, 11250, -495)
p.go('shot', '25_OldDeep', 236, -24)
p.go('jump', 5995, 11250, 5620, 11250, -735)
p.go('walk', 5300, 11000, -735)
p.go('jump', 5300, 10935, 5300, 10600, -980)
p.go('walk', UX, 10300, -980)
p.go('walk', UX, EAST, -980)
p.go('shot', '26_Out', -120, 5)
p.go('walk', 4760, EAST, -980)
p.go('walk', 3800, EAST, -1480)
p.go('jump', 2740, EAST, 2370, EAST, -1630)
p.go('jump', 1340, EAST, 950, EAST, -1810)
p.go('walk', 180, EAST, -1810)
p.go('walk', -800, EAST, -2310)
p.go('walk', -1300, EAST, -2400)
p.go('walk', -1760, 9760, -2400)
p.go('expect', 'Sphere_Pier')
p.go('walk', -1500, 9400, -2400)
p.go('shot', '27_Pier', -90, 6)
p.go('walk', -1500, 5400, -2400)

p.reflection('Rim_Tank', TX, TY, 250, 1500)
p.reflection('Rim_Hoist', 2900, 11300, 500, 2200)
p.reflection('Rim_Cave', WX, 14400, 300, 2600)
p.reflection('Rim_Old', 6000, 10700, -400, 1500)
p.bench('403_FirstView', EDGE, 500, 165, 13, 20)
p.bench('404_Tank', TX + 700, TY - 500, 165, 100, 10)
p.bench('405_Bridge', -9600, 6330, BRIDGE_Z + 165, 40, 0)
p.bench('406_Balcony', 3080, 9200, 135, -70, 10)
p.bench('406b_Wheel', GE, GF, FL + 165, 135, 6)
p.bench('407_Pier', -1500, 7600, -2235, -80, 12)
# What is in the halls behind the wall doesn't have to shine while one stands in the shaft: the first view of the game looks right at them
look.only_from(p, 'Tank', ('Rim_Tank_Deep', 'Rim_Tank_Pale', 'Haze_Rim_Tank_Below', 'Haze_Rim_Tank_Beam'), ('Here_rim_0', 'Here_rim_1', 'Here_rim_2'))
look.only_from(p, 'Hoist', ('Hoist_Axle_*', 'Hoist_Edge', 'Rim_Hoist_Work', 'Rim_Hoist_Floor', 'Hoist_Well', 'Hoist_Weight_Lamp', 'Hoist_Gangway_Lamp', 'Rim_Hoist_Lever', 'Rim_Hoist_Pale', 'Rim_Hoist_Low', 'Rim_Hoist_West',
                            'Haze_Hoist_*'), ('Here_rim_3', 'Here_rim_4'))
look.only_from(p, 'Old', ('Rim_Old_Below', 'Rim_Old_Room', 'Rim_Old_3', 'Haze_Rim_Old'), ('Here_rim_3',))
RESULT = p.finish()
RESULT['look'] = look.dress(p, look.RIM, water=WATER_ONCE)
