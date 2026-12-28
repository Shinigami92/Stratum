"""`chain`, place 19 of L_Strata, the end of stratum 5: a cable car over the mist. See docs/spoilers/WORLD_PLAN.md. Needs build_kit_chain.py, build_kit_stacks.py, build_kit_dawn.py (and the shared kits).

Two cables side by side, a car on each. While one goes there the other one comes back, so nobody ever waits longer than one ride. The cars are carriers of a
StratumCarrierLine: that can follow the curve of the cable, a mover can only go straight. Body and floor of a car are two lines with the same timetable.

The way (own coordinates, x to the east):
  Station   gangway, the house with the wheel (Sphere_Chain), platform. Crank_Car winds the bar away that holds the cars. Six lamps, then they go
  Ride      144 m, the cable hangs 6 m through. In the middle the other car comes by, to the right hangs an old one that never arrived
  Tower     hollow, 24 sides, 70 m wide, open above and below. In its middle two weights on one rope keep the cable tight and move as long as the cars do.
            Down along the shell to -500, with a gap and a balcony outside, Sphere_Hollow. Across, between the weights. Up on the other side: gap, ladder, then two sides of the
            ledge are gone. Chain_Pull brings down the bridge, see 'The weight and the bridge'. To 1300
  Ride      Lever_Car, another 144 m
  Arrival   a wall without an end. From its platform one sees all of the way back: tower, mountain, shaft. Ending_5. In the hall behind it is the luggage of those who
            went on to the town, then comes the door to `blinds`

The light comes from below, dirty yellow: something burns in the mouth under the second ride (Mouth_Fire). All moods point to it, the first ride goes towards it, and black in front of
it stands what is in the way. Behind the player it stays cold. See 'Spheres, zones, mist, sound'.

What the cars go towards is in 4b: a layer overhead with a hole where light falls in, towers that carry it, and two places where machines still build. Needs build_kit_deep.py, and the hall build_kit_mist.py for a suitcase.

Nothing of the planet can be seen from here: it stays folded away until Lever_Blinds, and the wall of the arrival stands in front of it.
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
import build_kit_chain as kit
importlib.reload(country)
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
from place_lib import ACT, COLD, L, WARM

p = place_lib.Place('chain')
r = p.rng

# --- To tune -----------------------------------------------------------------------------------------------------------

SPEED = 300.0                           # of the cars. The most that is allowed sideways
RAMP = 4.0                              # s to get to that speed and to stop again: 75 cm/s2
WAIT = 9.0                              # s at every stop
LEAVES = 8.5                            # s from the crank or the lever until the cars go, so there is time to step in

CAR_1 = 4300.0                          # x of the car at the first station
CX = 21500.0                            # axis of the tower
D1, D2 = kit.RISE, 1300.0               # height of its two docks
ACROSS = -500.0                         # and of the bridge
CAR_2, CAR_3 = CX - kit.DOCK_CAR, CX + kit.DOCK_CAR
CAR_4 = CAR_3 + kit.RIDE
EXIT_X, EXIT_Z = 43000.0, 2000.0
SIDE = kit.SIDE

BRIDGE = 37.5                           # direction in which it arrives at the ledge on the way down
WEIGHT_LOW, WEIGHT_WAY = -1700.0, 800.0
HOUSE_Z = 3000.0                        # underside of what the weights hang from

assert abs(CAR_1 + kit.RIDE - CAR_2) < 1 and abs(D2 + kit.RISE - EXIT_Z) < 1


def at(angle, far, z=None):
    """Point seen from the axis of the tower."""
    a = math.radians(angle)
    q = (CX + far * math.cos(a), far * math.sin(a))
    return q if z is None else (*q, z)


def straight(group, a, b, wide, high=None, longest=1400, collide=False):
    """A bar from a to b in pieces, because the mist is worked out per vertex."""
    far = math.dist(a, b)
    n = max(1, math.ceil(far / longest))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        m = [a[k] + (b[k] - a[k]) * (q + 0.5) / n for k in range(3)]
        p.add(group, 'SM_Block', *m, yaw=yaw, pitch=pitch, scale=(far / n / 100, wide / 100, (high or wide) / 100), collide=collide)


def rope(group, a, b, thick=1.0):
    far = math.dist(a, b)
    n = max(1, math.ceil(far / 1500))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        p.add(group, 'SM_Cable', *(a[k] + (b[k] - a[k]) * q / n for k in range(3)), yaw=yaw, pitch=pitch, scale=(far / n / 1000, thick, thick))


def legs(group, x0, x1, y0, y1, top, wide=80):
    """Four legs out of the mist, thin and tall."""
    z = top
    n = 0
    while z > -19900:
        low = max(z - (1100 if z > -9000 else 2200), -20000)
        for x in (x0, x1):
            for y in (y0, y1):
                p.block(group, x - wide / 2, x + wide / 2, y - wide / 2, y + wide / 2, low, z, False)
        for y in (y0, y1):
            p.block(group, x0, x1, y - 21, y + 21, low - 25, low + 25, False)
            straight(group, (x0, y, low if n % 2 else z), (x1, y, z if n % 2 else low), 24 - 3 * (n % 2))
        for x in (x0, x1):
            p.block(group, x - 19, x + 19, y0, y1, low - 23, low + 23, False)
            straight(group, (x, y0, z if n % 2 else low), (x, y1, low if n % 2 else z), 22 - 3 * (n % 2))
        z, n = low, n + 1


# --- First station ----------------------------------------------------------------------------------------------------------

EDGE = CAR_1 - kit.CAR[0] / 2 - 8       # of the platform
OLD_END = 972                           # there the landing of an older line begins beside the gangway, see below
HX0, HX1, HY0, HY1, HTOP = 1280, 2860, -920, -340, 440          # inside of the house

p.block('Station', -2, 1560, -130, 130, -34, 0)
for x in range(120, 1500, 340):
    p.block('Station', x - 14, x + 14, -138, 138, -70, -33, False)
straight('Station', (4, -96, -90), (1540, -96, -90), 36, 60)
straight('Station', (4, 96, -90), (1540, 96, -90), 36, 60)
p.block('Station', 1300, 1560, -302, -130, -34, 0)
p.rail('Station/Rail', 10, -122, 1290, -122, 0)
p.rail('Station/Rail', 10, 122, 540, 122, 0)
p.rail('Station/Rail', OLD_END, 122, 1552, 122, 0)
p.rail('Station/Rail', 1552, 122, 1552, -296, 0)
p.room('House', HX0, HX1, HY0, HY1, 0, HTOP, doors=[('+y', 1310, 1550, 262), ('+x', -760, -520, 262)], wall=40)
p.cut_block('House', (2250, HY1 + 20, 170), 760, 40, 118, 196)
p.cut_block('House', (2250, HY0 - 20, 170), 620, 40, 96, 268)
for x in range(HX0 + 330, HX1 - 100, 316):                      # ribs and beams
    for y, s in ((HY0, 1), (HY1, -1)):
        if not (y == HY1 and 1880 < x < 2620):
            p.block('House', x - 16, x + 16, *sorted((y, y + s * 22)), 0, HTOP - 40, False)
    p.block('House', x - 20, x + 20, HY0, HY1, HTOP - 46, HTOP + 1, False)
p.block('House', HX0 - 60, HX1 + 60, HY0 - 60, HY1 + 60, HTOP + 98, HTOP + 124, False)
# The wheel the rope runs around, standing in its frame. It ends in a slot of the wall, on the other side it goes on up to the lintel
WX, WY = 2330.0, -640.0
for y in (-150, 150):
    p.block('House/Wheel', WX - 210, WX + 210, WY + y - 22, WY + y + 22, 0, 46)
    p.block('House/Wheel', WX - 34, WX + 34, WY + y - 18, WY + y + 18, 44, 250)
p.add('House/Wheel', 'SM_Works_Sheave', WX, WY, 372, collide=False)
p.block('House/Wheel', WX - 40, WX + 40, WY - 172, WY + 172, 364, HTOP + 2, False)
p.block('House/Wheel', WX - 250, WX + 250, WY - 172, WY + 172, 0, 8)
p.block('House/Motor', WX + 262, WX + 372, WY - 172, WY - 20, 0, 88)                  # beside it, so that one sees the wheel first
p.block('House/Motor', WX + 276, WX + 358, WY - 160, WY - 40, 87, 142, False)
straight('House/Motor', (WX + 317, WY - 100, 104), (WX + 317, WY + 2, 104), 16)
p.add('House/Motor', 'SM_Pipe', WX + 340, WY - 176, 60, scale=(0.18, 0.18, 0.38))
for y in (-26, 26):
    rope('House/Wheel', (WX, WY + y, 366), (HX1 + 20, WY + y, 398), 0.8)

# The platform, and the lintel that holds the ends of the cables
p.block('Platform', HX1 + 41, EDGE, -760, 760, -46, 0)
for x in (3060, 3420, 3780, 4040):
    p.block('Platform', x - 26, x + 26, -748, 748, -112, -45, False)
for y in (-640, 0, 640):
    p.block('Platform', HX1 + 60, EDGE - 14, y - 30, y + 30, -170, -108, False)
LINTEL = (HX1 - 190, HX1 + 40, 490, 760)
p.block('Lintel', LINTEL[0], LINTEL[1], HY0 - 40, 760, LINTEL[2] + 74, LINTEL[3])
p.block('Lintel', LINTEL[0] + 30, LINTEL[1] - 30, HY1 + 40, 740, LINTEL[2] + 20, LINTEL[2] + 75, False)
p.block('Lintel', LINTEL[0] + 20, LINTEL[1] - 20, 600, 740, -60, LINTEL[2] + 21)
p.block('Lintel', LINTEL[0], LINTEL[1] + 20, 580, 760, -260, -45)
legs('Legs', 1420, 1900, -860, -420, -34)
legs('Legs', 3140, 3800, -560, 560, -168, 96)
p.block('Legs', 1340, 2980, -880, -800, -110, -40, False)
p.block('Legs', 1340, 2980, -460, -380, -110, -40, False)
for y in (-1, 1):
    p.rail('Platform/Rail', HX1 + 60, y * 750, EDGE - 10, y * 750, 0)
p.rail('Platform/Rail', HX1 + 50, HY1 + 50, HX1 + 50, 590, 0)
for a, b in ((-750, -488), (-172, -46), (46, 172), (488, 750)):
    p.rail('Platform/Rail', EDGE - 9, a, EDGE - 9, b, 0, 130)
p.add('Portals', 'SM_Chain_Portal', CAR_1 - kit.REST, 0, 0, collide=True)


def ends(x, z, to, thick=0.7):
    """The three ropes behind a portal: from its shoes to where they are held. `to`: y, relative to the middle of the car, -> point."""
    for side in (-SIDE, SIDE):
        for y, h in ((-22, 0), (22, 0), (0, -30)):
            rope('Cables', (x, side + y, z + kit.HANG + h), to(side + y, h), thick)


ends(CAR_1 - kit.REST, kit.cable(-kit.REST), lambda y, h: (LINTEL[1] - 20, y, 640 + h))

# --- Cables and cars -----------------------------------------------------------------------------------------------------------

STEPS = 24


def line(number, x0, z0):
    """Both cars of a ride, and their cables. A begins here, B on the other side."""
    way = [(x0 + kit.RIDE * i / STEPS, z0 + kit.cable(kit.RIDE * i / STEPS)) for i in range(STEPS + 1)]
    far = sum(math.dist(a, b) for a, b in zip(way, way[1:]))
    names = []
    for letter, side, there in (('A', SIDE, way), ('B', -SIDE, way[::-1])):
        path = [(x, side, z) for x, z in there + there[-2:0:-1]]
        for part, mesh, more in (('Car', 'SM_Chain_Car', dict(lamp_mesh=p.mesh('SM_Chain_Car_Lamp'), loop_sound='Cable_Car_Loop', start_sound='Lift_Start', stop_sound='Lift_Stop')),
                                 ('Floor', 'SM_Chain_Car_Floor', dict(loop_sound='None', start_sound='None', stop_sound='None'))):
            label = f'Chain_{part}_{number}{letter}'
            p.carriers(label, mesh, path, 1, SPEED, corner_radius=60000.0, pause_at=[0.0, far], pause_time=WAIT, pause_ramp=RAMP, start_time=RAMP + 1.0, powered=False,
                       sound_radius=2500.0, loop_volume=0.9, **more)
            names.append(label)
        p.add('Cables', 'SM_Chain_Cable', x0, side, z0)
    return names, far


CARS_1, WAY = line(1, CAR_1, 0.0)
CARS_2, _ = line(2, CAR_3, D2)
RIDE_TIME = 2 * RAMP + (WAY - SPEED * RAMP) / SPEED

# --- The tower ---------------------------------------------------------------------------------------------------------------------

SHELLS = {22.5: 'B', 37.5: 'A', 52.5: 'B', 67.5: 'C', 82.5: 'A', 97.5: 'C', 112.5: 'B', 127.5: 'A', 142.5: 'C', 157.5: 'B',
          202.5: 'A', 217.5: 'B', 232.5: 'C', 247.5: 'A', 262.5: 'B', 277.5: 'A', 292.5: 'C', 307.5: 'A', 322.5: 'B', 337.5: 'A'}
for angle, letter in SHELLS.items():
    p.add('Shell', f'SM_Chain_Shell_{letter}', CX, 0, 0, yaw=angle)
for angle in (0, 180):
    p.add('Shell', 'SM_Chain_Gate', CX, 0, 0, yaw=angle)
for i in range(kit.SIDES):                              # it stands on another one of its kind, and that on a third one
    for n in (1, 2):
        p.add(f'Shell/Below_{n}', f'SM_Chain_Shell_{"AABACABB"[(3 * i + n) % 8]}', CX, 0, -15450 * n, yaw=7.5 + kit.STEP * i)

# Pipes climb up outside of it, out of the light below, and end in it. From inside, the holes further down are never empty: these stand right behind them, others far away (Ahead, SHADOWS)
pipes = random.Random('pipes')


def pipe(group, a, b, wide):
    n = max(1, math.ceil(math.dist(a, b) / 1500))
    yaw, pitch = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        p.add(group, 'SM_Pipe', *(a[k] + (b[k] - a[k]) * q / n for k in range(3)), yaw=yaw, pitch=pitch - 90, scale=(wide / 120, wide / 120, math.dist(a, b) / n / 1000), collide=False)


for angle, number, top in ((8, 2, -1500), (33, 3, -2700), (58, 1, -900), (83, 3, -2300), (104, 2, -2500), (118, 3, -1300), (133, 1, -2900), (149, 3, -2100), (171, 1, -700),
                           (203, 2, -2600), (221, 3, -1200), (246, 1, -2900), (268, 3, -2000), (291, 2, -2700), (316, 3, -1700), (341, 1, -2400)):
    for i in range(number):
        turned, high, wide = angle + 3.6 * i, top - 420 * i + pipes.uniform(-120, 120), pipes.choice((58, 74, 96))
        points = [(*at(turned, kit.shell(z) + 300), z) for z in (-15300, -12400, -8000, -5600, -3700, -2000, -500) if z < high - 300] + [(*at(turned, kit.shell(high) + 300), high)]
        for a, b in zip(points, points[1:]):
            rope('Shell/Pipes', a, b, wide / 12)              # nobody comes closer than 40 m
        rope('Shell/Pipes', points[-1], (*at(turned, kit.shell(high) + 34), high + 40), wide / 12)
        for z in range(-7300, round(high) - 200, 1550):
            p.turned('Shell/Pipes', *at(turned, kit.shell(z) + 190), z, 300, wide + 34, 34, turned, collide=False)
for angle, z, long in ((97, -3380, 34), (126, -2960, 26), (112, -5150, 40), (146, -4500, 30), (28, -3300, 30), (222, -3420, 34), (270, -3050, 30), (318, -5000, 38)):          # walks for whoever looked after them
    steps = round(long / 7.5)
    for k in range(steps):
        a, b = angle + long * k / steps, angle + long * (k + 1) / steps
        far = kit.shell(z) + 470
        straight('Shell/Pipes', (*at(a, far), z), (*at(b, far), z), 120, 22)
        for h in (55, 110):
            straight('Shell/Pipes', (*at(a, far + 56), z + h), (*at(b, far + 56), z + h), 6)
        straight('Shell/Pipes', (*at(a, far + 56), z), (*at(a, far + 56), z + 112), 7)
        straight('Shell/Pipes', (*at(a, kit.shell(z - 160)), z - 200), (*at(a, far + 30), z - 14), 16)

RUN = (kit.LEDGE_IN + kit.LEDGE_OUT) / 2 + 2
# (direction, what, height at the first edge as seen on the way), down with the angle getting smaller, up with it getting larger
DOWN = ((157.5, 'Ledge', D1), (142.5, 'Steps', D1), (127.5, 'Ledge', D1 - 300), (112.5, 'Steps', D1 - 300), (97.5, 'Broken', D1 - 600), (82.5, 'Steps', D1 - 600),
        (67.5, 'Ledge', D1 - 900), (52.5, 'Steps', D1 - 900), (37.5, 'Ledge', D1 - 1200))
UP = ((217.5, 'Ledge', ACROSS), (232.5, 'Steps', ACROSS), (247.5, 'Broken', ACROSS + 300), (262.5, 'Steps', ACROSS + 300), (277.5, 'Ledge', ACROSS + 600),
      (292.5, 'Ledge', ACROSS + 1200), (337.5, 'Steps', ACROSS + 1500))             # between these two: 'The weight and the bridge'
assert D1 - 1200 == ACROSS and ACROSS + 1800 == D2
BALCONY = 67.5


def edge(angle, z, far=kit.LEDGE_IN + 9, turn=0.0):
    """Point beside the edge of the ledge at a corner between two sides."""
    return at(angle, far / math.cos(kit.HALF), z)


for going, sides in ((-1, DOWN), (1, UP)):
    for angle, what, z in sides:
        p.add('Ring', f'SM_Chain_{what}', CX, 0, z - (300 if what == 'Steps' and going < 0 else 0), yaw=angle, collide=True)
        if what != 'Steps' and angle != BALCONY:                            # parapet at the shell
            gone = [(-1, kit.GAP[0] - 0.02), (kit.GAP[1] + 0.02, 1)] if what == 'Broken' else [(-1, 1)]
            for a, b in gone:
                m, long = (a + b) / 2, (b - a) / 2 * kit.LONG - 3
                x, y = at(angle, kit.LEDGE_OUT - 9)
                u = m * kit.LONG / 2
                t = math.radians(angle)
                p.turned('Ring/Parapet', x - u * math.sin(t), y + u * math.cos(t), z + 106, 18, long, 107, angle)
        if what == 'Ledge' and angle != BRIDGE and angle != BRIDGE + 180:
            p.rail('Ring/Rail', *edge(angle - 7.4, 0)[:2], *edge(angle + 7.4, 0)[:2], z, 220)
        elif what == 'Ledge':                                               # open in the middle, where the bridge arrives
            t = math.radians(angle)
            x, y = at(angle, kit.LEDGE_IN + 9)
            for s in (-1, 1):
                p.rail('Ring/Rail', x - s * 96 * math.sin(t), y + s * 96 * math.cos(t), *edge(angle + s * 7.4, 0)[:2], z, 160)

# Docks
for yaw, z in ((180, D1), (0, D2)):
    p.add('Docks', 'SM_Chain_Dock', CX, 0, z, yaw=yaw, collide=True)
    s = -1 if yaw else 1
    q = lambda x, y: (CX + s * x, s * y)
    p.add('Portals', 'SM_Chain_Portal', *q(kit.DOCK_CAR - kit.REST, 0), z, yaw=yaw, collide=True)
    for a, b in (((2009, -730), (2009, 730)), ((2020, 731), (2580, 731)), ((2020, -731), (2592, -731)), ((2600, -733), (3050, -824)), ((2604, -549), (3252, -549)), ((3252, -556), (3258, -862))):
        p.rail('Docks/Rail', *q(*a), *q(*b), z)
    for a, b in ((488, 730), (-172, -46), (46, 172)) if s > 0 else ((488, 730), (-172, 172)):
        p.rail('Docks/Rail', *q(2584, a), *q(2584, b), z, 130)
    height = z + kit.cable(kit.RIDE + kit.REST) - kit.RISE if yaw else z + kit.cable(-kit.REST)
    ends(q(kit.DOCK_CAR - kit.REST, 0)[0], height, lambda y, h, s=s: (CX + s * 330, y * 0.3, HOUSE_Z + 90 + h), 0.8)

# What the weights hang from: a house on a cross of four beams
t = math.radians(BRIDGE + 90)
along, beside = (math.cos(math.radians(BRIDGE)), math.sin(math.radians(BRIDGE))), (math.cos(t), math.sin(t))
p.turned('Heart', CX, 0, HOUSE_Z + 950, 620, 2300, 700, BRIDGE, collide=False)
p.turned('Heart', CX, 0, HOUSE_Z + 252, 540, 2220, 252, BRIDGE, collide=False)
p.turned('Heart', CX, 0, HOUSE_Z + 1100, 300, 1500, 152, BRIDGE, collide=False)
for i in range(5):
    x, y = CX + beside[0] * (i - 2) * 520, beside[1] * (i - 2) * 520
    p.turned('Heart', x, y, HOUSE_Z + 930, 690, 60, 640, BRIDGE, collide=False)
for angle, start in ((BRIDGE, 300), (BRIDGE + 180, 300), (BRIDGE + 90, 1140), (BRIDGE + 270, 1140)):
    z = HOUSE_Z + 640
    end = kit.shell(z) + 40
    a, b = at(angle, start), at(angle, end)
    straight('Heart', (*a, z), (*b, z), 130, 250)
    straight('Heart', (*at(angle, start), z + 420), (*at(angle, end - 700), z + 120), 60, 80)
    straight('Heart', (*at(angle, end), z - 900), (*at(angle, end - 900), z - 110), 70, 90)

weights = []
for n, s, shift in ((1, 1, 0.0), (2, -1, 0.5)):
    x, y = CX + beside[0] * s * (265 + kit.WEIGHT_R), beside[1] * s * (265 + kit.WEIGHT_R)
    way = (WAIT, RAMP, WEIGHT_WAY / (RIDE_TIME - RAMP))
    w = p.mover(f'Chain_Weight_{n}', 'SM_Chain_Weight', x, y, WEIGHT_LOW, (0, 0, WEIGHT_WAY), way[2], yaw=BRIDGE + 90 - 22.5, sounds='weight', powered=False,
                cycle_pause=way[0], cycle_ramp=way[1], cycle_shift=shift, loop_volume=0.5, sound_radius=3500.0)
    a = p.single(f'Chain_Weight_Ropes_{n}', 'SM_Chain_Weight_Ropes', x, y, WEIGHT_LOW + kit.WEIGHT_H, yaw=BRIDGE, folder='Mechanisms')
    p.attach(a, w)
    p.turned('Heart', x, y, HOUSE_Z + 2, 330, 330, 70, BRIDGE, collide=False)
    # A work lamp on an arm at one strap rides with it and grazes two of its sides: without it the plates, gaps and straps are black in front of black
    out = BRIDGE + 90 - 22.5 + 45 + (90 if n == 1 else 270)
    c, q, z = math.cos(math.radians(out)), math.sin(math.radians(out)), WEIGHT_LOW + 1900
    for mesh, reach, up, scale in (('SM_Block', kit.WEIGHT_R + 88, 0, (1.7, 0.07, 0.07)), ('SM_Block', kit.WEIGHT_R + 164, -8, (0.2, 0.9, 0.1)), ('SM_LightStrip_Warm', kit.WEIGHT_R + 164, -18, (1, 0.2, 0.42))):
        p.attach(p.single(f'Chain_Weight_Arm_{n}_{-up}', mesh, x + c * reach, y + q * reach, z + up, yaw=out, scale=scale, folder='Mechanisms'), w)
    p.attach(p.lamp(f'Chain_Weight_Lamp_{n}', x + c * (kit.WEIGHT_R + 164), y + q * (kit.WEIGHT_R + 164), z - 50, 15, 1500, strip=0), w)

# The bridge: slender beams on ropes, a place to stand between the weights
HUB = (270, 208)                        # half its length and width
Z = ACROSS
p.turned('Bridge', CX, 0, Z + 0.4, 2 * HUB[0], 2 * HUB[1], 30, BRIDGE)
p.turned('Bridge', CX, 0, Z - 29, 2 * HUB[0] - 60, 90, 96, BRIDGE, collide=False)
for s in (-1, 1):
    for e in (-1, 1):
        p.turned('Bridge', CX + along[0] * s * 170 + beside[0] * e * 100, along[1] * s * 170 + beside[1] * e * 100, Z - 29, 60, 200, 60, BRIDGE, collide=False)
    a = [CX + beside[0] * s * (HUB[1] - 8) - along[0] * 262, beside[1] * s * (HUB[1] - 8) - along[1] * 262]
    b = [CX + beside[0] * s * (HUB[1] - 8) + along[0] * 262, beside[1] * s * (HUB[1] - 8) + along[1] * 262]
    p.rail('Bridge/Rail', *a, *b, Z, 175)
    n = 3
    long = (kit.LEDGE_IN + 4 - HUB[0]) / n
    for i in range(n):
        m = s * (HUB[0] + long * (i + 0.5))
        x, y = CX + along[0] * m, along[1] * m
        p.turned('Bridge', x, y, Z - 0.3, long - 5, 176, 22, BRIDGE)
        p.turned('Bridge', x, y, Z - 22, long + 6, 74, 74, BRIDGE, collide=False)
        for e in (-1, 1):
            p.turned('Bridge', x + along[0] * e * long * 0.3, y + along[1] * e * long * 0.3, Z - 21, 34, 214, 34, BRIDGE, collide=False)
            for side in (-1, 1):                        # ropes to the house above, two at every joint
                q = m + e * long * 0.3
                foot = (CX + along[0] * q + beside[0] * side * 99, along[1] * q + beside[1] * side * 99)
                head = (CX + along[0] * s * (120 + 36 * i) + beside[0] * side * 99, along[1] * s * (120 + 36 * i) + beside[1] * side * 99)
                rope('Bridge/Ropes', (*foot, Z - 46), (*head, HOUSE_Z + 30), 0.55)
    x0, x1 = s * (HUB[0] + 14), s * (kit.LEDGE_IN - 20)
    side = -80                                          # one railing, always on the same side of the tower
    p.rail('Bridge/Rail', CX + along[0] * x0 + beside[0] * side, along[1] * x0 + beside[1] * side, CX + along[0] * x1 + beside[0] * side, along[1] * x1 + beside[1] * side, Z)

# A pier in front of which the ladder stands
x, y = at(285, RUN)
t = math.radians(285)
foot, head = UP[4][2], UP[5][2]
p.turned('Ring/Pier', x - 66 * math.sin(t), y + 66 * math.cos(t), head - 36, kit.LEDGE_OUT - kit.LEDGE_IN - 12, 130, head - foot + 190, 285)
for k in range(3):
    p.turned('Ring/Pier', x - 66 * math.sin(t), y + 66 * math.cos(t), foot + 130 + 190 * k, kit.LEDGE_OUT - kit.LEDGE_IN + 4, 138, 26, 285, collide=False)
LADDER = (x + 23 * math.sin(t), y - 23 * math.cos(t))
p.ladder('Chain_Ladder', *LADDER, foot, 285 - 90, head - foot)

# The weight and the bridge. Two sides of the ledge are gone. The bridge that belongs there stands upright on the other side, held by a rope that is tied to a beam, and the beam is right in the
# way of a weight that hangs in the tower. The chain on this side pulls at the weight: like on a swing, once in every round, and after about five times it is far enough and takes the beam with it.
# Whoever pulls at random gets there as well. Everything else follows from here: turn of the tower, height, and how long the rope is (it decides how long a swing takes)
SWING, SWING_R, HELD = BRIDGE + 270, 2300.0, HOUSE_Z + 640 - 125        # below one of the beams that carry the house
ROPE, STRIKE, BOB = 2900.0, 24.0, (230.0, 576.0)            # to the middle of the weight, the angle at which it gets to the beam, the weight itself: radius and height
t = math.radians(SWING)
swing_x, swing_y, swing_z = *at(SWING, SWING_R), HELD


def swung(s, d, z):
    """Point seen from where the weight hangs: s along its way (towards the other side), d away from the axis, z in the place."""
    return swing_x - s * math.sin(t) + d * math.cos(t), swing_y + s * math.cos(t) + d * math.sin(t), z


LOW, HIGH = ACROSS + 1200, ACROSS + 1500                    # both sides of the gap
near, far = at(300, RUN / math.cos(kit.HALF)), at(330, RUN / math.cos(kit.HALF))
way = math.dist(near, far)
ux, uy = (near[0] - far[0]) / way, (near[1] - far[1]) / way                 # from the other side to this one
SILL, WIDE, LEANS = 46.0, 190.0, 73.0                       # what sticks out on both sides, so that the bridge ends straight. Its width, and how steep it stands
yaw = math.degrees(math.atan2(uy, ux))
for (x, y), s, z in ((near, -1, LOW), (far, 1, HIGH)):
    p.turned('Ring/Sills', x + s * ux * (SILL - 62), y + s * uy * (SILL - 62), z - 0.4, 124, WIDE + 14, 34, yaw)
    p.turned('Ring/Sills', x + s * ux * (SILL - 100), y + s * uy * (SILL - 100), z - 33, 150, WIDE - 40, 60, yaw, collide=False)
    for q in (-1, 1):                                       # torn off
        p.turned('Ring/Sills', x + s * ux * (SILL + 14) - q * uy * 70, y + s * uy * (SILL + 14) + q * ux * 70, z - 16, 60 + 18 * q, 9, 9, yaw + 9 * q, pitch=-14 * s, collide=False)
span = way - 2 * SILL
LONG = math.hypot(span, HIGH - LOW) - 3
falls = math.degrees(math.atan2(HIGH - LOW, span)) + LEANS  # how far it turns
hinge = (far[0] + ux * SILL, far[1] + uy * SILL, HIGH)
c, s = math.cos(math.radians(LEANS)), math.sin(math.radians(LEANS))
along_it, off_it = unreal.Vector(ux * c, uy * c, s), unreal.Vector(-ux * s, -uy * s, c)         # along the bridge as it stands, and out of its upper side
bridge = p.spawn(unreal.StratumTurntable, 'Chain_Bridge', f'{p.tag}/Mechanisms', *hinge, rotation=unreal.MathLibrary.make_rot_from_xz(along_it, along_it.cross(off_it * -1.0)))
p.put(bridge, stops=[0.0, falls], speed=78.0, ramp_time=2.6, stop_time=0.05, loop_sound='None', start_sound='Structure_Groan_2', stop_sound='Mass_Set', sound_radius=16000.0)


# From the chain one sees its lower side: red beams on dark plates, and railings that stick out to both sides. It has to look like nothing else in this tower
PRIMER, IRON = 'M_Builders_Primer_Box', 'M_Builders_Iron_Box'
OUT = WIDE / 2 + 13                                         # where its railings are


def upright(v, side, up):
    return tuple(hinge[k] + (along_it.x, along_it.y, along_it.z)[k] * v + (off_it.x, off_it.y, off_it.z)[k] * up + (-uy, ux, 0)[k] * side for k in range(3))


def plank(name, v0, v1, side, wide, up, high, mesh='SM_Block', solid=False, paint=PRIMER):
    size = {'SM_Block': (100, 100, 100), 'SM_LightStrip_Warm': (12, 400, 24)}[mesh]
    p.attach(p.single(f'Chain_Bridge_{name}', mesh, *upright((v0 + v1) / 2, side, up - high / 2), yaw, LEANS, scale=((v1 - v0) / size[0], wide / size[1], high / size[2]), folder='Mechanisms',
                      material=paint if mesh == 'SM_Block' else None, only_seen=not solid), bridge)


plank('Deck', 0, LONG, 0, WIDE, 0, 16, solid=True, paint=None)
for q in (-1, 1):
    plank(f'Beam_{q > 0}', 6, LONG - 6, q * 78, 22, -15, 46)
    plank(f'Rail_{q > 0}', 0, LONG, q * OUT, 8, 107, 8, solid=True)
    plank(f'Rail_Low_{q > 0}', 0, LONG, q * OUT, 6, 60, 6, solid=True)
    for i in range(9):
        plank(f'Post_{q > 0}_{i}', 4 + (LONG - 14) / 8 * i, 12 + (LONG - 14) / 8 * i, q * OUT, 8, 104, 122)
        plank(f'Foot_{q > 0}_{i}', 4 + (LONG - 14) / 8 * i, 12 + (LONG - 14) / 8 * i, q * (WIDE / 2 + 6), 22, -8, 10)
for i in range(6):
    plank(f'Rib_{i}', 120 + (LONG - 260) / 5 * i, 146 + (LONG - 260) / 5 * i, 0, WIDE - 30, -15, 34)
plank('Lamp', LONG - 34, LONG - 22, 0, 150, 3, 12, mesh='SM_LightStrip_Warm')
plank('Lamp_Below', LONG - 40, LONG - 28, 0, 130, -62, 12, mesh='SM_LightStrip_Warm')
plank('Lamp_Foot', 330, 342, 0, 130, -50, 12, mesh='SM_LightStrip_Warm')
plank('Eye', LONG * 0.8 - 20, LONG * 0.8 + 20, 40, 34, -58, 34)               # the rope is tied to this
p.add('Ring/Sills', 'SM_Pipe', hinge[0] + uy * (WIDE / 2 + 44), hinge[1] - ux * (WIDE / 2 + 44), HIGH - 22, yaw=yaw + 90, pitch=-90, scale=(0.17, 0.17, (WIDE + 88) / 1000))         # it turns on this
for q in (-1, 1):
    p.turned('Ring/Sills', hinge[0] - q * uy * (WIDE / 2 + 36), hinge[1] + q * ux * (WIDE / 2 + 36), HIGH + 16, 96, 24, 74, yaw, collide=False)

# The beam, the rope tied to it, and what is left when both are gone
REACH = ROPE * math.sin(math.radians(STRIKE)) + BOB[0]      # its front gets this far
z = HELD - ROPE * math.cos(math.radians(STRIKE)) + 60       # and here it hits
inside, outside = -110.0, math.sqrt((kit.LEDGE_IN + 20) ** 2 - (REACH + 22) ** 2) - SWING_R
arm = p.spawn(unreal.StratumTurntable, 'Chain_Arm', f'{p.tag}/Mechanisms', *swung(REACH + 24, outside + 10, z))         # the weight pushes it aside, and it stays there
p.put(arm, stops=[0.0, -46.0], speed=95.0, ramp_time=0.12, stop_time=0.9, loop_sound='None', start_sound='None', stop_sound='Structure_Groan_3', sound_radius=6000.0)
p.attach(p.single('Chain_Arm_Beam', 'SM_Block', *swung(REACH + 24, (inside + outside + 10) / 2, z), SWING, scale=((outside + 10 - inside) / 100, 0.4, 0.46), material=PRIMER, folder='Mechanisms'), arm)
p.attach(p.single('Chain_Arm_Shoe', 'SM_Block', *swung(REACH + 2, inside + 60, z + 4), SWING, scale=(1.1, 0.12, 0.8), material=IRON, folder='Mechanisms'), arm)             # what the weight hits
# The rope over its end. It has nothing to hold on to any more, and falls
latch = p.mover('Chain_Latch', 'SM_Block', *swung(REACH + 24, inside + 40, z), (0, 0, -9000), 2600, SWING, sounds=None, scale=(0.34, 0.5, 0.58), acceleration=900.0, hide_at_end=True,
                loop_sound='None', start_sound='Bolt_Stop', stop_sound='None', sound_radius=9000.0)
a, b = swung(REACH + 24, inside + 40, z + 20), upright(LONG * 0.8, 40, -76)
long = math.dist(a, b)
p.attach(p.single('Chain_Latch_Rope', 'SM_Cable', *a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.asin((b[2] - a[2]) / long)), scale=(long / 1000, 2.2, 2.2), folder='Mechanisms'), latch)
p.turned('Ring/Latch', *swung(REACH + 24, outside + 34, 0)[:2], z + 60, 100, 90, 120, SWING, collide=False)              # it sticks in this, and this hangs from the steps
for q in (-1, 1):
    p.turned('Ring/Latch', *swung(REACH + 24 + q * 34, outside + 60, 0)[:2], HIGH + 90, 60, 16, HIGH + 90 - z + 20, SWING, collide=False)
# A lamp on it, so that one sees what is in the way of the weight. It goes with it
p.attach(p.single('Chain_Latch_Strip', 'SM_LightStrip_Warm', *swung(REACH - 2, inside + 230, z + 4), SWING + 90, scale=(1, 0.42, 0.8), folder='Mechanisms'), arm)
p.attach(p.lamp('Chain_Latch_Lamp', *swung(REACH - 75, inside + 230, z + 10), 13, 1100, strip=0), arm)

swing = p.spawn(unreal.StratumPendulum, 'Chain_Swing', f'{p.tag}/Mechanisms', swing_x, swing_y, swing_z, SWING + 90)
pull, LOOK, TIP = (298.3, 3225.0), 70.0, 2870.0              # the chain: direction and distance from the axis. Who pulls at it looks in this direction: at the beam, with the bridge on the left and
px, py = at(pull[0], TIP)                                   # the weight on the right. The arm above it reaches out so far that one sees the rope go to the weight
stands = (at(*pull)[0] - 100 * math.cos(math.radians(LOOK)), at(*pull)[1] - 100 * math.sin(math.radians(LOOK)))
dx, dy = px - swing_x, py - swing_y                         # the end of the arm above it, seen from the weight in its own directions
p.put(swing, length=ROPE, strike_angle=STRIKE, pull_from=unreal.Vector(-dx * math.sin(t) + dy * math.cos(t), -dx * math.cos(t) - dy * math.sin(t), LOW + 322 - swing_z),
      pull_at=unreal.Vector(0, BOB[0] * 0.55, BOB[1] / 2 - 40), pull_thickness=0.9, pull_sound='Chain_Tighten', turn_sound='Town_Creak', strike_sound='Weight_Strike', sound_radius=9000.0)
bob = swing.get_editor_property('weight')
bob.set_static_mesh(p.mesh('SM_Chain_Weight'))
bob.set_relative_location(unreal.Vector(0, 0, -ROPE - BOB[1] / 2), False, False)
bob.set_relative_scale3d(unreal.Vector(BOB[0] / kit.WEIGHT_R, BOB[0] / kit.WEIGHT_R, BOB[1] / kit.WEIGHT_H))
swing.get_editor_property('pull_rope').set_static_mesh(p.mesh('SM_Cable'))
for i, (qx, qy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
    e = p.single(f'Chain_Swing_Rope_{i}', 'SM_Cable', *swung(qx * 60, qy * 60, HELD - ROPE + BOB[1] / 2 - 4), pitch=90, scale=((ROPE - BOB[1] / 2 + 4) / 1000, 1.7, 1.7), folder='Mechanisms')
    p.attach(e, swing, 'arm')
    p.attach(p.single(f'Chain_Swing_Clamp_{i}', 'SM_Block', *swung(qx * 60, qy * 60, HELD - ROPE + BOB[1] / 2 + 8), SWING, scale=(0.3, 0.3, 0.34), material=IRON, folder='Mechanisms'), swing, 'arm')
p.attach(p.single('Chain_Swing_Eye', 'SM_Block', *swung(0, BOB[0] * 0.55 + 4, HELD - ROPE + BOB[1] / 2 - 34), SWING, scale=(0.5, 0.36, 0.6), material=PRIMER, folder='Mechanisms'), swing, 'arm')
# A bar in front of the gap, so that nobody stands where the bridge comes down. The bridge takes it along
fall_time = math.sqrt(2 * falls / (78.0 / 2.6))
bx, by = near[0] - ux * (SILL - 84), near[1] - uy * (SILL - 84)
bar_there = p.mover('Chain_Bar_Gap', 'SM_Block', bx, by, LOW + 104, (0, 0, -900), 700, yaw + 90, sounds=None, scale=(WIDE / 100 - 0.1, 0.07, 0.07), acceleration=1500.0, hide_at_end=True,
                    loop_sound='None', start_sound='Bolt_Stop', stop_sound='None', sound_radius=3000.0)
for q in (-1, 1):
    p.turned('Ring/Sills', bx - q * uy * (WIDE / 2 - 4), by + q * ux * (WIDE / 2 - 4), LOW + 98, 9, 9, 98, yaw)
p.link(swing, effects=[(L('Chain_Arm'), ACT.MOVE_TO_END, 0.0), (L('Chain_Latch'), ACT.MOVE_TO_END, 0.05), (L('Chain_Bridge'), ACT.MOVE_TO_END, 0.35), (L('Chain_Bar_Gap'), ACT.MOVE_TO_END, 0.35 + fall_time)])
p.turned('Heart', swing_x, swing_y, HELD + 2, 220, 260, 60, SWING, collide=False)                                        # what it hangs from
p.add('Heart', 'SM_Pipe', *swung(-90, 0, HELD - 34), yaw=SWING + 90, pitch=-90, scale=(0.5, 0.5, 0.18))
# This side: a post at the shell, an arm over the ledge, and the chain that goes over its end to the weight
p.turned('Controls', *at(pull[0], 3352), LOW + 440, 20, 26, 441, pull[0])
p.turned('Controls', *at(pull[0], (3362 + TIP - 30) / 2), LOW + 372, 3362 - TIP + 30, 18, 30, pull[0], collide=False)
straight('Controls', (*at(pull[0], 3345), LOW + 236), (*at(pull[0], 3242), LOW + 346), 12, 12)
rope('Controls', (*at(pull[0], 3352), LOW + 434), (*at(pull[0], TIP - 20), LOW + 372), 1.3)
rope('Controls', (*at(pull[0], pull[1] - 20), LOW + 339), (*at(pull[0], TIP), LOW + 339), 0.9)
for far_out in (pull[1] - 20, TIP):                         # over two wheels to the weight
    p.add('Controls', 'SM_Crane_Sheave', *at(pull[0], far_out), LOW + 320, yaw=pull[0], scale=(0.34, 0.5, 0.34))
handle = p.chain('Chain_Pull', *at(*pull), LOW + 150, LOOK + 180, [(L('Chain_Swing'), ACT.TOGGLE, 0)], travel=45, up=192)
p.put(handle, once=False, denied_sound='None')             # the weight itself says when a pull was wrong, no buzzer on a chain

# Outside, through a hole in the shell: somebody sat here for a long time
bx, by = at(BALCONY, 3580)
BZ = D1 - 900
p.turned('Balcony', bx, by, BZ - 0.6, 400, 430, 30, BALCONY)
t = math.radians(BALCONY)
for s in (-1, 1):
    a, b = at(BALCONY, 3440), at(BALCONY, 3750)
    u = (-s * 150 * math.sin(t), s * 150 * math.cos(t))
    straight('Balcony', (a[0] + u[0], a[1] + u[1], BZ - 330), (b[0] + u[0], b[1] + u[1], BZ - 44), 26, 34)
    a, b = at(BALCONY, 3390), at(BALCONY, 3772)
    p.turned('Balcony', (a[0] + b[0]) / 2 + u[0] * 1.38, (a[1] + b[1]) / 2 + u[1] * 1.38, BZ + 40, 382, 16, 42, BALCONY)
out = (math.cos(t), math.sin(t))
x, y = at(BALCONY, 3752)
x, y = x - 150 * math.sin(t), y + 150 * math.cos(t)
straight('Things', (x, y, BZ + 20), (x, y, BZ + 232), 6)                                        # a post, an arm, and pipes that sound in the wind
straight('Things', (x - 3 * out[0], y - 3 * out[1], BZ + 229), (x + 74 * out[0], y + 74 * out[1], BZ + 234), 5)
straight('Things', (x, y, BZ + 186), (x + 42 * out[0], y + 42 * out[1], BZ + 229), 3.5)
p.drifter('Chain_Chimes', 'SM_Chain_Chimes', x + 66 * out[0], y + 66 * out[1], BZ + 231, turn=7)

# --- Arrival -----------------------------------------------------------------------------------------------------------------------------

EDGE_4 = CAR_4 + kit.CAR[0] / 2 + 8
FACE = 40300.0
p.block('Arrival', EDGE_4, FACE + 2, -760, 760, EXIT_Z - 46, EXIT_Z)
for x in (39060, 39480, 39900, 40220):
    p.block('Arrival', x - 26, x + 26, -748, 748, EXIT_Z - 112, EXIT_Z - 45, False)
for y in (-600, 600):
    p.block('Arrival', EDGE_4 + 20, FACE, y - 34, y + 34, EXIT_Z - 176, EXIT_Z - 108, False)
    straight('Arrival', (EDGE_4 + 260, y, EXIT_Z - 176), (FACE + 40, y, EXIT_Z - 1180), 70, 100)
    p.rail('Arrival/Rail', EDGE_4 + 10, y * 1.25, FACE - 4, y * 1.25, EXIT_Z)
for a, b in ((-750, -488), (-172, 172), (488, 750)):
    p.rail('Arrival/Rail', EDGE_4 + 9, a, EDGE_4 + 9, b, EXIT_Z, 130)
p.add('Portals', 'SM_Chain_Portal', CAR_4 + kit.REST, 0, EXIT_Z, yaw=180, collide=True)
ends(CAR_4 + kit.REST, D2 + kit.cable(kit.RIDE + kit.REST), lambda y, h: (FACE + 60, y, EXIT_Z + 660 + h))

# The wall: pale, without an end above and below. Seven columns of it with nothing equal in their tops, more behind them, see 4b. Behind it is nothing but the next place
WALL = ((0, 30, 7600, 0.517), (-2275, 100, 8800, 1), (2275, 260, 5300, 1), (-5900, 900, 15200, 1), (5320, 1500, 9600, 1), (-9100, 2300, 6900, 1), (8700, 900, 17800, 1))        # y, how far back, its top begins, width
HALL_AT = 3, 6800                                       # number of the column and height of a piece that is missing: one looks into a hall behind it
FRONTS = {name: kit.front(seed, name == 'Top').lamps for name, seed in kit.FRONTS}
LOWEST = -12600                                         # below that it is only a shade in the mist


def front(name, x, y, z, wide=1.0, high=1.0):
    """A piece of it. What is not needed to close the hall is only there while one looks at it from here, see `ahead`: else it could be seen from outside of `blinds`."""
    row = (x, y, z, 180.0, (1.0, wide, high))
    (AHEAD_ROWS.setdefault(f'SM_Chain_Front_{name}', []).append(row) if abs(y) > 4000 or z > 5000 else p.add('Wall', f'SM_Chain_Front_{name}', *row[:3], yaw=180, scale=row[4]))
    for u, v, w in FRONTS[name]:
        if r.random() < 0.13:
            AHEAD_ROWS.setdefault('SM_LightStrip_Warm' if r.random() < 0.7 else 'SM_LightStrip', []).append((x - u, y - v * wide, z + w * high, 180.0, (1.4, 0.5, 1.6)))


AHEAD_ROWS = {}                                         # mesh: (x, y, z, yaw, scale)
for n, (y, back, top, wide) in enumerate(WALL):
    z, k = top, 0
    front('Top', FACE + back, y, top, wide, (1.0, 1.15, 0.9)[n % 3])
    while z > LOWEST:
        low = max(z - 4200, LOWEST)
        if n == 0 and low < 2760 and z > 1300:          # the middle, with the door in it, is closed
            break
        if (n, low) != HALL_AT:
            front('AB'[(n + k) % 2], FACE + back, y, low, wide, (z - low) / 4200)
        z, k = low, k + 1
    if n == 0:
        front('B', FACE + back, y, -2900, wide)
        front('A', FACE + back, y, -7100, wide)
        front('B', FACE + back, y, -11300, wide)
        shut = z
    for low in range(-24000, int(LOWEST if n else -11300), 2850):
        p.block('Wall', FACE + back, FACE + back + 200, y - 1490 * wide, y + 1490 * wide, low, min(low + 2850, LOWEST if n else -11300), False)
y, x, low = WALL[HALL_AT[0]][0], FACE + WALL[HALL_AT[0]][1], HALL_AT[1]
for box in ((2600, 2800, -1500, 1500, 0, 4200), (0, 2700, -1700, -1480, 0, 4200), (0, 2700, 1480, 1700, 0, 4200), (-180, 2700, -1600, 1600, -10, 60), (-90, 2700, -1600, 1600, 4100, 4240),
            (-60, 160, -1500, 1500, 3500, 4150), (300, 2700, -1500, -300, 1500, 1580), (300, 420, -1500, -300, 1580, 1690), (2100, 2600, 300, 1100, 50, 2300),
            *((u, u + 170, v, v + 170, 0, 4150) for u in (120, 1300) for v in (-820, 640)), *((u, u + 90, -1500, 1500, 3820, 4110) for u in (700, 1500, 2300))):
    AHEAD_ROWS.setdefault('SM_Block', []).append((x + (box[0] + box[1]) / 2, y + (box[2] + box[3]) / 2, low + (box[4] + box[5]) / 2, 0.0, tuple((box[k + 1] - box[k]) / 100 for k in (0, 2, 4))))
for u, v, w in ((2000, -1000, 1330), (2000, -500, 1330), (900, -700, 1330), (2580, 700, 2700), (1500, 0, 3700), (700, 0, 3700)):
    AHEAD_ROWS.setdefault('SM_LightStrip_Warm', []).append((x + u, y + v, low + w, 180.0, (2.4, 0.7, 2.2)))
z, n = 1300, 0
while z < shut:                                         # the middle
    high = min(z + (620, 480, 760)[n % 3], shut)
    for low, up in ((z, min(high, EXIT_Z)), (max(z, EXIT_Z + 440), high)):
        if up > low + 5:
            d = (0, 26, 12)[n % 3]
            p.block('Wall', FACE + d, FACE + 100, -775, 775, low, up, low < EXIT_Z + 900)
    z, n = high, n + 1
for y in (-1, 1):
    p.block('Wall', FACE - 34, FACE + 90, *sorted((y * 640, y * 772)), EXIT_Z - 700, EXIT_Z + 1900, False)
p.block('Wall', FACE - 60, FACE + 60, -772, 772, EXIT_Z + 560, EXIT_Z + 760, False)          # holds the cables
ROOM = (FACE + 100, 41700.0, -700.0, 500.0)
p.room('Arrival/Hall', *ROOM, EXIT_Z, EXIT_Z + 440, doors=[('-x', -300, 300, 340), ('+x', -640, -400, 262)], wall=100)
p.room('Arrival/Lock', 41800, 42500, -700, 330, EXIT_Z, EXIT_Z + 380, doors=[('+x', -120, 120, 262)], sides='+x-y+y', wall=100)
for x in (40720, 41060, 41400):
    for y, s in ((ROOM[2], 1), (ROOM[3], -1)):
        p.block('Arrival/Hall', x - 24, x + 24, *sorted((y, y + s * 34)), EXIT_Z, EXIT_Z + 392, False)
    p.block('Arrival/Hall', x - 28, x + 28, ROOM[2], ROOM[3], EXIT_Z + 390, EXIT_Z + 441, False)
for x in (42030, 42270):
    p.block('Arrival/Lock', x - 20, x + 20, -700, 330, EXIT_Z + 336, EXIT_Z + 381, False)
    for y, s in ((-700, 1), (330, -1)):
        p.block('Arrival/Lock', x - 20, x + 20, *sorted((y, y + s * 26)), EXIT_Z, EXIT_Z + 338, False)
for x in (40560,):                                      # a bench for whoever waited here
    p.block('Arrival/Bench', x, x + 260, 446, 498, EXIT_Z + 38, EXIT_Z + 46)
    for e in (30, 220):
        p.block('Arrival/Bench', x + e, x + e + 14, 454, 498, EXIT_Z - 1, EXIT_Z + 39)
# Those who went on to the town behind this left here what they could not carry: a counter, and shelves up to the ceiling. Everything has a number, nobody came back for it
packed = random.Random('luggage')


def suitcase(x, y, z, yaw, size=1.0, roll=0.0, pitch=0.0):
    p.add('Arrival/Luggage', 'SM_Mist_Suitcase', x, y, z, yaw=yaw, roll=roll, pitch=pitch, scale=(size, size * packed.uniform(0.9, 1.25), size * packed.uniform(0.92, 1.1)))


def bay(x, y, yaw, loads):
    """A shelf at a wall. `loads`: what is on its boards, from below. B sacks, S suitcases, s a few of them, - nothing. The fifth one is on top."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    p.add('Arrival/Luggage', 'SM_Chain_Shelf', x, y, EXIT_Z, yaw=yaw, collide=True)
    p.add('Arrival/Luggage', 'SM_Chain_Tags', x, y, EXIT_Z, yaw=yaw, scale=(1, packed.choice((1, -1)), 1))
    for load, z in zip(loads, (*kit.BOARDS, kit.SHELF_TOP)):
        if load == 'B':
            p.add('Arrival/Luggage', 'SM_Chain_Bundles', x, y, EXIT_Z + z, yaw=yaw, scale=(1, packed.choice((1, -1)), packed.uniform(0.9, 1.1)))
        elif load in 'Ss':
            u = -92.0 + (packed.uniform(20, 80) if load == 's' else 0)
            while u < 70:
                size = packed.uniform(0.78, 0.98)
                if packed.random() < 0.28 and u < 28:       # this one stands along the shelf
                    v, u, turn = u + 33 * size, u + 68 * size, 90
                else:
                    v, u, turn = u + 13 * size, u + 25 * size + packed.uniform(1, 5), 0
                suitcase(x + c * (31 + packed.uniform(-3, 3)) - s * v, y + s * 31 + c * v, EXIT_Z + z + 0.4, yaw + turn + packed.uniform(-5, 5), size)
                if load == 's' and packed.random() < 0.4:
                    break


for y, loads in ((-228, 'SBSs-'), (-26, 'BSBSs'), (176, 'SSs-B'), (378, 'BsSBS')):
    bay(ROOM[1] - 1, y, 180, loads)
bay(41230, ROOM[3] - 1, -90, 'SBsBs')
for x0, x1, y0, y1, z0, z1 in ((41330, 41372, -276, 318, 0, 98), (41322, 41384, -284, 326, 98, 104)):           # the counter, one passes at its left end
    p.block('Arrival/Counter', x0, x1, y0, y1, EXIT_Z + z0, EXIT_Z + z1)
for i in range(6):
    p.add('Arrival/Boards', 'SM_Chain_Boards', 41330, -226.5 + 99 * i, EXIT_Z - 40, yaw=180, scale=(1, 0.99, 1))
suitcase(41353, -120, EXIT_Z + 104.2, 82, 0.95)                             # handed in, and never put away
suitcase(41352, 96, EXIT_Z + 104.2, 100, 0.8)
p.add('Arrival/Luggage', 'SM_Chain_Bundles', 41270, 210, EXIT_Z, yaw=172)   # there was no more room
for x, y, yaw, size in ((41292, 60, 84, 1.0), (41268, 34, 97, 0.9), (41284, -150, 12, 1.05)):
    suitcase(x, y, EXIT_Z, yaw, size)
suitcase(41655, -388, EXIT_Z, 4, 0.72)                                      # and a small one stands at the door
for i in range(13):                                     # painted boards around the room, not behind the shelves
    x = ROOM[0] + 50 + 100 * i
    p.add('Arrival/Boards', 'SM_Chain_Boards', x, ROOM[2], EXIT_Z, yaw=90)
    p.add('Arrival/Boards', 'SM_Chain_Boards', x, ROOM[3], EXIT_Z, yaw=-90)
for y in (-650, -550, -450, -350, 350, 450):
    p.add('Arrival/Boards', 'SM_Chain_Boards', ROOM[0], y, EXIT_Z, yaw=0)
for y in (-560, -470):                                  # and pipes that go on
    p.add('Arrival/Pipes', 'SM_Pipe', FACE + 90, y, EXIT_Z + 366, pitch=-90, scale=(0.22, 0.22, 1.36))
for s in (-1, 1):
    p.block('Exit', 42600, EXIT_X, *sorted((s * 140, s * 230)), EXIT_Z - 61, EXIT_Z + 560)
    for x0, x1 in ((EXIT_X - 75, EXIT_X - 55), (EXIT_X - 13, EXIT_X)):          # the leaf slides up between these two
        p.block('Exit/Slot', x0, x1, *sorted((s * 120, s * 142)), EXIT_Z, EXIT_Z + 262)
p.block('Exit', 42598, EXIT_X, -230, 230, EXIT_Z - 90, EXIT_Z - 0.3)
p.block('Exit', 42598, EXIT_X - 75, -141, 141, EXIT_Z + 270, EXIT_Z + 560)
for x0, x1 in ((EXIT_X - 75, EXIT_X - 55), (EXIT_X - 13, EXIT_X)):
    p.block('Exit/Slot', x0, x1, -142, 142, EXIT_Z + 260, EXIT_Z + 560)
p.block('Exit', 42598, EXIT_X, -232, 232, EXIT_Z + 558, EXIT_Z + 600)
p.door('Chain_Door', EXIT_X - 34, 0, EXIT_Z, 0, areas=['chain', 'blinds'], stays=True)

# --- What holds the cars, and the controls ------------------------------------------------------------------------------------------------------


def bar(label, x, z, way, edge_x):
    """A bar in front of both cars. It sinks when the crank turns, or the lever is down."""
    m = p.mover(label, 'SM_Block', x, 0, z + 98, (0, 0, -260), 70, sounds='door', scale=(0.34, 10.1, 0.40), acceleration=60)
    for s in (-1, 1):
        p.block('Bars', x - 26, x + 26, *sorted((s * 512, s * 560)), z - 220, z + 320)
        p.block('Bars', x - 34, x + 34, *sorted((s * 505, s * 566)), z + 316, z + 332, False)
        straight('Bars', (edge_x, s * 545, z - 80), (x, s * 545, z - 80), 34, 60)
        straight('Bars', (edge_x, s * 545, z - 190 if abs(edge_x - x) > 500 else z - 130), (x, s * 545, z - 200), 26, 30)
    return m


def signal(name, x, z, yaw):
    """Six lamps on the posts of the bar, one after another, from below to above."""
    row = p.spawn(unreal.StratumLightRow, f'Chain_Row_{name}', f'{p.tag}/Light', x, 0, z)
    p.put(row, lamp_mesh=p.mesh('SM_Stacks_Lamp'), interval=(LEAVES - 1.0) / 6, thud=False, power_sound='Crank_Latch', max_lights=1, light_intensity=9.0, light_radius=1300.0,
          light_color=unreal.Color(r=255, g=226, b=186, a=255))
    placed = []
    for i in range(6):
        s, h = 1 if i % 2 else -1, 48 + 104 * (i // 2) + (0 if i % 2 else -0)
        placed.append(unreal.Transform(location=[(x + (27 + 8) * math.cos(math.radians(yaw))) - x, s * 536, h], rotation=unreal.Rotator(yaw=yaw), scale=[0.45, 0.28, 0.9]))
        p.block('Bars', x - 28, x + 28, s * 536 - 25, s * 536 + 25, z + h - 18, z + h + 18, False)
    row.set_editor_property('lamps', placed)
    return row


bar('Chain_Bar_1', CAR_1 + 246, 0, 1, EDGE - 20)
bar('Chain_Bar_2', CAR_3 + 246, D2, 1, CX + kit.DOCK[1] - 20)
signal('Go_1', CAR_1 + 246, 0, 180)
signal('Go_2', CAR_3 + 246, D2, 180)
POST = EDGE - 52
p.stand('Controls', POST, 0, 0, 180, top=134, wide=46)
winch = EDGE + 26                                       # what it turns: a drum outside at the edge, and the rope goes from there to the beam below the bar, which it pulls down
for s in (-1, 1):
    straight('Controls', (EDGE - 20, s * 34, -22), (winch + 14, s * 34, -22), 9, 16)
    pipe('Controls', (winch, s * 30, -22), (winch, s * 33, -22), 52)
pipe('Controls', (winch, -36, -22), (winch, 36, -22), 24)
straight('Controls', (POST + 44, 19, 60), (winch - 8, 19, -10), 4)
p.block('Bars', CAR_1 + 246 - 14, CAR_1 + 246 + 14, -520, 520, -236, -204, False)
pipe('Bars', (CAR_1 + 246 - 26, -9, -196), (CAR_1 + 246 - 26, 9, -196), 34)
rope('Controls', (winch, 0, -34), (CAR_1 + 246 - 28, 0, -180), 0.35)
start = [(L(name), ACT.POWER_ON, LEAVES) for name in CARS_1] + [(L(f'Chain_Weight_{n}'), ACT.POWER_ON, LEAVES) for n in (1, 2)]
p.crank('Crank_Car', POST, 0, 110, 180, driven=L('Chain_Bar_1'), turns=3, rows=[(L('Chain_Row_Go_1'), ACT.POWER_ON, 0.2), *start])
POST_2 = CX + kit.DOCK[1] - 54
p.stand('Controls', POST_2, 0, D2, 180, top=150)
# Its wire runs along the railing, below the edge past the car, over the beam and up to the box at the post of the bar
wire = [(POST_2 + 10, 4, D2 + 58), (POST_2 + 36, 4, D2 + 58), (POST_2 + 36, 40, D2 + 58), (POST_2 + 40, 166, D2 + 58), (POST_2 + 40, 166, D2 - 34), (POST_2 + 57, 166, D2 - 34), (POST_2 + 57, 545, D2 - 34),
        (POST_2 + 57, 545, D2 - 47), (CAR_3 + 246 - 30, 545, D2 - 47), (CAR_3 + 246 - 30, 545, D2 + 250)]
for a, b in zip(wire, wire[1:]):
    straight('Controls', a, b, 4)
p.block('Controls', CAR_3 + 246 - 54, CAR_3 + 246 - 25, 520, 570, D2 + 246, D2 + 300, False)
for z in (D2 + 20, D2 + 130, D2 + 220):
    p.block('Controls', CAR_3 + 246 - 34, CAR_3 + 246 - 25, 538, 552, z - 3, z + 3, False)
p.lever('Lever_Car', POST_2, 0, D2 + 125, 180, [(L('Chain_Bar_2'), ACT.MOVE_TO_END, 0.3), (L('Chain_Row_Go_2'), ACT.POWER_ON, 0.4), (L('Chain_Stream_Comes'), ACT.POWER_ON, 1.5), *[(L(name), ACT.POWER_ON, LEAVES) for name in CARS_2]])

# --- Out there ----------------------------------------------------------------------------------------------------------------------------------------

# An older line. Its landing with the buffer is the first thing one sees outside. Its cables still go all the way to the tower, its car stopped half way, and the lamp in it is still on
OLD_MAST, OLD_ANGLE, OLD_SAG, OLD_AT = (660.0, 600.0, 470.0), 120.0, 880.0, 0.4875        # where the cables begin, side of the tower where they end, how far they hang through, where the car is
OX, OY = 980.0, 600.0                                   # where its cable begins
p.block('Old', 520, OX, 128, 740, -34.6, -0.4)
for x in (560, 760, 940):
    p.block('Old', x - 14, x + 14, 124, 734, -70, -33, False)
for y in (240, 700):
    straight('Old', (530, y, -90), (OX - 10, y, -90), 34, 58)
    straight('Old', (OX - 60, y, -110), (OX - 60, 96, -480 if y > 300 else -240), 26, 34)
p.block('Old', 540, OX - 20, 60, 110, -520, -118, False)
p.rail('Old/Rail', 528, 130, 528, 732, 0)
p.rail('Old/Rail', 528, 732, OX - 8, 732, 0)
for y in (OY - 105, OY + 105):                          # the buffer
    p.block('Old/Buffer', OX - 74, OX - 34, y - 19, y + 19, -1, 104)
    straight('Old/Buffer', (OX - 230, y, 2), (OX - 60, y, 78), 18, 22)
    p.add('Old/Buffer', 'SM_Pipe', OX - 36, y, 76, pitch=-90, scale=(0.30, 0.30, 0.075))
    p.block('Old/Buffer', OX + 32, OX + 40, y - 27, y + 27, 48, 104, False)
p.block('Old/Buffer', OX - 70, OX - 38, OY - 104, OY + 104, 58, 92)
p.rail('Old/Rail', OX - 9, 134, OX - 9, OY - 150, 0)
for y in (OY - 118, OY + 118):                          # and what holds the cable
    p.block('Old/Mast', 640, 680, y - 20, y + 20, -1, 452)
    straight('Old/Mast', (530, y, 60), (650, y, 330), 18, 24)
p.block('Old/Mast', 634, 686, OY - 150, OY + 150, 450, 486, False)
end = (*at(OLD_ANGLE, kit.shell(1000) + 300), 1000.0)


def old_cable(f):
    """The middle between both cables, f from 0 to 1."""
    return tuple(OLD_MAST[k] + (end[k] - OLD_MAST[k]) * f - (4 * OLD_SAG * f * (1 - f) if k == 2 else 0) for k in range(3))


yaw = math.degrees(math.atan2(end[1] - OLD_MAST[1], end[0] - OLD_MAST[0]))
a, b = old_cable(OLD_AT - 0.004), old_cable(OLD_AT + 0.004)
lean = math.atan2(b[2] - a[2], math.dist(a[:2], b[:2]))
t = math.radians(yaw)
across = (-math.sin(t), math.cos(t))
old = tuple(v + d for v, d in zip(old_cable(OLD_AT), (kit.HANG * math.sin(lean) * math.cos(t), kit.HANG * math.sin(lean) * math.sin(t), -kit.HANG * math.cos(lean))))
for group, part in (('Old', 'SM_Chain_Car'), ('Old', 'SM_Chain_Car_Floor'), ('Light', 'SM_Chain_Car_Lamp')):
    p.add(group, part, *old, yaw=yaw, pitch=math.degrees(lean))
steps = 30
for side in (-22, 22):                                  # through the rollers of the car and on to both sides
    points = [tuple(v + d for v, d in zip(old_cable(i / steps), (side * across[0], side * across[1], 0))) for i in range(steps + 1)]
    for a, b in zip(points, points[1:]):
        rope('Old', a, b, 1.5)
    rope('Old', points[0], (530, OY + side, 330), 1.5)
    rope('Old', (530, OY + side, 330), (470, OY + side - 330, -300), 1.5)
a, b = at(OLD_ANGLE, kit.shell(1000) - 60), at(OLD_ANGLE, kit.shell(1000) + 330)              # what they are tied to at the tower
straight('Old', (*a, 930), (*b, 930), 150, 90)
straight('Old', (*at(OLD_ANGLE, kit.shell(500) - 20), 500), (*at(OLD_ANGLE, kit.shell(1000) + 250), 890), 60, 70)
p.turned('Old', *end[:2], 1046, 110, 150, 120, yaw, collide=False)
p.turned('Old', *at(OLD_ANGLE, kit.shell(1000) + 170), 1010, 150, 90, 40, OLD_ANGLE, collide=False)

# Below the second ride: the mouth of another tower like the first one. Its rim is so high that the car passes over it with 4 m to spare
MX, MZ = 31600.0, -6950.0
lost = {97.5, 262.5, 277.5}
for i in range(kit.SIDES):
    angle = 7.5 + kit.STEP * i
    if angle not in lost:
        p.add('Mouth', f'SM_Chain_Shell_{"ABACABCA"[(5 * i) % 8]}', MX, 0, MZ, yaw=angle, scale=(1, 1, 1 if i % 3 else 0.96))
    p.add('Mouth/Below', f'SM_Chain_Shell_{"ABAACAAB"[(3 * i) % 8]}', MX, 0, MZ - 15450, yaw=angle)
for i, (angle, z) in enumerate(((22.5, 5150), (37.5, 4650), (52.5, 4150), (67.5, 3650), (82.5, 3150), (112.5, 2150), (127.5, 1650), (142.5, 1150), (157.5, 650), (172.5, 150))):
    if i != 4:                                          # stairs that still have light lead down in it
        t = math.radians(angle)
        far = kit.shell(z) - 26
        p.add('Light', 'SM_LightStrip', MX + far * math.cos(t), far * math.sin(t), MZ + z, yaw=angle + 180, scale=(1, 0.8, 1.2))
        p.turned('Mouth/Steps', MX + (far - 60) * math.cos(t), (far - 60) * math.sin(t), MZ + z - 170, 200, 2 * far * math.tan(kit.HALF) - 4, 34, angle, collide=False)

# Something burns far down in it. What is left of its floors stands black in front of that, and the cars go right over it. These blocks have no light of their own, see LOOKS in build_kit_deep.py
fire = random.Random('fire')


def black(a, b, wide, high):
    """Like straight(), but it only gets the light from below."""
    n = max(1, math.ceil(math.dist(a, b) / 1400))
    yaw, pitch = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        p.add('Mouth/Floors', 'SM_Chain_Far_Block', *(a[k] + (b[k] - a[k]) * (q + 0.5) / n for k in range(3)), yaw=yaw, pitch=pitch, scale=(math.dist(a, b) / n / 100, wide / 100, high / 100), collide=False)


for z, turn, step in ((-3600, 24, 780), (-5300, 66, 900)):
    a = math.radians(turn)
    c, s = math.cos(a), math.sin(a)
    floor = lambda u, v, h=0.0: (MX + u * c - v * s, u * s + v * c, z + h)
    reach = kit.shell(z - MZ) - 40
    ends_at = {}
    for i in range(-3, 4):                              # girders from the wall as far as they still go
        half = math.sqrt(reach ** 2 - (i * step) ** 2)
        for side in (-1, 1):
            long = half - fire.choice((0.0, 0.18, 0.35, 0.5, 0.7)) * reach
            if long < half - 200:
                ends_at[i, side] = (half, long)
                black(floor(side * half, i * step), floor(side * long, i * step, -fire.choice((0, 0, 60, 260))), 90, 230)
    for (i, side), (half, long) in ends_at.items():     # and what lies across, where both are left
        if (i + 1, side) in ends_at:
            other = ends_at[i + 1, side]
            u = min(half, other[0]) - 260
            while u > max(long, other[1]) + 60:
                if fire.random() < 0.75:
                    black(floor(side * u, i * step), floor(side * u, (i + 1) * step), 70, 110)
                u -= 420
for i in range(9):                                      # and what still hangs into it
    t, far = math.radians(fire.uniform(0, 360)), fire.uniform(900, 2300)
    x, y = MX + far * math.cos(t), far * math.sin(t)
    rope('Mouth/Floors', (x, y, -3500), (x, y, -3500 - fire.uniform(1500, 5200)), fire.uniform(1.4, 2.6))

# The mountain of `stacks` ends to both sides in a straight wall, because nobody sees it from there. Seen from the ropes it goes on: blocks of cells, step by step down into the haze.
# (x and y of the corner next to it, top, width in pieces of 9 m), in the coordinates of `stacks`: that is 26000 further and 4500 lower
slope = random.Random('slope')
FRONT_X = 22500 - 26000                                 # its side that looks at the ropes
for s, y0, steps in ((-1, 8850, ((8100, 1, 0), (6600, 1, 600), (6900, 1, 1500), (5100, 2, 300), (2700, 1, 900), (3300, 1, 0), (900, 2, 1200), (-1500, 1, 300), (-2700, 2, 900))),
                     (1, 8850, ((-600, 1, 300), (-2400, 2, 0), (-1500, 1, 900), (-3900, 2, 300)))):
    y = y0
    for top, wide, back in steps:
        x, high = FRONT_X - back, top - 4500
        p.block('Slope', x - 5400, x - 288, *sorted((s * (y + 30), s * (y + 900 * wide))), -10500, high - 1, False)
        for w in range(wide):
            z, u = high, s * (y + 900 * w + 450)
            while z > -10500:
                p.add('Slope', f'SM_Stacks_Wall_{slope.choice("AEBEAE")}', x, u, z - 1800)
                z -= 1800
        for i in range(slope.randint(1, 3)):            # what was put on top of it
            a, b, c = slope.uniform(150, 420), slope.uniform(150, 380), slope.choice((150, 300, 300, 600))
            d, e = slope.uniform(500, 3500), s * (y + slope.uniform(250, 900 * wide - 250))
            p.block('Slope', x - d - a, x - d + a, e - b, e + b, high - 1, high + c, False)
        if slope.random() < 0.7:
            p.add('Light', 'SM_LightStrip_Warm', x - 120, s * (y + 900 * wide - 450), high - slope.choice((1, 2, 4)) * 300 - 60, scale=(1.5, 0.3, 1.2))
        y += 900 * wide

# Still growing: a crane on the edge of the tower, far above
straight('Crane', (CX - 1720, -4090, 7440), (CX + 1720, -4090, 7440), 60, 110)
p.drifter('Chain_Crane_Load', 'SM_Stacks_Load', CX - 1200, -4090, 7502, travel=(2400, 0, 0), speed=40)

# --- 4b. What lies ahead --------------------------------------------------------------------------------------------------------------------------------------
# The cars go towards something that has no end and is still being built: a layer 440 m overhead with a hole where light falls in, the towers that carry it, what hangs from it, and two
# places with machines: a tower that grows in front of the light on the left, and one that grows down on the right, behind the old car. All of it in meters.
# The horizon of `dawn` lies behind the player and to both sides, this is the part it does not have. The meshes come from build_kit_deep.py and hold their light in the map.
# Everything here belongs to Area_ahead: it is shown in `stacks` and `chain`, and never from `blinds` on, where the planet begins in this direction

M = 100.0
AHEAD = 'Far_Ahead'
OVER, FOOT = 440, -330                                  # underside of the layer, and how deep the towers go. Deeper nothing can be seen through the mist
LIGHT = [(1170, -1010), (1290, -640), (1200, -400), (1500, -300), (1830, -390), (2060, -290), (2460, -520), (2380, -930), (2120, -1190), (1700, -1060), (1480, -1220)]
GAPS = [LIGHT, [(470, 210), (640, 180), (720, 330), (690, 470), (520, 430)], [(1000, 700), (1180, 660), (1290, 900), (1080, 980)], [(760, -900), (900, -1010), (820, -1210), (640, -1130)],
        [(320, -240), (530, -240), (530, 320), (320, 320)]]             # in front of the lit window of `rise`, 418 m up at y = 39: from there one looks out over everything
BORDER = [(330, -1750), (2900, -1750), (2900, 2100), (-420, 2100), (-380, 1020), (60, 660), (300, 440), (430, 240), (350, 60), (390, -170), (240, -400), (200, -760), (250, -1050)]      # it is not closed on this side
GROWS, GROWS_K = (325, -560, -20), 0.5                 # the tower that is built, how high it was before, and its size
HANGS, HANGS_K = (305, 660, OVER + 10), 0.42            # the one that grows downwards
dice = random.Random('ahead')                           # an own one, so that nothing near moves when this changes


def ahead(mesh, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    AHEAD_ROWS.setdefault(mesh, []).append(unreal.Transform(location=[x * M, y * M, z * M], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=scale if isinstance(scale, tuple) else (scale,) * 3))


def big(kind, *place, **more):
    ahead(f'SM_Chain_Far_{kind}', *place, **more)


WALL = country.WALL_X - strata.PLACES['chain']['at'][0]  # the great wall of country.py, and behind it the room of the planet. Until 2026-12-25 towers stood there, up to 2 km further


def front(x, y):
    """What stood behind the wall leans on it now, in the same direction as before."""
    return (x, y) if x < 430 else (430 + (x - 430) * 0.03, y)


def trunk(x, y, z0, z1, w, kinds=('A', 'B', 'C'), masses=3):
    """Pieces on top of each other, never quite in line, with what grew on them. `w` 1 is about 240 m wide."""
    n = max(1, round((z1 - z0) / (400 * w)))
    parts, z = [dice.uniform(0.85, 1.15) for _ in range(n)], z0
    for part in parts:
        tall, wide = (z1 - z0) * part / sum(parts), w * dice.uniform(0.86, 1.12)
        big(f'Trunk_{dice.choice(kinds)}', x + 9 * w * dice.uniform(-1, 1), y + 9 * w * dice.uniform(-1, 1), z, yaw=90 * dice.randrange(4) + dice.uniform(-4, 4), scale=(wide, wide, tall / 400))
        z += tall
    for i in range(masses):
        a, m = dice.uniform(0, math.tau), w * dice.uniform(0.55, 1.0)
        big(f'Mass_{dice.choice("AB")}', x + 90 * w * math.cos(a), y + 90 * w * math.sin(a), z0 + (z1 - z0) * (i + dice.random()) / masses, yaw=dice.uniform(0, 360), scale=(m, m, m * dice.uniform(0.8, 1.6)))


def carrier(x, y, w, kinds=('A', 'B', 'C'), masses=4):
    """A trunk that reaches the layer and spreads into it."""
    trunk(x, y, FOOT, OVER + 25, w, kinds, masses)
    big('Roots', x, y, OVER + 4, yaw=dice.uniform(0, 360), scale=(w, w, w * dice.uniform(0.6, 0.9)))
    for i in range(2):
        a, m = dice.uniform(0, math.tau), w * dice.uniform(0.7, 1.0)
        big(f'Mass_{dice.choice("AB")}', x + 95 * w * math.cos(a), y + 95 * w * math.sin(a), OVER - 8, yaw=dice.uniform(0, 360), scale=m)


def between(kind, a, b, wide, high):
    """A mesh of 1000 m from one point to another."""
    d = [b[k] - a[k] for k in range(3)]
    big(kind, *a, yaw=math.degrees(math.atan2(d[1], d[0])), pitch=math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), scale=(math.dist(a, b) / 1000, wide, high))


def inside(shape, x, y):
    found = False
    for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            found = not found
    return found


def layer(x, y, a):
    """Large pieces, smaller ones where it is not closed."""
    hits = [inside(BORDER, x + a * i / 4, y + a * k / 4) and not any(inside(h, x + a * i / 4, y + a * k / 4) for h in GAPS) for i in range(5) for k in range(5)]
    if not any(hits):
        return
    if not all(hits) and a > 160:
        for i in (0, 1):
            for k in (0, 1):
                layer(x + i * a / 2, y + k * a / 2, a / 2)
        return
    if sum(hits) < 13:
        return
    loose = 0.0 if all(hits) else 0.08 * a              # at an edge every piece ends at another place and height
    s = a / 1000 * dice.uniform(1.0, 1.06)
    big(f'Ceiling_{dice.choice("AB")}', x + a / 2 + dice.uniform(-loose, loose), y + a / 2 + dice.uniform(-loose, loose), OVER + (dice.uniform(-22, 40) if loose else dice.uniform(-8, 8)),
        yaw=90 * dice.randrange(4) + dice.uniform(-1, 1) * (5 if loose else 1), scale=(s, s, dice.choice((0.12, 0.18, 0.26, 0.36)) if loose else dice.uniform(0.28, 0.34)))


def machines(label, x, y, z, k, rotation, radius, angles, below, steps, timing, machine, clearance, reach):
    """AStratumBuilder as in place_dawn.py. `steps`: blocks from bottom to top as (x, y, z, sizes) in the meters of the actor, before `k`. `below`: where they come from. Returns its posts."""
    posts = [(radius * k * math.cos(math.radians(a)), radius * k * math.sin(math.radians(a)), below) for a in angles]
    order = []
    for step in steps:                                  # inside a step, every machine takes what is closest to it
        rest = [tuple(v * k for v in q) for q in step]
        while rest:
            q = posts[len(order) % len(posts)]
            order.append(min(rest, key=lambda b: math.dist(b[:2], q[:2])))
            rest.remove(order[-1])
    b = p.spawn(unreal.StratumBuilder, label, f'{p.tag}/Ahead', x * M, y * M, z * M, rotation=rotation)
    b.tags = [*b.tags, AHEAD]
    p.scenery.remove(b)
    p.put(b, **{f'{part}_mesh': p.mesh(f'SM_Chain_Far_{kind}') for part, kind in (('block', 'Brick'), ('climber', 'Climber'), ('arm', 'Arm'))}, lamp_mesh=p.mesh('SM_LightStrip'),
          lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[40, 5, 40]),
          blocks=[unreal.Transform(location=[v * M for v in q[:3]], rotation=unreal.Rotator(), scale=[q[3] / 80, q[4] / 80, q[5] / 50]) for q in order],
          posts=[unreal.Vector(*(v * M for v in q)) for q in posts], cycle=timing[0], placed_at_start=timing[1], clearance=clearance * k * M, rest_reach=reach * k * M, machine_scale=machine * k)
    return posts


def post(x, y, z0, z1, wide):
    """In pieces: the mist is worked out per vertex."""
    n = max(1, round((z1 - z0) / 90))
    for i in range(n):
        w = wide * (1 + 0.06 * (i % 2))
        big('Block', x, y, z0 + (z1 - z0) * (i + 0.5) / n, scale=(w, w, (z1 - z0) / n))


for i in range(6):
    for k in range(7):
        layer(-480 + 600 * i, -1800 + 600 * k, 600)

# Towers that carry it. The first row stands apart, so that one sees the wall behind them
for x, y, w, kinds in ((530, -405, 0.42, 'AC'), (860, 330, 0.42, 'BA'), (1210, -215, 0.55, 'BC'), (1330, 560, 0.60, 'AC'), (1000, 1190, 0.62, 'CB'), (700, -1080, 0.60, 'BA'), (240, 860, 0.45, 'AB'),
                       (1850, -190, 0.85, 'CA'), (2060, 470, 0.90, 'BA'), (2330, -1130, 1.0, 'AB'), (1480, -1420, 0.8, 'CA'), (1640, 1240, 0.9, 'AC'), (-150, 1420, 0.8, 'BC'), (2560, -330, 1.1, 'AC')):
    if x < 1400:
        carrier(*front(x, y), min(w, 0.42), tuple(kinds), 4)
for x, y, top, w in ((820, -260, -60, 0.24), (1010, 60, 60, 0.30), (940, -760, 40, 0.34), (1500, -700, 130, 0.40), (760, 900, -20, 0.3), (1500, 210, 150, 0.42)):      # never got that high
    trunk(*front(x, y), FOOT, top, w, masses=2)
big('Frame', *front(940, -760), 34, yaw=20, scale=0.42)
for x, y, w, long in ((470, -190, 0.26, 230), (900, -60, 0.36, 270), (610, 290, 0.22, 170), (1120, 90, 0.45, 300), (760, -560, 0.3, 210), (1180, 280, 0.4, 330), (430, 700, 0.3, 240), (2030, -20, 0.6, 330),
                      (1100, 860, 0.4, 250), (1700, 760, 0.6, 340), (1010, -1230, 0.5, 280)):                    # what hangs from it
    big('Hanging', x, y, OVER + 12, yaw=dice.uniform(0, 360), scale=(w, w, long / 780))
for i in range(22):
    x, y, w = dice.uniform(450, 2300), dice.uniform(-1500, 1700), dice.uniform(0.25, 0.6)
    if x < WALL and inside(BORDER, x, y) and not any(inside(h, x, y) for h in GAPS) and min(math.dist((x, y), q[:2]) for q in (GROWS, HANGS)) > 230:
        big(f'Mass_{dice.choice("AB")}', x, y, OVER + 6, yaw=dice.uniform(0, 360), scale=(w, w, w * dice.uniform(0.6, 1.2)))
for kind, a, b, wide, high in (('Bridge', (530, -405, 118), (1210, -215, 96), 0.45, 0.45), ('Bridge', (860, 330, -72), (1330, 560, -60), 0.5, 0.5), ('Bridge', (1210, -215, 215), (1330, 560, 205), 0.55, 0.55),
                               ('Bridge', (1850, -190, 60), (2330, -1130, 95), 0.8, 0.8), ('Bridge', (530, -405, -40), (700, -1080, -15), 0.42, 0.42),
                               ('Hoses', (530, -405, 330), (860, 330, 345), 0.5, 0.62), ('Hoses', (860, 330, 260), (1330, 560, 275), 0.55, 0.5), ('Hoses', (1210, -215, 330), (1850, -190, 350), 0.7, 0.5)):
    between(kind, (*front(*a[:2]), a[2]), (*front(*b[:2]), b[2]), wide, high)

# The tower that grows: columns, something between them, a plate on top, 50 m each. It reaches the layer in the end
u, steps = dice.uniform, []
for i in range(8):
    up, wide, deep = 100 * i, u(75, 125), u(75, 115)
    columns = [(-wide, -deep), (wide, -deep), (wide, deep), (-wide, deep), (u(-30, 30), u(-30, 30))]
    steps.append([(*q, up, u(22, 42), 26, 100.5) for q in columns if dice.random() < 0.85])
    steps.append([(u(-60, 60), u(-60, 60), up + 0.5, *dice.choice(((95, 70, 76), (150, 20, 90), (22, 135, 93), (120, 90, 40)))) for _ in range(dice.choice((1, 1, 2)))])
    steps.append([(u(-65, 65), u(-50, 50), up + 100, u(170, 300), u(170, 260), u(15, 34))])
x, y, z = GROWS
trunk(x, y, FOOT, z - 2, GROWS_K, ('A', 'C'), 3)
for px, py, _ in machines('Ahead_Tower', x, y, z, GROWS_K, unreal.Rotator(), 290, (38, 130, 222, 310), FOOT - z - 40, steps, (56.0, 24), 1.2, 90, 230):
    post(x + px, y + py, FOOT, OVER + 30, 9)
# The one that hangs gets thinner on its way down, its blocks come through the layer
steps = []
for i in range(9):
    on, w = 100 * i, 170 * (1.0 - 0.05 * i)
    steps.append([(u(-30, 30), u(-30, 30), on, w * u(0.7, 1.3), w * u(0.7, 1.3), 100.5)])
    steps.append([(cx * w * 0.8, cy * w * 0.8, on + u(0, 25), w * u(0.3, 0.7), w * u(0.3, 0.7), u(60, 190)) for cx, cy in ((-1, 0), (0, 1), (1, 0), (0, -1)) if dice.random() < 0.7])
x, y, z = HANGS
for px, py, _ in machines('Ahead_Tower_Down', x, y, z, HANGS_K, unreal.Rotator(roll=180), 390, (70, 190, 310), -150, steps, (64.0, 14), 1.5, 150, 270):
    post(x + px, y - py, FOOT, OVER + 30, 7)            # it stands on its head, so its y is turned around

# Lamps. Many small cold ones show how large the towers are, a few warm ones are where somebody could stand
for x, y, w, z, rows, columns in ((530, -405, 0.42, 66, 6, 4), (530, -405, 0.42, 214, 3, 5), (860, 330, 0.42, 28, 5, 4), (860, 330, 0.42, 186, 4, 3), (1210, -215, 0.55, 122, 5, 4), (1330, 560, 0.60, 62, 6, 4),
                                  (700, -1080, 0.6, 44, 5, 4), (240, 860, 0.45, 92, 5, 3), (1000, 1190, 0.62, 30, 5, 4)):
    (x, y), w = front(x, y), min(w, 0.42)
    far = math.hypot(x - 100, y)
    k = far / 1250                                      # the same size to the eye
    s, c = -y / far, (100 - x) / far                    # on the side that faces the first ride
    for i in range(rows):
        for j in range(columns):
            if dice.random() < 0.5:
                q = (j - (columns - 1) / 2) * 13 * (0.5 + w)
                ahead('SM_LightStrip', x + 118 * w * c - q * s, y + 118 * w * s + q * c, z + i * 17 * (0.5 + w), yaw=math.degrees(math.atan2(s, c)), scale=(60 * k, 1.4 * k * dice.choice((1, 1, 1.8)), 5.5 * k))
for x, y, z in ((700, -357, 117), (930, -293, 106), (1010, 403, -62), (1240, 25, 219), (1270, 330, 212), (480, -372, 24), (806, 306, 118), (1160, -180, 40), (1950, -390, 74)):
    x, y = front(x, y)
    k = max(0.5, math.hypot(x, y) / 1500)
    ahead('SM_LightStrip_Warm', x, y, z, scale=(30 * k, 1.8 * k, 14 * k))

# The wall of the arrival has no upper end either. Behind it is a second one of thinner towers, most of them reach the layer, and on it, between it and over it is what was added later. In meters
WALL_X = FACE / M
for x, y, z0, z1, w in ((452, -38, 70, OVER + 22, 0.15), (474, 27, 60, 318, 0.14), (447, -97, 60, 372, 0.17), (461, 76, 80, OVER + 22, 0.16), (441, 118, 70, 268, 0.12), (438, 4, 80, 214, 0.10), (497, -12, 60, OVER + 22, 0.13)):
    trunk(x, y, z0, z1, w, masses=4)
for x, y, z, w in ((437, -57, 176, 0.13), (418, 86, 204, 0.10), (412, -21, 106, 0.07), (474, 27, 314, 0.15), (447, -97, 366, 0.17)):
    big('Frame', x, y, z, yaw=dice.uniform(-12, 12), scale=(w, w, w * dice.uniform(0.9, 1.5)))
for y, z, out, s, long in ((-11.5, 97, 5, 0.42, 0.9), (13, 72, 7, 0.36, 0.8), (-42, 131, 8, 0.6, 0.8), (37, 92, 5, 0.5, 0.9), (-76, 88, 1, 0.7, 0.7), (69, 143, 8, 0.7, 1.0), (-24, 58, 6, 0.3, 0.8), (50, 60, 2, 0.4, 0.8)):
    ahead('SM_Chain_Front_Top', WALL_X - out, y, z, yaw=180, roll=180, scale=(s, s * dice.choice((1, -1)), s * long))         # masses that hang out of it, upside down
    ahead('SM_Block', WALL_X - out + 5 * s, y, z + 0.9, scale=(13.5 * s, 33 * s, 2.4))
    for side in (-1, 1):                                # and what holds them
        ahead('SM_Block', WALL_X - out + 1.5, y + side * 11 * s, z + 7, pitch=dice.uniform(28, 40), scale=(17 * s + 6, 0.8, 1.1))


def crane(x, y, z, high, boom, turn, down):
    """A mast, an arm with two ropes that hold it, and a load."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ahead('SM_Block', x, y, z + high / 2, yaw=turn, scale=(1.5, 1.4, high))
    ahead('SM_Block', x + c * boom * 0.33, y + s * boom * 0.33, z + 0.8 * high, yaw=turn, scale=(boom * 1.34, 1.0, 1.3))
    for a, b in ((0.0, 0.92), (0.0, -0.3)):
        far = math.hypot(boom * b, 0.2 * high)
        ahead('SM_Block', x + c * boom * b / 2, y + s * boom * b / 2, z + 0.9 * high, yaw=turn, pitch=math.degrees(math.atan2(-0.2 * high, boom * b)), scale=(far, 0.35, 0.35))
    ahead('SM_Block', x - c * boom * 0.28, y - s * boom * 0.28, z + 0.8 * high - 2, yaw=turn, scale=(4, 3, 3.4))
    ahead('SM_Block', x + c * boom * 0.8, y + s * boom * 0.8, z + 0.8 * high - down / 2, yaw=turn, scale=(0.35, 0.35, down))
    ahead('SM_Block', x + c * boom * 0.8, y + s * boom * 0.8, z + 0.8 * high - down, yaw=turn + 20, scale=(5, 3, 1.2))


feet = random.Random('feet')                            # nothing begins in the air: those beside the wall go on downwards, and everything goes deeper than one can see
for x, y, z0, w in ((452, -38, 70, 0.15), (474, 27, 60, 0.14), (447, -97, 60, 0.17), (461, 76, 80, 0.16), (441, 118, 70, 0.12), (497, -12, 60, 0.13)):
    n = math.ceil((z0 - FOOT) / (400 * w))
    for i in range(n):
        wide = w * feet.uniform(0.86, 1.1)
        big(f'Trunk_{feet.choice("ABC")}', x, y, FOOT + (z0 + 4 - FOOT) * i / n, yaw=90 * feet.randrange(4) + feet.uniform(-4, 4), scale=(wide, wide, (z0 + 4 - FOOT) / n / 400))
# SHADOWS: what one sees through the holes in the foot of the first tower, black in front of the glow. Ragged on top, like everything that was given up
for x, y, top, w in ((166, 112, -56, 0.085), (118, 136, -66, 0.12), (196, 176, -28, 0.10), (118, 63, -78, 0.070), (150, -128, -52, 0.10), (236, -150, -36, 0.12)):
    n = math.ceil((top - FOOT) / (400 * w))
    for i in range(n):
        wide = w * feet.uniform(0.84, 1.1)
        big(f'Trunk_{feet.choice("ABC")}', x + 6 * w * feet.uniform(-1, 1), y + 6 * w * feet.uniform(-1, 1), FOOT + (top - FOOT) * i / n, yaw=90 * feet.randrange(4) + feet.uniform(-6, 6), scale=(wide, wide, (top - FOOT) / n / 400))
    for i in range(7):
        dx, dy, high = w * feet.uniform(-85, 85), w * feet.uniform(-85, 85), feet.uniform(4, 26)
        big('Block', x + dx, y + dy, top + high / 2 - 3, pitch=feet.uniform(-5, 5), yaw=feet.uniform(0, 90), scale=(feet.uniform(0.7, 3.5), feet.uniform(0.7, 3.5), high + 6))
    big('Frame', x, y, top - 2, yaw=feet.uniform(0, 90), scale=0.1 * w / 0.1)


crane(409, 25, 84, 46, 34, 232, 21)
crane(413, -66, 176, 58, 44, 140, 34)
crane(420, 61, 118, 40, 30, 205, 12)
for a, b, wide, high in (((405, -14, 90), (530, -190, 262), 0.10, 0.16), ((408, 30, 74), (560, 210, 250), 0.10, 0.14), ((405, 47, 112), (446, -97, 292), 0.06, 0.2), ((411, -60, 160), (461, 76, 300), 0.06, 0.16)):
    between('Hoses', a, b, wide, high)
for x, y, w, long in ((408, -34, 0.05, 150), (404, 21, 0.045, 236), (425, -84, 0.06, 118), (417, 97, 0.06, 190)):       # from the layer down to between the towers
    big('Hanging', x, y, OVER + 8, yaw=dice.uniform(0, 360), scale=(w, w, long / 780))
for y, z, w, deep in ((-17.8, -90, 1.3, 190), (18.9, -70, 1.8, 150), (-38.6, -100, 2.2, 236), (36.4, -80, 1.2, 164), (73, -90, 2.4, 260), (-75, -90, 1.6, 150)):          # pipes over the joints between the columns
    for k in range(5):
        ahead('SM_Block', WALL_X - 1.6 - w / 2, y, z + deep * (k + 0.5) / 5, yaw=45, scale=(w, w, deep / 5))
        ahead('SM_Block', WALL_X - 1.0 - w / 2, y, z + deep * (k + 0.5) / 5 + dice.uniform(-6, 6), scale=(w + 2.6, 1.9 * w, 1.1))

def in_meters(q):
    return (q.translation.x / M, q.translation.y / M, q.translation.z / M) if isinstance(q, unreal.Transform) else (q[0] / M, q[1] / M, q[2] / M)


# Nothing stands behind the wall. What is left of the layer hangs out of it like a roof, and the window of `rise` looks out right below: that part is for place_rise.py
AHEAD_ROWS = {mesh: [q for q in rows if in_meters(q)[0] < WALL - 10] for mesh, rows in AHEAD_ROWS.items()}
WINDOW_Y, FREE = 39, 345                                # nothing that grew on the wall is higher than this below the window


def below_the_window(mesh, q):
    x, y, z = in_meters(q)
    if x < 240 or abs(y - WINDOW_Y) > 190 or not isinstance(q, unreal.Transform):
        return True
    if 'Trunk' in mesh and z < FREE - 60:               # shorter, the top is 400 m times its scale above its origin
        q.scale3d = unreal.Vector(q.scale3d.x, q.scale3d.y, min(q.scale3d.z, (FREE - z) / 400))
        return True
    return z < FREE - 30


AHEAD_ROWS = {mesh: [q for q in rows if below_the_window(mesh, q)] for mesh, rows in AHEAD_ROWS.items()}
o = strata.PLACES['chain']['at']
roof = []
for mesh, rows in AHEAD_ROWS.items():
    for q in rows if mesh.startswith('SM_Chain_Far_') else ():
        turn, (x, y, z) = q.rotation.rotator(), in_meters(q)
        if abs(y) < 900 and (z > OVER - 60 or abs(y - 33) > 150):
            roof.append((mesh.removeprefix('SM_Chain_Far_'), x + o[0], y + o[1], z + o[2], turn.yaw, turn.pitch, turn.roll, (q.scale3d.x, q.scale3d.y, q.scale3d.z)))
country.save('chain', dict(roof=roof))
for mesh, rows in AHEAD_ROWS.items():
    if not rows:
        continue
    a = p.spawn(unreal.StratumInstancedMesh, f'Ahead_{mesh.removeprefix("SM_")}', f'{p.tag}/Ahead')
    c = a.get_editor_property('instances')
    c.clear_instances()
    c.set_static_mesh(p.mesh(mesh))
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('cast_shadow', False)
    c.add_instances([q if isinstance(q, unreal.Transform) else unreal.Transform(location=[*q[:3]], rotation=unreal.Rotator(yaw=q[3]), scale=q[4]) for q in rows], False, False)
    a.tags = [*a.tags, AHEAD]
    p.scenery.remove(a)                                 # always loaded, shown and hidden by Area_ahead
    p.counts[mesh] = p.counts.get(mesh, 0) + len(rows)

for name, x, y, z, radii, color, more in (
        ('Light', 250, -900, 700, (240, 700, 200), (0.300, 0.313, 0.327), {}),                                  # above the hole
        ('Wall', 486, 10, 285, (84, 250, 230), (0.105, 0.116, 0.127), {}),                                      # what is behind the wall gets paler the higher it goes
        ('Beam', 300, -820, 210, (110, 240, 430), (0.200, 0.210, 0.220), dict(top=1.0, pitch=-12))):               # and what falls through it
    a = p.haze(f'Ahead_{name}', x * M, y * M, z * M, *(v * M for v in radii), color, **more)
    a.tags = [*a.tags, AHEAD]
    p.scenery.remove(a)

p.zone_box(unreal.StratumZone, 'Zone_Ahead', 'Zones', -26000 + 300, 42500, -9000, 9000, -11000, 14000).set_editor_property('zone_name', 'chain')          # `stacks` behind its first room, and `chain`
area = p.spawn(unreal.StratumLoadArea, 'Area_ahead', f'{p.tag}/Mechanisms')
p.put(area, far_tag=AHEAD)
p.link(area, zones=[L('Zone_Ahead')])

# --- Lamps ------------------------------------------------------------------------------------------------------------------------------------------------

p.post_lamp('Gang_Lamp', 1500, 60, 0, 180, 14, 1200)
p.ceiling_lamp('House_Lamp_1', 1470, -600, 200, 0, 9, 1100)
p.ceiling_lamp('House_Lamp_2', 2200, -400, 200, 90, 11, 1100)                    # beside the wheel
p.post_lamp('Platform_Lamp_1', 3010, 330, 0, 0, 16, 1500)
p.post_lamp('Platform_Lamp_2', 3560, -700, 0, 90, 14, 1300)
p.post_lamp('Dock_Lamp_1', CX - 2050, -560, D1, 180, 16, 1500)
for n, (angle, z, power) in enumerate(((157.5, D1, 13), (127.5, D1 - 300, 14), (100.5, D1 - 600, 13), (71.6, D1 - 900, 12), (42.4, ACROSS, 16),
                                       (212.4, ACROSS, 15), (243.4, ACROSS + 300, 13), (274, ACROSS + 600, 14), (290.5, ACROSS + 1200, 14), (331.3, ACROSS + 1512, 14))):
    p.post_lamp(f'Ring_Lamp_{n + 1}', *at(angle, 3346), z, angle + 180, power, 1300)
x, y = CX + along[0] * 215 + beside[0] * 165, along[1] * 215 + beside[1] * 165
p.post_lamp('Hub_Lamp', x, y, ACROSS, BRIDGE + 180, 13, 1100)
p.post_lamp('Dock_Lamp_2', CX + 2050, 560, D2, 0, 16, 1500)
p.post_lamp('Arrival_Lamp', 39900, 690, EXIT_Z, -90, 16, 1500)
p.ceiling_lamp('Hall_Lamp_1', 41232, 20, EXIT_Z + 300, 0, 13, 1300, 180, gap=84, color=(255, 233, 204))        # over the counter
p.wall_lamp('Hall_Lamp_2', 41680, -520, EXIT_Z + 318, 180, 5, 700, 90, color=(255, 233, 204))
p.wall_lamp('Exit_Lamp', 42480, -300, EXIT_Z + 230, 180, 12, 1200)

# --- Spheres, zones, mist, sound ------------------------------------------------------------------------------------------------------------------------------

p.sphere('Sphere_Chain', 1770, HY0, 0, 90, view=8, later=[(L('Crank_Car'), 8)])
x, y = at(BRIDGE - 2.9, 3338)
p.turned('Ring/Pillar', *at(BRIDGE - 2.9, 3352), ACROSS + 330, 60, 210, 340, BRIDGE)
x, y = at(BRIDGE - 2.9, 3322.5)
p.sphere('Sphere_Hollow', x, y, ACROSS, BRIDGE + 180, view=BRIDGE + 172, stand=40, side=-110)      # the ledge ends 110 cm in front of it: beside it, at the bridge

p.here(-60, EXIT_X + 60, -6100, 6100, -8200, 9000, 'chain')
# The light of this place comes from below: something burns in the mouth under the second ride. The weak light without shadows that every mood has comes from there, so it lights undersides
# and what is turned to the fire, and the mist glows in its direction. On the first ride that is ahead: the tower and everything else stands black in front of it. Over the mouth it is right
# below, and after that behind the player, where the wall of the arrival gets it. It is as thin as in `dawn` and `mist` further up, or everything of 4b beyond 700 m would be gone, and dark there.
# The second layer is what lies on the ground: nobody sees where a tower ends
YELLOW = (255, 217, 122)                                # dirty, a little green in it. Not the sand of `blinds` and not the rust of `weights`
AIR = dict(fog_density=0.0058, fog_height_falloff=0.0052, fog_color=(0.026, 0.0275, 0.0265), fog_z=-3000,
           second_fog_density=0.036, second_fog_height_falloff=0.085, second_fog_height_offset=-24000.0, ambient_color=(208, 214, 206), sun_color=YELLOW)
GLOW = lambda k: (0.66 * k, 0.51 * k, 0.125 * k)
FAR_SIDE = (-6100, 6100, -8200, 9000)
p.mood('Before', -5900, -60, -9000, 9000, -3500, 6000, priority=3, blend=8.0, ambient_intensity=0.18, sun_intensity=0.40, sun_pitch=20.0, sun_yaw=180.0, fog_glow=GLOW(0.45),
       **{**AIR, 'fog_color': (0.062, 0.071, 0.070), 'ambient_color': (200, 214, 214)})                   # the hanging stair at the end of `stacks`: a first hint
p.mood('Station', -60, CAR_1 + 100, *FAR_SIDE, blend=6.0, priority=1, ambient_intensity=0.25, sun_intensity=0.50, sun_pitch=30.0, sun_yaw=180.0, fog_glow=GLOW(0.75), **{**AIR, 'fog_color': (0.036, 0.039, 0.038)})
p.mood('All', -60, EXIT_X + 60, *FAR_SIDE, blend=7.0, ambient_intensity=0.10, sun_intensity=0.60, sun_pitch=34.0, sun_yaw=180.0, fog_glow=GLOW(1.0), **AIR)
p.mood('Tower', CX - 3400, CX + 3400, -3500, 3500, -8000, 7600, priority=2, blend=4.0, ambient_intensity=0.150, sun_intensity=0.42, sun_pitch=80.0, sun_yaw=180.0, fog_glow=GLOW(0.16), **AIR)
p.mood('Dock_1', CX - 2650, CX - 2500, -900, 900, D1 - 40, D1 + 400, blend=3.0, priority=3, ambient_intensity=0.17, sun_intensity=0.60, sun_pitch=34.0, sun_yaw=180.0, fog_glow=GLOW(1.0), **AIR)     # from here one looks back
p.mood('Dock_2', CX + 2350, CX + 3400, -900, 900, D2 - 40, D2 + 400, blend=4.0, priority=3, ambient_intensity=0.17, sun_intensity=0.90, sun_pitch=62.0, sun_yaw=0.0, fog_glow=GLOW(0.5), **AIR)
p.mood('Second', CX + 3400, MX - 2600, *FAR_SIDE, blend=6.0, priority=1, ambient_intensity=0.10, sun_intensity=0.90, sun_pitch=62.0, sun_yaw=0.0, fog_glow=GLOW(0.7), **AIR)     # the wall it goes to is lit from between
p.mood('Over', MX - 2600, MX + 2200, *FAR_SIDE, blend=8.0, priority=1, ambient_intensity=0.09, sun_intensity=0.60, sun_pitch=84.0, sun_yaw=180.0, fog_glow=GLOW(1.1), **AIR)
p.mood('After', MX + 2200, EXIT_X + 60, *FAR_SIDE, blend=8.0, priority=1, ambient_intensity=0.09, sun_intensity=0.65, sun_pitch=25.0, sun_yaw=0.0, fog_glow=GLOW(1.5), **AIR)
p.mood('Arrival', CAR_4 + 250, FACE + 90, *FAR_SIDE, blend=4.0, priority=2, ambient_intensity=0.22, sun_intensity=0.60, sun_pitch=25.0, sun_yaw=0.0, fog_glow=GLOW(1.5), **AIR)
p.mood('House', HX0, HX1, HY0, HY1, -20, HTOP + 20, priority=2, blend=1.5, ambient_intensity=0.06, sun_intensity=0.03, fog_density=0.006, fog_z=-3000)
p.mood('Hall', FACE + 90, EXIT_X, -800, 600, EXIT_Z - 40, EXIT_Z + 460, priority=3, blend=2.0, ambient_intensity=0.06, sun_intensity=0.03, fog_density=0.006, fog_z=-3000)

p.haze('Sea', 26000, 0, -14800, 76000, 80000, 7000, (0.092, 0.075, 0.030))                # what the cars go over. Everything that stands in it fades towards its feet
p.haze('Back', -47000, -9000, 1500, 31000, 52000, 13000, (0.062, 0.072, 0.078))                   # and behind the mountain it is still the cold morning of `dawn`
p.haze('Tower_Low', CX, 0, -6900, 3300, 3300, 4800, (0.300, 0.228, 0.058))                # inside of the first tower: the nearer to its foot, the less one can tell wall from hole
p.haze('Tower_Air', CX, 0, 3700, 1750, 1750, 3100, (0.060, 0.057, 0.041), noise=0.4, size=3.0)          # between the near wall and the far one, or both are equally dark. Haze is gone for who stands in it: this one is above the bridge and 6 m away from the ledges
p.haze('Mouth_Low', MX, 0, -4600, 3300, 3300, 3100, (0.300, 0.230, 0.060), noise=0.5, size=5.0)
p.haze('Mouth_Fire', MX, 0, -11500, 3000, 3000, 4600, (1.900, 1.300, 0.280), noise=0.7, size=3.0)           # the source of all of it
p.lamp('Chain_Tower_Fire', CX + 900, -900, -2300, 210, 7600, color=YELLOW, strip=0)          # the glow from below, out of the middle: what is near to it is bright, and a surface does not have one tone from end to end
for i, reach in enumerate((-760, 620)):          # work lamps on rods below what the weights hang from, so its underside is bright in two places and dark between them
    x, y = CX + reach * math.cos(math.radians(BRIDGE + 90)) + 90 * math.cos(math.radians(BRIDGE)), reach * math.sin(math.radians(BRIDGE + 90)) + 90 * math.sin(math.radians(BRIDGE))
    c, q = math.cos(math.radians(BRIDGE + 90)), math.sin(math.radians(BRIDGE + 90))
    p.lamp(f'Chain_Heart_{i}', x, y, HOUSE_Z - 210, (70, 45)[i], 2400, yaw=BRIDGE, strip=220)
    p.housing((x, y, HOUSE_Z - 210 + 25 + 9.5), (0, 0, -1), (c, q, 0), BRIDGE, 220, 0.5, 0, 0.0, -90.0, tray=False)
    for t in (-86, 86):
        p.turned('Heart', x + c * t, y + q * t, HOUSE_Z + 3, 3, 3, 184, BRIDGE, collide=False)
p.lamp('Chain_Mouth_Light', MX, 0, -7600, 3000, 19000, color=YELLOW, strip=0)            # without shadows: the inside of the mouth, and the lower part of the wall the cars go to

p.sound('Chain_Wind_1', 'Wind_Open_Loop', 9000, 0, 1000, 0.25, 20000, 0.75)
p.sound('Chain_House', 'Hum_Loop', WX, WY, 200, 0.4, 1500, 0.7)
p.sound('Chain_Tower', 'Wind_Loop', CX, 0, 1500, 0.45, 8000, 0.6)
p.sound('Chain_Tower_Low', 'Mist_Loop', CX, 0, -2500, 0.5, 8000, 0.8)
p.sound('Chain_Chimes_Sound', 'Chimes_Loop', *at(BALCONY, 3800), BZ + 150, 0.4, 2400)          # single tones reach the ledge inside, before one sees where they come from
p.sound('Chain_Wind_2', 'Wind_Open_Loop', 33000, 0, 3000, 0.25, 20000, 0.9)
# What the cars pass: the old one that hangs from its cable, and the open mouth below the second ride
p.sound('Chain_Old_Car', 'Chains_Loop', *old, 1.0, 6000, 0.7)
p.sound('Chain_Mouth', 'Wind_Loop', MX, 0, 400, 0.6, 4500, 0.55)
p.sound('Chain_Fire', 'Fire_Loop', MX, 0, -1500, 1.0, 16000)                       # what burns down there, as it comes out of the mouth

Q = 3700
ring = lambda angle, z: (*at(angle, RUN), z)
for name, x0, x1, y0, y1, z1, back, yaw in (
        ('Gangway', -50, 1560, -3000, 3000, -200, (900, 0, 0), 0), ('Station', 1560, CAR_1 - 210, -3000, 3000, -200, (3700, 0, 0), 0),
        ('Ride_1', CAR_1 - 210, CX - Q, -6000, 6000, -900, (3700, 0, 0), 0),
        ('Down_1', CX - Q, CX, 0, Q, -760, ring(127.5, D1 - 300), 38), ('Down_2', CX, CX + Q, 0, Q, -760, ring(BRIDGE + 3, ACROSS), BRIDGE + 180),
        ('Up_1', CX - Q, CX, -Q, 0, -760, ring(217.5, ACROSS), 308), ('Up_2', CX, CX + 1000, -Q, 0, -760, ring(277.5, ACROSS + 600), 8),
        ('Up_3', CX + 1000, CX + Q, -Q, 0, -760, ring(292.5, ACROSS + 1200), 22),
        ('Ride_2', CX + Q, CAR_4 + 210, -6000, 6000, 700, (CX + 2300, 0, D2), 0), ('Arrival', CAR_4 + 210, EXIT_X, -3000, 3000, EXIT_Z - 300, (39700, 0, EXIT_Z), 0)):
    p.fall_zone(f'Fall_Chain_{name}', x0, x1, y0, y1, -8100, z1, back, yaw)

p.ending('Ending_5', EDGE_4 + 150, FACE - 40, -740, 740, EXIT_Z - 40, EXIT_Z + 400, 'Behind this wall it is brighter.', delay=14.0)

p.reflection('Chain_Station', 3300, 0, 250, 1800)
p.reflection('Chain_House', 2000, -640, 200, 900)
p.reflection('Chain_Tower', CX, 0, 700, 4200)
p.reflection('Chain_Arrival', 39600, 0, EXIT_Z + 260, 1800)
p.reflection('Chain_Hall', 41050, -100, EXIT_Z + 200, 900)

# --- Route ------------------------------------------------------------------------------------------------------------------------------------------------------------

go = p.go


def walk(*points):
    for q in points:
        go('walk', *q)


def corner(angle, z):
    return (*at(angle, RUN / math.cos(kit.HALF)), z)


walk((60, 0, 0))
go('shot', '01_Exit', 0, 1)
walk((1250, 0, 0))
go('shot', '02_Car', 8, 0)
walk((1430, 0, 0), (1430, -480, 0), (1770, -640, 0))
go('expect', 'Sphere_Chain')
walk((1900, -425, 0))
go('shot', '03_House', -24, 4)
walk( (2660, -425, 0), (2720, -640, 0), (3000, -640, 0), (3600, -300, 0), (3940, 0, 0))
go('shot', '04_Platform', 0, 5)
go('crank', 'Crank_Car')
walk((3930, 330, 0), (CAR_1, 330, 0))
go('sleep', 9.0)
go('shot', '05_Leaving', 0, 0)
go('sleep', 14.0)
go('shot', '06_Old', 48, -9)
go('sleep', 5.0)
go('shot', '07_OtherCar', -14, 0)
go('sleep', 12.0)
go('shot', '08_Arriving', 0, 12)
go('carrier', 'Chain_Car_1A', CAR_2, SIDE, D1)
walk((CX - 2380, 330, D1))
go('shot', '09_Tower', 8, 14)
walk((CX - 2380, 0, D1), (CX - 2530, 0, D1))
go('shot', '10_LookingBack', 178, 4)
walk((CX - 2470, 630, D1), (CX - 2900, 640, D1), corner(165, D1), corner(150, D1))
go('shot', '11_Weights', -18, 6)
walk(corner(135, D1 - 300), corner(120, D1 - 300), corner(105, D1 - 600))
a, b = (lambda half: at(97.5 - math.degrees(math.atan(half * math.tan(kit.HALF))), RUN / math.cos(math.atan(half * math.tan(kit.HALF)))))(-(kit.GAP[1] + 0.05)), None
b = at(97.5 - math.degrees(math.atan(0.5 * math.tan(kit.HALF))), RUN / math.cos(math.atan(0.5 * math.tan(kit.HALF))))
go('jump', *a, *b, D1 - 600)
walk(corner(90, D1 - 600), corner(75, BZ), ring(67.5, BZ), (*at(67.5, 3560), BZ), (*at(66, 3700), BZ))
go('shot', '12_Balcony', 164, 6)
walk((*at(67.5, 3560), BZ), ring(67.5, BZ), corner(60, BZ), corner(45, ACROSS), ring(BRIDGE, ACROSS))
go('expect', 'Sphere_Hollow')
go('shot', '13_Across', BRIDGE + 180, 8)
walk((*at(BRIDGE, 1500), ACROSS), (*at(BRIDGE, 60), ACROSS))
go('shot', '14_Between', BRIDGE + 128, 30)
walk((*at(BRIDGE + 180, 1100), ACROSS), (CX - along[0] * 1200 + beside[0] * 50, -along[1] * 1200 + beside[1] * 50, ACROSS))
go('shot', '15_Down', BRIDGE + 70, -48)
walk((*at(BRIDGE + 180, 1500), ACROSS), ring(BRIDGE + 180, ACROSS), corner(225, ACROSS), corner(240, ACROSS + 300))
half = -(kit.GAP[0] * -1 + 0.05)
a = at(247.5 + math.degrees(math.atan(half * math.tan(kit.HALF))), RUN / math.cos(math.atan(half * math.tan(kit.HALF))))
b = at(247.5 + math.degrees(math.atan(0.5 * math.tan(kit.HALF))), RUN / math.cos(math.atan(0.5 * math.tan(kit.HALF))))
go('jump', *a, *b, ACROSS + 300)
walk(corner(255, ACROSS + 300), corner(270, ACROSS + 600), ring(277.5, ACROSS + 600))
go('shot', '16_FromTheOtherSide', 118, 10)
t = math.radians(285)
walk((LADDER[0] + 100 * math.sin(t), LADDER[1] - 100 * math.cos(t), ACROSS + 600))
go('climb', *LADDER, ACROSS + 600, ACROSS + 1200, 285 - 90)
walk((LADDER[0] - 170 * math.sin(t), LADDER[1] + 170 * math.cos(t), ACROSS + 1200), ring(292.5, ACROSS + 1200), (*stands, ACROSS + 1200))
go('shot', '16b_Gap', 45, 14)
for i in range(4):                                          # as somebody who has understood it: once in every swing
    go('use', 'Chain_Pull')
    go('sleep', 1.5)
    if i == 0:
        go('shot', '16c_Weight', LOOK, 4)
    go('sleep', 8.4)
for i in range(6):                                          # and as somebody who just pulls
    go('use', 'Chain_Pull')
    go('sleep', 2.0)
go('wait', 'Chain_Latch', 1)
go('sleep', 3.0)
go('shot', '16d_Bridge', 45, 4)
walk((near[0] - ux * 60, near[1] - uy * 60, ACROSS + 1200))
walk((*hinge[:2], ACROSS + 1500), corner(345, D2), (CX + 2900, -640, D2), (CX + 2470, -630, D2), (CX + 2400, -330, D2), (CX + 2440, 0, D2))
go('shot', '17_SecondCar', 0, 4)
go('use', 'Lever_Car')
walk((CX + 2430, 330, D2), (CAR_3 + 140, 330, D2))
go('sleep', 20.0)
go('shot', '18_Wall', 0, 4)
go('sleep', 8.0)
go('shot', '18_Mouth', -10, -44)
go('sleep', 14.0)
go('shot', '19_LastLookBack', 180, 2)
go('carrier', 'Chain_Car_2A', CAR_4, SIDE, EXIT_Z)
walk((39300, 330, EXIT_Z), (39700, 0, EXIT_Z))
go('shot', '20_AllOfTheWay', 176, 2)
walk((40350, 0, EXIT_Z), (40900, -100, EXIT_Z))
go('shot', '21_Hall', 6, 0)
walk((41500, -520, EXIT_Z), (42150, -520, EXIT_Z), (42300, 0, EXIT_Z), (42850, 0, EXIT_Z))
go('wait', 'Chain_Door', 1)
walk((EXIT_X + 60, 0, EXIT_Z))

p.bench('540_Chain_Platform', 3940, 0, 165, 0, 5)
p.bench('541_Chain_Ride', 11500, 330, -60, 0, 4)
p.bench('542_Chain_Tower', CX - 2380, 330, D1 + 165, 8, 14)
p.bench('543_Chain_Between', *at(BRIDGE, 60), ACROSS + 165, BRIDGE + 90, 24)
p.bench('544_Chain_Back', 39700, 0, EXIT_Z + 165, 176, 2)
p.bench('545_Chain_Ahead', 8523, 330, -144, -40, 6)            # the hole in the layer, the tower that grows, all of 4b

# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Chain_Stream', 4, ((8000, -5500, -2500), (11500, -4500, 500), (15000, -5500, 3300), (20000, -8500, 6000)), color=(0.048, 0.053, 0.057))
# And one that comes up out of the mouth when Lever_Car is pulled
p.stream('Chain_Stream_Mouth', 4, ((32000, -1800, -3000), (30600, -2600, 500), (31500, -3600, 3800), (35500, -3000, 8000)), power=1.4, color=(0.052, 0.050, 0.048), after='Chain_Stream_Comes', time=14)

RESULT = p.finish()
RESULT['ride'] = round(RIDE_TIME, 1)


def paint():
    """The hall with the luggage has other walls than the house at the start. surface_lib.py leaves this material, because it is none of its own."""
    found = [a for a in p.actors.get_all_level_actors() if a.get_class().get_name() == 'StratumInstancedMesh' and a.actor_has_tag(p.tag) and str(a.get_actor_label()).startswith('Arrival_Hall_SM_Block')]
    for a in found:
        part = a.get_editor_property('instances')
        a.modify(True)
        part.modify(True)
        part.set_material(0, kit.existing('M_Chain_Plaster'))
    for a in p.actors.get_all_level_actors():           # and what continues the mountain is made of the same as the mountain
        if a.get_class().get_name() == 'StratumInstancedMesh' and a.actor_has_tag(p.tag) and str(a.get_actor_label()).startswith('Slope_'):
            part = a.get_editor_property('instances')
            a.modify(True)
            part.modify(True)
            part.set_material(0, kit.existing('M_Stacks_Slate'))
    p.levels.save_current_level()
    unreal.EditorAssetLibrary.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
    return len(found)


RESULT['painted'] = paint()
