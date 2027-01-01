"""Stratum 2, the line: a yard with three rows of wagons that have to be pushed until they are a way, a dark station that wakes up, 9.5 km by train, and the round
vault where water drips. Units are cm, +X leads in, the entrance is on a balcony above the yard. Needs build_kit_line.py, build_kit_maglev.py, build_kit_things.py and
build_kit_pipes.py (rings on the water).

      0  balcony, Sphere_Yard, a small model of the yard        -600  yard, station, train. Below the platforms it is 18 m deep
  y -3050 to -9600  the open side of the yard, only to look at: tracks into haze
  x 1170 to 2970  the three rows, along Y                       x 4060 to 9280  station, the train stands at (8180, 3700)
  x 4360 to 8200  shed behind the station: below a hanging wagon, up, back along a gallery (-100), down into the station
  9505 m  the second cabin (300), the vault (0), Sphere_Line, the exit at 9530 m

The yard: slot 0 to 5 along -Y, 9 m each. Pushed, a row stands one slot further. Wagon n is in slot n or n + 1. Between the rows lie platforms with gaps of 5 m, nobody jumps
that. Four levers, and hardly a way has to be walked twice:
  2  the second row, and the crane above comes along. From there one gets to 3
  3  the third row goes out of the hall and pushes against a wagon that leans over the depth
  1  the first row, with a garden in it. In the third one somebody's home opens, from there one walks along inside of the row
  4  on board, at the open end of the third row, opened by 1 and 3 together. The row rolls back with the player, the wagon in front of it loses its hold and pulls a whole train down.
     Then the door to the other side opens, and the drawbridge in front of the way out comes down
Each of them once, and no way that was open is lost to where one stands. Lever 3 needs lever 2, all else can be done in any order. yard_check() below goes through everything that can
happen and proves that nobody can get stuck, also not somebody who rides along on a row.

The train stands still during the ride and the world passes it (StratumMaglev.h). What it passes has to be scenery of its two stations: the hall of the works belongs to
station A, the bridge to station B. So the ride shows 2.6 km, the change to the cabin at the real place happens in the dark between them.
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
import build_kit_line as kit
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
from build_kit_line import kit as train_kit
from map_lib import quiet
from place_lib import ACT, COLD, L

# --- Numbers to tune ------------------------------------------------------------------------------------

F = -600                                    # floor of the yard and of the station
FIRST = 1900                                # y of slot 0
ROWS = (1320, 2070, 2820)                   # x of the three rows
LANES = ((620, 1170), (1470, 1920), (2220, 2670), (2970, 3520))     # platforms in front of, between and behind them
AIR = 5                                     # between a wagon and a platform
REACH = 200                                 # how far a platform goes beyond the middle of its last slot. 900 - 2 * 200 = gaps of 5 m
# Which slots are one platform, for each lane. The first is the way in, the way out is slot 0 behind the third row
ISLANDS = (((0, 1, 2, 3, 4, 5),), ((0, 1), (2, 3), (4, 5)), ((2, 3), (4,), (5,)), ((0,), (1, 2, 3, 4, 5)))
LEVERS = ((1, 0), (2, 4), (2, 5))           # lane and slot of the lever for each row
LEVER_AT = ((1695, 1690, 90), (2430, -1560, 0), (2445, -2690, 90))      # x, y, direction out of its stand. Nobody at a lever stands closer than 1 m to a row
START, WAY_OUT = 4, 0                       # slots
PUSH, SOFT, WARN = 140, 45, 3.0             # cm/s and cm/s²: 9 m take 9.5 s. Seconds of warning light before
OUTSIDE = -4100                             # how far out one can get in the last wagon of the third row (y)

FALLING = 6                                 # wagons that go down with the last push. The first one stands where wagon 6 of the third row would be
LEAN = (12, 7)                              # degrees: how it leans at the beginning, and how much farther once the row has pushed against it
TIPS = (0.3, 1.9, 3.4, 4.7, 5.9, 7.0)       # s after the row begins to roll back: when each of them tips over
LETS_GO = 1.4                               # s later it falls

TRAIN = (8180, 3700, F)                     # everything that doesn't move stays below y 3280, there the tunnel passes
EXIT = 953000                               # end of this place, see strata.py
TRAIN_B = (EXIT - kit.EXIT, -kit.VAULT_Y, -kit.VAULT_LOW)       # so that the vault lies around y = 0 with its floor at 0
TUNNEL_PIECES = 9                           # of 120 m
FAST = 5                                    # the ones in the middle: rings, lamps and openings pass, all pieces look the same. They stand for the 7.4 km that the 9.9 km between both stations have more than LENGTH
SPEED, ACCELERATION, SOFT_TIME = 2500.0, 52.0, 9.0      # it brakes over 710 m, so it needs 35 s for the bridge: 24 until the tower, 11 after it. The push comes and goes over 9 s: with 4 s the
                                                        # first guest found the ride a bit uncomfortable in the headset. All of it takes 160 s instead of 155, what passes is as fast as before
CABIN_LIGHT = 2.6
CANDLE = (236, 240, 255)
TEAL = (128, 208, 214)
PALE_TEAL = (204, 236, 234)                      # the light of the next stratum, first seen in the vault
DAY = (232, 244, 222)                       # what the plants live on
SUN = (255, 226, 176)                       # the garden: as warm as nothing else here
HAZE = (0.0070, 0.0095, 0.0130)             # pale air in the yard, the wagons stand dark in front of it

MOVABLE = unreal.ComponentMobility.MOVABLE
HX, HY0, HY1 = 3520, -3050, 2350            # the yard inside: x from 100
PIT, TOP = -2400, 600
SLOT, HIGH = (1000, 3000), 2800             # above the rows the ceiling is open (x from, to) up to HIGH
END, WIDE = -9600, 6000                     # towards -Y the hall has no wall: the tracks run on, and more of them lie beside. It ends in haze


def slot(k):
    return FIRST - kit.PITCH * k


def island(lane, slots):
    """y0, y1 of a platform"""
    return slot(slots[-1]) - REACH, slot(slots[0]) + REACH


# --- The proof --------------------------------------------------------------------------------------------

def yard_check():
    """Goes through everything the yard can be: positions of the rows, which of the levers 1 and 3 were used, whether the last push was made, and where one is. Walking works in both
    directions, but riding along and falling do not. So for each state that can be reached in any way it is checked that the way out can be reached from there on foot.
    Returns (mistakes, pulls on foot, pulls with riding)."""
    of = [{k: (lane, i) for i, slots in enumerate(found) for k in slots} for lane, found in enumerate(ISLANDS)]
    home, goal, levers = of[0][START], of[3][WAY_OUT], [of[lane][k] for lane, k in LEVERS]
    mistakes = [f'yard: wagon {j} of row {r + 1} opens to nothing' for r in range(3) for j in kit.OPEN[r] for q in (0, 1) if j + q not in of[r] or j + q not in of[r + 1]]

    def doors(state):
        """Pairs of places with an open way between them."""
        rows, used, pushed = state
        out = rows >> 2 & 1
        ways = [(of[r][j + (rows >> r & 1)], of[r + 1][j + (rows >> r & 1)]) for r in (0, 1) for j in kit.OPEN[r]]
        ways.append((of[2][4 + out], 'porch'))
        if used & 1:
            ways += [(of[2][2 + out], 'rooms'), ('rooms', 'porch')]
        if used == 3:
            ways.append(('porch', 'end'))
        if pushed:
            ways += [('porch', of[3][4 + out]), (of[3][1], goal)]
        return ways

    def walk(state, at):
        """Everything that can be reached on foot"""
        found, now = {at}, [at]
        while now:
            here = now.pop()
            for way in doors(state):
                if here in way:
                    now += {*way} - found
                    found |= {*way}
        return found

    def pulls(state, area):
        """Every lever in this area that can still be used: (row, state after it)"""
        rows, used, pushed = state
        return [(r, (rows | 1 << r, used | (1, 0, 2)[r], pushed)) for r in range(3) if levers[r] in area and not rows >> r & 1 and not (r == 2 and pushed)] + (
            [(2, (rows & 3, used, True))] if 'end' in area and not pushed else [])

    def reach(first, ride, fall):
        """Fewest pulls to each (state, place). `ride`: from where one can be before a row moves one may step into it, and get off where it stops."""
        found, rows = {}, [[(first, home)]]
        while rows:
            later = []
            for state, at in rows.pop(0):
                if (state, at) in found:
                    continue
                count = found.get('pulls', 0)
                area = walk(state, at) | (walk(state, home) if fall else set())
                for q in area:
                    found[(state, q)] = count
                for r, after in pulls(state, area):
                    ends = {levers[r] if not after[2] else 'end'}
                    if ride:
                        ends |= area
                        for j in kit.OPEN[r]:
                            sides = [{of[r][j + (s[0] >> r & 1)], of[r + 1][j + (s[0] >> r & 1)]} if r < 2 else {of[2][j + (s[0] >> 2 & 1)]} for s in (state, after)]
                            if sides[0] & area:
                                ends |= sides[1]
                    later += [(after, end) for end in ends]
            if later:
                found['pulls'] = found.get('pulls', 0) + 1
                rows.append(later)
        found.pop('pulls', None)
        return found

    def can_leave(state, at, seen):
        """On foot, with the levers that are left"""
        area = walk(state, at)
        if goal in area:
            return True
        return any(after not in seen and can_leave(after, levers[r] if not after[2] else 'end', seen | {after}) for r, after in pulls(state, area))

    first = 0, 0, False
    foot, ride = reach(first, False, False), reach(first, True, False)
    for state, at in reach(first, True, True):
        if not can_leave(state, at, frozenset()):
            mistakes.append(f'yard: stuck in {state} at {at}')
    fewest = [min((n for (_, at), n in found.items() if at == goal), default=None) for found in (foot, ride)]
    if None in fewest:
        mistakes.append('yard: no way through')
    return mistakes, *fewest


p = place_lib.Place('line')
found, FOOT, RIDING = yard_check()
p.problems += found


def stay(a):
    """Always loaded, unlike other scenery: it belongs to a train whose player is 9 km away from the rest of the place."""
    if a in p.scenery:
        p.scenery.remove(a)
    return a


def pierced(group, x0, x1, y0, y1, z0, z1, holes, along):
    """A wall with openings (from, to, low, high) along 'x' or 'y'."""
    def piece(a, b, low, high):
        if b - a > 0.5 and high - low > 0.5:
            p.block(group, *((a, b, y0, y1) if along == 'x' else (x0, x1, a, b)), low, high)

    at, end = (x0, x1) if along == 'x' else (y0, y1)
    for a, b, low, high in sorted(holes):
        piece(at, a, z0, z1)
        piece(a, b, z0, low)
        piece(a, b, high, z1)
        at = b
    piece(at, end, z0, z1)


def panels(group, side, plane, u0, u1, z0, z1, n):
    """Relief on a wall that has none, `n` pieces beside each other. `side`: the way out of the wall. `plane`: 3 cm in front of it, its recesses would flicker otherwise."""
    wide = (u1 - u0) / n
    yaw = {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    for i in range(n):
        u = u0 + wide * (i + 0.5)
        x, y = (plane, u) if side[1] == 'x' else (u, plane)
        p.add(group, rp.wall_name('iron', i, 0, solid=True), x, y, z0, yaw=yaw, scale=(1, (wide - 1) / 1000, (z1 - z0) / 1000), collide=True)


# --- 1. The yard ----------------------------------------------------------------------------------------------

p.block('Yard/Shell', 0, SLOT[0], HY0 - 100, HY1 + 100, TOP, TOP + 100)
p.block('Yard/Shell', SLOT[1], HX + 100, HY0 - 100, HY1 + 100, TOP, TOP + 100)
p.block('Yard/Upper', SLOT[0] - 100, SLOT[0], HY0 - 100, HY1 + 100, TOP + 99, HIGH)
p.block('Yard/Upper', SLOT[1], SLOT[1] + 100, HY0 - 100, HY1 + 100, TOP + 99, HIGH)
p.block('Yard/Upper', SLOT[0] - 1, SLOT[1] + 1, HY1, HY1 + 100, TOP - 1, HIGH)
p.block('Yard/Upper', SLOT[0] - 100, SLOT[1] + 100, HY0 - 100, HY1 + 100, HIGH, HIGH + 100)
# The open side
p.block('Yard/Far', 100, 1160, HY0 - 100, HY0, PIT, TOP)
p.block('Yard/Far', 0, SLOT[0] - 99, HY0 - 100, HY0, TOP + 100, HIGH)
p.block('Yard/Far', SLOT[1] + 99, WIDE, HY0 - 100, HY0, TOP + 100, HIGH)
p.block('Yard/Far', HX + 100, WIDE, HY0 - 100, HY0, PIT, TOP + 100)
p.block('Yard/Far', SLOT[1], HX + 1, HY0 - 99, HY0 - 1, TOP - 90, TOP + 1)
p.block('Yard/Far', 0, WIDE + 100, END, HY0 - 100, HIGH, HIGH + 100)
p.block('Yard/Far', 0, WIDE + 100, END, HY0 - 100, PIT - 100, PIT)
p.block('Yard/Far', 0, 100, END, HY0 - 100, PIT, HIGH)
p.block('Yard/Far', WIDE, WIDE + 100, END, HY0 - 100, PIT, HIGH)
p.block('Yard/Far', 0, WIDE + 100, END - 100, END, PIT - 100, HIGH + 100)
panels('Yard/Upper', '+x', SLOT[0] + 3, HY0, HY1, TOP + 140, HIGH - 60, 3)
panels('Yard/Upper', '-x', SLOT[1] - 3, HY0, HY1, TOP + 140, HIGH - 60, 3)
pierced('Yard/Shell', 0, 100, HY0 - 100, HY1 + 100, PIT, TOP, [(-120, 120, 0, 290)], 'y')
pierced('Yard/Shell', HX, HX + 100, HY0 - 100, HY1 + 100, PIT, TOP, [(slot(WAY_OUT) - 120, slot(WAY_OUT) + 120, F, F + 290)], 'y')
TUBE = 158                                  # half width of the openings through which the rows leave the hall
holes = [(x - TUBE, x + TUBE, F + kit.SILL - 14, F + 312) for x in ROWS]
NICHE = HY1 + 890                           # how far the rows go into the wall. On the other side they roll out into the open
pierced('Yard/Shell', 100, HX, HY1, HY1 + 100, PIT, TOP, holes, 'x')
for x in ROWS:
    a, b = HY1 + 99, NICHE
    for side in (-1, 1):
        p.block('Yard/Niches', *sorted((x + side * TUBE, x + side * (TUBE + 40))), a, b, F - 160, F + 350)
    p.block('Yard/Niches', x - TUBE - 1, x + TUBE + 1, a, b, F - 159, F + kit.SILL - 14)
    p.block('Yard/Niches', x - TUBE - 1, x + TUBE + 1, a, b, F + 312, F + 349)
    p.block('Yard/Niches', x - TUBE - 39, x + TUBE + 39, b, b + 30, F - 158, F + 348)
    for side in (-1, 1):                    # frame of the opening
        p.block('Yard/Frames', *sorted((x + side * (TUBE - 1), x + side * (TUBE + 26))), HY1 - 14, HY1 + 2, F - 118, F + 338)
    p.block('Yard/Frames', x - TUBE - 27, x + TUBE + 27, HY1 - 15, HY1 + 2, F + 311, F + 337)
panels('Yard/Walls', '-y', HY1 - 3, 100, HX, F + 400, TOP, 3)
p.block('Yard/Ground', 1170, HX, HY0, HY1, PIT - 100, PIT)
p.block('Yard/Ground', 100, 1170, HY0, HY1, PIT, F)                             # in front of the rows
for slots in ISLANDS[3]:                                                        # and behind them
    y0, y1 = island(3, slots)
    p.block('Yard/Ground', LANES[3][0], HX, HY0 if slots[-1] == 5 else y0, HY1 if slots[0] == 0 else y1, PIT, F)
panels('Yard/Cliff', '+x', 1167, HY0, HY1, F - 1130, F - 130, 5)
panels('Yard/Cliff', '+x', 1167, HY0, HY1, PIT, F - 1132, 5)
back = island(3, ISLANDS[3][1])[1]
panels('Yard/Cliff', '-x', LANES[3][0] + 3, HY0, back, F - 1130, F - 130, 4)
panels('Yard/Cliff', '-x', LANES[3][0] + 3, HY0, back, PIT, F - 1132, 4)
panels('Yard/Walls', '-x', HX - 3, HY0, 1390, F, TOP, 4)
panels('Yard/Walls', '+x', 103, HY0, -450, F, TOP, 2)
panels('Yard/Walls', '+x', 103, 910, HY1, F, TOP, 1)
for y in (1450, -350, -2150, HY0 - 45):     # girders below the ceiling, the last one over the open side
    for i in range(3):
        p.add('Yard/Girders', 'SM_Truss', 100 + 1140 * i, y, 436, scale=(1.14, 1, 1))
for x in (LANES[1][0] + 225, LANES[2][0] + 225):
    p.block('Yard/Girders', x - 30, x + 30, HY0, HY1, TOP - 60, TOP, collide=False)
p.add('Yard/Doors', 'SM_Portal', 100, 0, 0, collide=True)
p.add('Yard/Doors', 'SM_Portal', HX, slot(WAY_OUT), F, yaw=180, collide=True)

# The balcony: one looks over the roofs of the wagons
BX, BY0, BY1 = 620, -450, 900
p.block('Balcony', 0, BX, BY0, BY1, -40, 0)
p.block('Balcony', 100, BX - 30, BY0 + 2, BY1 - 2, F, -40)
for i in range(7):
    y = BY0 + 25 + (BY1 - BY0 - 50) * i / 6
    p.block('Balcony/Ribs', BX - 31, BX - 10, y - 16, y + 16, F, -39)
for z in (F + 30, F + 300):
    p.block('Balcony/Ribs', BX - 31, BX - 16, BY0 + 4, BY1 - 4, z, z + 26)
p.rail('Balcony/Rail', BX - 9, BY0 + 9, BX - 9, BY1 - 9, 0)
p.rail('Balcony/Rail', 100, BY1 - 9, BX - 9, BY1 - 9, 0)
p.rail('Balcony/Rail', 100, BY0 + 9, 236, BY0 + 9, 0)
for y in (-330, 265, 455, 780):
    p.block('Balcony/Wall', 100, 124, y - 20, y + 20, 0, TOP)
p.block('Balcony/Wall', 100, 118, BY0, BY1, 440, 480)
STAIR = 1.2                                 # SM_Stair goes up 5 m over 8 m
p.add('Balcony/Stair', 'SM_Stair', 420, BY0 - 800 * STAIR, F - 0.5, yaw=90, scale=(STAIR, STAIR, STAIR), collide=True)

# The platforms between the rows, on piers. Open to all sides: nothing solid stands within 1.2 m of a row, so a wagon can push nobody against anything
for lane in (1, 2):
    x0, x1 = LANES[lane]
    for slots in ISLANDS[lane]:
        y0, y1 = island(lane, slots)
        p.block('Yard/Platforms', x0, x1, y0, y1, F - 36, F)
        p.block('Yard/Platforms', x0 + 30, x1 - 30, y0 + 24, y1 - 24, F - 84, F - 35)
        n = max(1, round((y1 - y0) / 900))
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            p.block('Yard/Piers', x0 + 165, x1 - 165, y - 70, y + 70, PIT, F - 83)
            p.block('Yard/Piers', x0 + 90, x1 - 90, y - 110, y + 110, F - 190, F - 83, collide=False)
            for z in (F - 700, F - 1300):
                p.block('Yard/Piers', x0 + 150, x1 - 150, y - 84, y + 84, z, z + 60, collide=False)
        for y, side in ((y0, 1), (y1, -1)):                                     # a line of light along each edge without a wagon
            p.add('Yard/Edges', 'SM_LightStrip_Warm', (x0 + x1) / 2, y + side * 14, F + 0.2, yaw=90, scale=(0.3, 0.55, 0.08))
# The drawbridge over the gap in front of the way out. Raised, it stands in front of the lit gate like a wall, and one sees the gate behind it when it comes down.
# It falls away from the player: nobody can be on the other side before
BX3, BY3 = (LANES[3][0] + HX) / 2, island(3, ISLANDS[3][1])[1] + 6          # its hinge
half = kit.BRIDGE[1]
for side, x0, x1 in ((-1, LANES[3][0] + 20, BX3 - half - 78), (1, BX3 + half + 78, HX)):
    p.rail('Yard/Rail', x0, BY3 - 15, x1, BY3 - 15, F)
    p.block('Yard/Bridge', *sorted((BX3 + side * (half + 24), BX3 + side * (half + 78))), BY3 - 92, BY3 - 8, F, F + 62)      # what drives its wheels
    p.block('Yard/Bridge', *sorted((BX3 + side * (half + 22), BX3 + side * (half + 80))), BY3 - 94, BY3 - 6.5, F + 62, F + 68, collide=False)
    p.block('Yard/Bridge', *sorted((BX3 + side * (half + 6), BX3 + side * (half + 25))), BY3 - 5, BY3 + 5, F - 5, F + 5, collide=False)
p.block('Yard/Bridge', BX3 - half - 4, BX3 + half + 4, island(3, ISLANDS[3][0])[0] - 34, island(3, ISLANDS[3][0])[0] + 1, F - 56, F - 21)     # on this it comes to lie
flat = p.spawn(unreal.StratumTurntable, 'Line_Drawbridge', f'{p.tag}/Mechanisms', BX3, BY3, F, rotation=unreal.Rotator(pitch=90, yaw=0, roll=0))      # its axis lies along X
p.put(flat, stops=[0.0, float(kit.BRIDGE[2])], speed=14.0, ramp_time=2.0, loop_sound='Weight_Loop', start_sound='Chain_Tighten', stop_sound='Weight_Stop', sound_radius=7000.0)
flat.get_editor_property('moving_mesh').set_static_mesh(None)
p.attach(p.single('Line_Drawbridge_Leaf', 'SM_Line_Deck_Drawbridge', BX3, BY3, F, 90, kit.BRIDGE[2], only_seen=False, folder='Mechanisms'), flat)
# The large empty floor in front of the rows: cables lead along it
p.duct('Yard/Duct', 800, HY0 + 90, 800, HY1 - 90, F)

# The tracks: rails on girders, held between the piers. Two more lie only outside. In the open they rest on trestles that go down into the haze
for x in (*ROWS, 4300, 5080):
    first, last = (NICHE, HY0) if x in ROWS else (HY0 - 101, HY0 - 101)
    stops = [first + (last - first) * i / 6 for i in range(7 if first != last else 1)] + [last + (END - last) * (i + 1) / 5 for i in range(5)]
    for side in (-75, 75):
        for a, b in zip(stops, stops[1:]):
            p.block('Yard/Rails', x + side - 4, x + side + 4, b, a, F + kit.SILL - 14.5, F + kit.SILL)
        for i in range(-8, 6 if x in ROWS else -1):
            y = max(HY0 + 900 * i, END + 1)
            p.add('Yard/Tracks', 'SM_Beam', x + side, y, F + kit.SILL - 24, yaw=90, scale=(0.9 if i < 5 else 0.9, 0.8, 1.3))
    for i in range(-28, 24 if x in ROWS else -1):
        y = HY0 + 112 + 225 * i
        p.block('Yard/Tracks', x - 112, x + 112, y - 9, y + 9, F + kit.SILL - 25, F + kit.SILL - 14, collide=False)
    for i in range(-7, 6 if x in ROWS else 0):
        y = HY0 + 900 * i
        for side in (-88, 88):
            p.block('Yard/Tracks', x + side - 19, x + side + 19, y - 19, y + 19, PIT, F + kit.SILL - 76, collide=False)
        for z in (F - 230, F - 900, F - 1500):
            p.block('Yard/Tracks', x - 104, x + 104, y - 14, y + 14, z, z + 34, collide=False)
        if i < 0:                           # crossed braces, black in front of the haze
            for z0, way in ((F - 890, 1), (F - 1490, -1)):
                high = 560 if z0 > F - 1000 else 590
                p.add('Yard/Braces', 'SM_Block', x, y, z0 + high / 2, pitch=way * math.degrees(math.atan2(176, high)), scale=(0.12, 0.14, math.hypot(176, high) / 100))
p.rail('Yard/Rail', LANES[3][0] + 20, HY0 + 9, HX, HY0 + 9, F)
# Wagons that nobody has moved for a long time
for i, (x, y) in enumerate(((1320, -5450), (1320, -6350), (1320, -8250), (2070, -6250), (2070, -7150), (4300, -4100), (4300, -5000), (4300, -7100), (4300, -8000), (5080, -4700), (5080, -6300),
                            (5080, -7200))):
    p.add('Yard/Wagons', 'SM_Line_Deck_Wagon' + ('_B' if i in (1, 3, 5, 6, 9, 10) else ''), x, y, F)

# A crane carries one that somebody has lifted out of its row. It goes along with the second row, on two beams under the walls
HOOK = (2060, -640, 1480)
for x0, x1 in ((SLOT[0] - 1, SLOT[0] + 62), (SLOT[1] - 62, SLOT[1] + 1)):
    p.block('Yard/Crane', x0, x1, HY0, HY1, 2262, 2298)
crane = p.mover('Line_Crane', 'SM_Block', HOOK[0], HOOK[1], 2640, (0, -kit.PITCH, 0), PUSH, sounds=None, scale=(2.6, 11.2, 1.2), acceleration=float(SOFT), loop_sound='Chains_Loop', start_sound='Chain_Tighten',
                stop_sound='Structure_Groan_1', sound_radius=6000.0)
parts = [p.single('Line_Crane_Wagon', 'SM_Line_Deck_Wagon', *HOOK, yaw=14, pitch=3, folder='Mechanisms')]
parts += [p.single(f'Line_Crane_Truss_{i}', 'SM_Truss', SLOT[0] + 50, HOOK[1] + dy, 2450, scale=((SLOT[1] - SLOT[0] - 100) / 1000, 1, 1), folder='Mechanisms') for i, dy in enumerate((-420, 420))]
for i, (dx, dy) in enumerate(((-60, -300), (60, -300), (-60, 300), (60, 300))):
    t = math.radians(14)
    x, y = HOOK[0] + dx * math.cos(t) - dy * math.sin(t), HOOK[1] + dx * math.sin(t) + dy * math.cos(t)
    parts.append(p.single(f'Line_Crane_Rope_{i}', 'SM_Block', x, y, (HOOK[2] + 262 + 2590) / 2, scale=(0.1, 0.1, (2590 - HOOK[2] - 262) / 100), folder='Mechanisms'))
for a in parts:
    p.attach(a, crane)

# --- 2. The rows and their levers --------------------------------------------------------------------------------

TIME = kit.PITCH / PUSH + PUSH / SOFT
actors = []
for i, x in enumerate(ROWS):
    m = p.mover(f'Line_Row_{i + 1}', f'SM_Line_Deck_Row_{i + 1}', x, FIRST, F, (0, -kit.PITCH, 0), PUSH, sounds='weight', acceleration=float(SOFT), sound_radius=6000.0)
    actors.append(m)
    for j, kind in kit.OPEN[i].items():     # what can be walked through has light inside
        y = slot(j)
        if kind == 'garden':                # somebody has hung lamps over it, and they still burn. The one above the crown makes it shine from the balcony
            for name, number, radius, (dx, dy, z, half, strength) in zip('LRT', ('', '_2', '_3'), (620, 560, 420), kit.GARDEN_LAMPS):
                p.attach(p.single(f'Line_Garden_Strip_{name}', 'SM_LightStrip_Warm', x + dx, y + dy, F + z, yaw=90, scale=(1.2, (half - 8) / 200, 0.2), folder='Light'), m)
                p.attach(p.lamp(f'Line_Garden_Lamp{number}', x + dx, y + dy, F + z - 12, strength, radius, strip=0, color=SUN), m)
            green = p.single('Line_Garden', 'SM_Line_Garden', x, FIRST, F, folder='Mechanisms')
            green.static_mesh_component.set_collision_profile_name('HandOnly')          # its hull is what is hard: trunk, poles, boards
            p.attach(green, m)
        elif kind in ('box', 'porch'):
            p.attach(p.single(f'Line_Wagon_{i + 1}_{j}_Strip', 'SM_LightStrip_Warm', x, y, F + 255.5, scale=(1.4, 0.32, 0.5), folder='Light'), m)
            p.attach(p.lamp(f'Line_Wagon_{i + 1}_{j}', x, y, F + 205, 15, 760, strip=0), m)
        else:
            low, away = (F + 200, kit.GAP - 3) if kind == 'gap' else (F + 100, kit.FLAT - 4)
            for side in (-1, 1):
                p.attach(p.single(f'Line_Wagon_{i + 1}_{j}_Strip_{"LR"[side > 0]}', 'SM_LightStrip_Warm', x, y + side * away, low, 90, scale=(0.6, 0.22, 0.4), folder='Light'), m)

for i, x in enumerate(ROWS):                # a small cold lamp low on every second side, so that the closed wagons have an edge in the dark too
    for j in kit.WAGONS:
        for side in (-1, 1):
            if j not in kit.OPEN[i] and (i + j + (side > 0)) % 2:
                p.attach(p.single(f'Line_Marker_{i + 1}_{j}_{"LR"[side > 0]}', 'SM_LightStrip', x + side * 145.6, slot(j) + 290 * (-1) ** j, F + 36, scale=(0.22, 0.05, 0.42), folder='Light'), actors[i])

# The inside of the third row, built as the row stands at the beginning. All of it moves with the row
R3, row3 = ROWS[2], actors[2]
DOOR = dict(sounds='door', acceleration=70.0)


def aboard(a):
    return p.attach(a, row3)


def housed(label, x, y, z, yaw, length, high, tray=True, clips=1):
    """What housing() of place_lib.py builds, for a lamp that rides along: a trough, two caps and straps over the glass"""
    a = math.radians(yaw)
    parts = [('Tray', 0.0, (length + 5) / 100)] * tray + [('End', s * (length / 2 + 4.7), 1.0) for s in (-1, 1)] + [('Clip', length * ((i + 1) / (clips + 1) - 0.5), 1.0) for i in range(clips)]
    for i, (name, t, wide) in enumerate(parts):
        aboard(p.single(f'Line_{label}_Case_{i}', f'SM_Lamp_{name}', x - math.sin(a) * t, y + math.cos(a) * t, z, yaw, scale=(1.08 if name == 'Clip' else 1.0, wide, high + 0.05), folder='Light'))


aboard(p.single('Line_Things', 'SM_Line_Things', R3, FIRST, F, folder='Mechanisms'))
aboard(p.mover('Line_Door_Home', 'SM_Line_Deck_Leaf', R3, slot(2), F, (0, kit.SLIDE, 0), 60, 180, sound_radius=4500.0, **DOOR))
aboard(p.mover('Line_Door_Porch', 'SM_Line_Deck_Leaf', R3, slot(4), F, (0, kit.SLIDE, 0), 60, 0, sound_radius=3000.0, **DOOR))
END0, END1 = slot(4) - kit.LONG / 2, slot(4) + kit.LONG / 2                 # both ends of the porch
for name, y in (('Rooms', END1 - 13.6), ('End', END0 + 13.6)):                  # barred doors in them, both halves go aside
    for side in (-1, 1):
        aboard(p.mover(f'Line_Grille_{name}_{"LR"[side > 0]}', 'SM_Line_Grille', R3, y, F, (side * 57, 0, 0), 45, 0 if side > 0 else 180, sound_radius=2500.0, **DOOR))
# What makes them go: one lamp beside the door to the last wagon for lever 3, and one for lever 1
for n, side in ((1, -1), (2, 1)):
    x, y = R3 + side * 94, END0 + 8
    aboard(p.single(f'Line_Signal_{n}_Dead', 'SM_LightStrip_Dead', x, y + 1, F + 150, yaw=90, scale=(0.3, 0.07, 0.86), folder='Mechanisms'))
    housed(f'Signal_{n}', x, y, F + 150, 90, 30, 0.92, False, 0)
    aboard(p.light_row(f'Line_Signal_{n}', [(x, y, F + 150, 90)], fix=None, length=30, high=0.92, dead=False, thud=False, power_sound='Crank_Latch', max_lights=0))
p.relay('Line_Relay_End', R3, END0, F, 2, [(L(f'Line_Grille_End_{q}'), ACT.MOVE_TO_END, 0.8) for q in 'LR'], lamps=('Line_Signal_1', 'Line_Signal_2'))
housed('Home_Lamp', R3 + 10, slot(2) + kit.LONG / 2 - 19, F + 236, -90, 110, 0.6)
housed('Bunks_Lamp', R3, slot(3) - kit.LONG / 2 + 19, F + 236, 90, 90, 0.5)
# Light in the rooms, dark until lever 1. Only the strip over the seeds burns, one sees it from the porch through the bars, at the end of the dark
aboard(p.light_row('Line_Home_Lamp', [(R3 + 10, slot(2) + kit.LONG / 2 - 19, F + 236, -90)], fix=None, length=110, high=0.6, dead=False, thud=False, power_sound='Light_Thud', max_lights=1, light_intensity=5.5,
                   light_radius=620.0))
aboard(p.light_row('Line_Bunks_Lamp', [(R3, slot(3) - kit.LONG / 2 + 19, F + 236, 90)], fix=None, length=90, high=0.5, dead=False, thud=False, power_sound='Light_Thud', max_lights=1, light_intensity=3.5,
                   light_radius=520.0))
aboard(p.single('Line_Seeds_Strip', 'SM_LightStrip', R3 + 108, slot(2) - 18, F + 155.5, scale=(0.5, 0.75, 0.2), folder='Light'))
aboard(p.lamp('Line_Seeds_Lamp', R3 + 98, slot(2) - 18, F + 148, 2.2, 240, strip=0, color=DAY))
aboard(p.lamp('Line_End_Lamp', R3, slot(5) - kit.LONG / 2 + 190, F + 238, 7, 600, strip=0))
aboard(p.single('Line_End_Strip', 'SM_LightStrip_Warm', R3, slot(5) - kit.LONG / 2 + 190, F + 255.5, yaw=90, scale=(1.2, 0.3, 0.4), folder='Light'))

# --- The train that goes down. Each wagon turns around the rail on its right, then it falls with that axis. Nothing but the row held the first one
RAIL = (R3 + 75, F + kit.SILL)
kinds = ('', '_B', '', '', '_B', '_B')
for i in range(FALLING):
    y = slot(7 + i)
    drop = p.leaver(f'Line_Drop_{i}', 'SM_Bar', RAIL[0], y, RAIL[1], 0, (190, 0, -3000), 3000, 700)
    drop.get_editor_property('mesh').set_static_mesh(None)
    hangs, part = drop, 'mesh'
    for name, stops, speed, ramp, start in ((('Line_Lean', LEAN[1], 9.0, 0.5, 'Weight_Strike'),) if i == 0 else ()) + ((f'Line_Tip_{i}', 118, 52.0, 1.7, ('Structure_Groan_2', 'Chain_Tighten')[i % 2]),):
        t = p.spawn(unreal.StratumTurntable, name, f'{p.tag}/Mechanisms', RAIL[0], y, RAIL[1], rotation=unreal.Rotator(roll=90, pitch=0, yaw=0))       # its axis lies along Y
        p.put(t, stops=[0.0, float(stops)], speed=speed, ramp_time=ramp, loop_sound='Scrape_Loop' if i < 2 else 'None', start_sound=start, stop_sound='Structure_Groan_3' if name == 'Line_Lean' else 'None',
              sound_radius=9000.0)
        t.get_editor_property('moving_mesh').set_static_mesh(None)
        p.attach(t, hangs, part)
        hangs, part = t, 'moving_mesh'
    q = math.radians(LEAN[0] if i == 0 else 0)
    p.attach(p.single(f'Line_Falls_{i}', f'SM_Line_Deck_Wagon{kinds[i]}', RAIL[0] - 75 * math.cos(q) - kit.SILL * math.sin(q), y, RAIL[1] - kit.SILL * math.cos(q) + 75 * math.sin(q), pitch=-math.degrees(q),
                      folder='Mechanisms'), hangs)
    if i == 0:                              # a mast held it, and that breaks. Its lower part only falls, it is not turned
        p.attach(p.single('Line_Falls_Mast', 'SM_Block', RAIL[0] + 152, y, F + 10, scale=(0.26, 0.26, 7.2), folder='Mechanisms'), hangs)
        p.attach(p.single('Line_Falls_Mast_Arm', 'SM_Block', RAIL[0] + 152, y, F + 346, scale=(0.12, 2.1, 0.14), folder='Mechanisms'), hangs)
        p.attach(p.single('Line_Falls_Mast_Foot', 'SM_Block', RAIL[0] + 152, y, (PIT + F - 346) / 2, scale=(0.28, 0.28, (F - 346 - PIT) / 100), folder='Mechanisms'), drop, 'mesh')
        p.attach(p.single('Line_Falls_Mast_Joint', 'SM_Block', RAIL[0] + 152, y, F - 366, scale=(0.48, 0.48, 0.36), folder='Mechanisms'), drop, 'mesh')
for i, name in enumerate(('Weight_Stop', 'Block_Set', 'Weight_Strike', 'Weight_Stop')):         # what one hears from below: these carry only a sound
    a = p.mover(f'Line_Crash_{i}', 'SM_Bar', R3 + 260, slot(7 + (0, 2, 4, 5)[i]), PIT + 300, (0, 0, -50), 50, sounds=None, loop_sound='None', stop_sound='None', start_sound=name, sound_radius=20000.0)
    a.get_editor_property('moving_mesh').set_static_mesh(None)


def signal(i, x, y, yaw):
    """What a lever sits on, and beside it the light that warns before a row moves. It rises out of an open box with 5 cm of air around it. One looks over all of it."""
    c, s = round(math.cos(math.radians(yaw))), round(math.sin(math.radians(yaw)))
    p.stand('Yard/Posts', x, y, F, yaw)
    aside = 48 * (-1 if i == 0 else 1)      # on the side where less happens
    bx, by = x - 10 * c - aside * s, y - 10 * s + aside * c

    def box(d0, d1, a0, a1, z0, z1, collide=True):
        """d: out of its front, a: along it"""
        (x0, x1), (y0, y1) = (sorted((bx + d * c - a * s for d, a in ((d0, a0), (d1, a1)))), sorted((by + d * s + a * c for d, a in ((d0, a0), (d1, a1)))))
        p.block('Yard/Posts/Iron', x0, x1, y0, y1, F + z0, F + z1, collide)

    box(-5, 5, -5, 5, 0, 59)
    box(-13, 13, -14, 14, 0, 5)
    box(-14, 14, -16, 16, 58, 100)
    for n in range(i + 1):                  # one to three bars, as on the roofs of the row it moves
        box(12, 16, -11, 11, 87 - 13 * n, 94 - 13 * n, False)
    for part in ((-14, -11, -16, 16), (11, 14, -16, 16), (-11, 11, -16, -13), (-11, 11, 13, 16)):
        box(*part, 99, 158)
    p.mover(f'Line_Warning_{i + 1}', 'SM_LightStrip_Warm', bx, by, F + 129, (0, 0, 52), 90, yaw, sounds='door', scale=(1, 0.04, 2), sound_radius=700.0)


def push(i, way, then=()):
    """The effects of a lever: the light warns for 3 s, then the row moves. `then`: what else happens"""
    warning, row = L(f'Line_Warning_{i}'), L(f'Line_Row_{i}')
    return [(warning, ACT.MOVE_TO_END, 0), (row, way, WARN), (warning, ACT.MOVE_TO_START, WARN + TIME + 0.4), *then]


for i, at in enumerate(LEVER_AT):
    signal(i, *at)
x, y, yaw = LEVER_AT[0]
p.lever('Lever_Wagon_1', x, y, F + 125, yaw, push(1, ACT.MOVE_TO_END, [
    (L('Line_Home_Lamp'), ACT.POWER_ON, 1.0), (L('Line_Bunks_Lamp'), ACT.POWER_ON, 1.6), (L('Line_Door_Home'), ACT.MOVE_TO_END, 1.2), *((L(f'Line_Grille_Rooms_{q}'), ACT.MOVE_TO_END, 1.4) for q in 'LR'),
    (L('Line_Relay_End'), ACT.POWER_ON, 2.0)]))
x, y, yaw = LEVER_AT[1]
p.lever('Lever_Wagon_2', x, y, F + 125, yaw, push(2, ACT.MOVE_TO_END, [(L('Line_Crane'), ACT.MOVE_TO_END, WARN + 0.4)]))
x, y, yaw = LEVER_AT[2]
p.lever('Lever_Wagon_3', x, y, F + 125, yaw, push(3, ACT.MOVE_TO_END, [(L('Line_Lean'), ACT.MOVE_TO_END, WARN + TIME - 0.3), (L('Line_Relay_End'), ACT.POWER_ON, WARN + TIME + 0.8)]))
# The last one, on board. Its row goes back
LX, LY = R3 + kit.LAST[0], FIRST + kit.LAST[1]
COMES = ('Line_Bridge_Lamp', ACT.POWER_ON), ('Line_Drawbridge', ACT.MOVE_TO_END)
last = [(L('Line_Row_3'), ACT.MOVE_TO_START, WARN), (L('Line_Door_Porch'), ACT.MOVE_TO_END, WARN + TIME + 0.3), (L('Line_End_Signal'), ACT.POWER_ON, 0),
        *((L(label), action, 60.0) for label, action in COMES)]             # it comes much earlier, see Line_Bridge_Comes below. This is for games that start behind it
for i, t in enumerate(TIPS):
    last += [(L(f'Line_Tip_{i}'), ACT.MOVE_TO_END, WARN + t), (L(f'Line_Drop_{i}'), ACT.POWER_ON, WARN + t + LETS_GO)]
last += [(L(f'Line_Crash_{i}'), ACT.MOVE_TO_END, WARN + TIPS[k] + LETS_GO + 2.2) for i, k in enumerate((0, 2, 4, 5))]
housed('End_Signal', R3 + 115, LY + 40, F + 152, 180, 40, 0.4, clips=0)
aboard(p.light_row('Line_End_Signal', [(R3 + 115, LY + 40, F + 152, 180)], fix=None, length=40, high=0.4, dead=False, thud=False, power_sound='Crank_Latch', max_lights=0))
aboard(p.lever('Lever_Wagon_4', LX, LY, F + 125, kit.LAST[2], last))
# The bridge waits until somebody comes out of the wagon and looks at it: it is worth seeing
p.light_row('Line_Bridge_Lamp', [(HX, 860, F + 235, 180)], length=170, high=0.8, thud=False, power_sound='Light_Thud', max_lights=1, light_intensity=16.0, light_radius=1150.0)
p.trigger('Line_Bridge_Comes', LANES[3][0], HX, -1300, BY3, F - 60, F + 300, [(L(label), action, 0.8 * i) for i, (label, action) in enumerate(COMES)], after=['Lever_Wagon_4'], look_at='Line_Drawbridge', look_angle=45.0, look_patience=6.0)

# The model: the same three rows, 1 to 37 and pale, they move with the real ones. A bright line on the floor of a wagon is one that one can walk through, and in one of them something is green
MX, MY, MZ, SMALL = 507, 305, 92, 0.027


def small(x, y):
    return MX + (x - ROWS[1]) * SMALL, MY + (y - FIRST) * SMALL


p.block('Balcony/Model', 450, 562, 144, 346, 0, 12)
p.block('Balcony/Model', 460, 552, 158, 332, 11, 80)
p.block('Balcony/Model', 444, 570, 136, 354, 79, 88)
for lane in range(4):
    for slots in ISLANDS[lane]:
        (x0, y0), (x1, y1) = small(LANES[lane][0], island(lane, slots)[0]), small(LANES[lane][1], island(lane, slots)[1])
        p.block('Balcony/Model', x0, x1, y0, y1, 87, MZ, collide=False)
for x, y, _ in LEVER_AT:                    # the levers: pins with a small cold head in a socket
    a, b = small(x, y)
    p.block('Balcony/Model', a - 0.35, a + 0.35, b - 0.35, b + 0.35, MZ - 1, MZ + 5, collide=False)
    p.block('Balcony/Model', a - 0.65, a + 0.65, b - 0.65, b + 0.65, MZ + 4.7, MZ + 5.2, collide=False)
    p.add('Balcony/Model', 'SM_LightStrip', a, b, MZ + 5.5, scale=(0.065, 0.00195, 0.032))
a, b = small(HX, slot(WAY_OUT))             # the exit: a gate with light in it
for side in (-1, 1):
    p.block('Balcony/Model', a - 1, a + 1, b + side * 4 - 0.7, b + side * 4 + 0.7, MZ - 1, MZ + 9, collide=False)
p.block('Balcony/Model', a - 1, a + 1, b - 4.7, b + 4.7, MZ + 8.9, MZ + 10.4, collide=False)
p.add('Balcony/Model', 'SM_LightStrip_Warm', a + 0.4, b, MZ + 4, scale=(0.04, 0.016, 0.3))
PALE = place_lib.lib.load_asset(f'{place_lib.KIT}/M_Plaster')
LOW_ROOF = 0.6                              # lower than true, so that a row doesn't hide the platforms behind it
for i, x in enumerate(ROWS):
    g = p.spawn(unreal.StratumGauge, f'Line_Model_{i + 1}', f'{p.tag}/Mechanisms', *small(x, FIRST), MZ)
    pointer = g.get_editor_property('pointer')
    pointer.set_static_mesh(p.mesh(f'SM_Line_Deck_Row_{i + 1}'))
    pointer.set_material(0, PALE)
    pointer.set_editor_property('forced_lod_model', 1)            # so small, the far models would come and go right in front of the player
    pointer.set_relative_scale3d(unreal.Vector(SMALL, SMALL, SMALL * LOW_ROOF))
    p.put(g, travel=unreal.Vector(0, -kit.PITCH * SMALL, 0))
    p.link(g, mover=L(f'Line_Row_{i + 1}'))
    for j in kit.OPEN[i]:
        a, b = small(x, slot(j))
        if kit.OPEN[i][j] == 'garden':
            green = p.single('Line_Model_Garden', 'SM_Line_Garden', a, small(x, FIRST)[1], MZ, scale=(SMALL, SMALL, SMALL * LOW_ROOF * 1.2), folder='Mechanisms')
            green.static_mesh_component.set_editor_property('forced_lod_model', 3)      # without crumbs and small twigs, they would be thinner than a hair
            p.attach(green, g, 'pointer')
            continue
        # On the floor, from door to door. Across the roof, as it was, a strip half as long as a wagon hung in the air: the first guest found that odd
        p.attach(p.single(f'Line_Model_{i + 1}_{j}', 'SM_LightStrip_Warm', a, b, MZ + 0.2, scale=(0.65, 0.0016, 0.007), folder='Light'), g, 'pointer')
for y in (142, 348):                        # its lamp, on a frame over the table
    p.block('Balcony/Model', 563, 567, y - 2, y + 2, 87, 208, collide=False)
p.block('Balcony/Model', 562, 568, 139, 351, 207, 213, collide=False)
p.add('Balcony/Model', 'SM_LightStrip_Warm', 562, 245, 205.5, scale=(0.35, 0.42, 0.12))
p.lamp('Line_Model_Lamp', 535, 245, 192, 3.4, 330, strip=0)

p.sphere('Sphere_Yard', 100, 600, 0, 0, view=0)

# --- 3. The way to the station ----------------------------------------------------------------------------------------

TX, TY, TZ = TRAIN
WX0, WX1 = TX + kit.ENTRY[0], TX + kit.ENTRY[1]             # 4060 to 4300
WY = TY + kit.BACK - 42                                     # everything from there on is part of the station and leaves with it
CY0, CY1, CEIL = slot(WAY_OUT) - 120, slot(WAY_OUT) + 120, F + 280
SX0, SX1, SY0, SY1, STOP = WX1 + 60, 8200, 900, WY - 78, F + 980                    # the shed inside
G = F + 500                                                                         # its gallery. From there a stair leads down into the station
p.block('Corridor', HX + 100, SX0, CY0 - 60, CY1 + 60, F - 60, F)
p.block('Corridor', HX + 100, WX1, CY0 - 60, CY1 + 60, CEIL, CEIL + 60)
p.block('Corridor', HX + 100, WX1, CY0 - 60, CY0, F, CEIL)
p.block('Corridor', HX + 100, WX0 - 60, CY1, CY1 + 60, F, CEIL)
for x in (3680, 3990):
    p.block('Corridor/Ribs', x - 14, x + 14, CY0, CY0 + 12, F, CEIL)
    p.block('Corridor/Ribs', x - 14, x + 14, CY1 - 12, CY1, F, CEIL)
    p.block('Corridor/Ribs', x - 13, x + 13, CY0, CY1, CEIL - 14, CEIL, collide=False)
for z, size, x0, x1 in ((F + 252, 0.12, 3652, 4272), (F + 228, 0.07, 3636, 4286)):      # both ends of the corridor are doorways, so the pipes come out of the ceiling
    p.add('Corridor/Pipes', 'SM_Pipe', x0 - 60 * size, CY1 - 20, z, pitch=-90, scale=(size, size, (x1 - x0 + 120 * size) / 1000))
    for x in (x0, x1):
        p.add('Corridor/Pipes', 'SM_Pipe', x, CY1 - 20, z, scale=(size, size, (CEIL + 2 - z) / 1000))
    for x in (3790, 4130):
        p.block('Corridor/Pipes', x - 4, x + 4, CY1 - 21, CY1 + 1, z - 60 * size - 2, z + 60 * size + 2, collide=False)
# The stairs down: they begin above the corridor
p.block('Stairs', WX0 - 60, WX0, CY1, WY, F, G + 300)
p.block('Stairs', WX0 - 60, WX0, CY0 - 60, CY1, CEIL + 60, G + 300)
p.block('Stairs', WX0, WX1, CY0 - 60, CY0, CEIL + 60, G + 300)
p.block('Stairs', WX0, WX1, CY1, CY1 + 60, F, G - 70)
p.block('Stairs', WX0, WX1, CY0, CY1, G - 40, G)
p.block('Stairs', WX0, WX1, CY1 + 60, WY, F - 60, F)
p.block('Stairs', WX0 - 60, WX1, CY0 - 60, WY, G + 300, G + 360)
p.block('Stairs', WX0 - 1, WX1 + 1, WY - 30, WY, F + kit.ENTRY[2] + 2, G + 301)              # above the door: the station is lower than the stairs, one looked over its roof into nothing
p.block('Stairs/Ribs', WX0, WX1, WY - 40, WY - 29, F + kit.ENTRY[2] + 2, F + kit.ENTRY[2] + 26, collide=False)
p.add('Stairs/Steps', 'SM_Stair', (WX0 + WX1) / 2, CY1 + 800, F - 0.5, yaw=-90, scale=(1, 0.76, 1), collide=True)
for y in (2250, 2560):
    p.block('Stairs/Ribs', WX0, WX0 + 12, y - 14, y + 14, F, G + 300)
    p.block('Stairs/Ribs', WX0, WX1, y - 13, y + 13, G + 284, G + 300, collide=False)

# The shed: 38 m long. Wagons were taken apart here, and one was filled with lamps, as if someone had collected them for the building the train passes later
p.block('Shed/Shell', SX0 - 60, SX1 + 60, SY0 - 60, SY1 + 70, F - 60, F)
p.block('Shed/Shell', SX0 - 60, SX1 + 60, SY0 - 60, SY1 + 70, STOP, STOP + 60)
pierced('Shed/Shell', SX0 - 60, SX0, SY0 - 60, SY1 + 70, F, G - 1, [(CY0, CY1, F, F + 290)], 'y')
pierced('Shed/Shell', SX0 - 60, SX0, SY0 - 60, SY1 + 70, G - 1, STOP, [(CY0, CY1, G - 1, G + 270)], 'y')
p.block('Shed/Shell', SX1, SX1 + 60, SY0 - 60, SY1 + 70, F, STOP)
p.block('Shed/Shell', SX0, SX1, SY0 - 60, SY0, F, STOP)
p.block('Shed/Shell', SX0, SX1, SY1, SY1 + 70, F, STOP)
panels('Shed/Walls', '+y', SY0, SX0, SX1, F, F + 900, 4)
panels('Shed/Walls', '-x', SX1, SY0, SY1 - 60, F, F + 900, 2)
panels('Shed/Walls', '-y', SY1, SX0 + 340, SX1 - 60, G + 40, F + 940, 4)
p.add('Shed/Doors', 'SM_Portal', SX0, slot(WAY_OUT), F, collide=True)
GY, GX = SY1 - 340, 7180                    # edge of the gallery, and where its stair arrives
p.block('Shed/Gallery', SX0, GX, GY, SY1, G - 36, G)
p.block('Shed/Gallery', SX0, SX0 + 340, CY0 - 80, GY, G - 36, G)
p.block('Shed/Gallery', SX0 + 10, GX - 10, GY + 12, GY + 36, G - 74, G - 35)
p.block('Shed/Gallery', SX0 + 304, SX0 + 328, CY0 - 70, GY + 13, G - 74, G - 35)
for x in (SX0 + 316, 5300, 5920, 6540, GX - 40):
    p.block('Shed/Gallery', x - 13, x + 13, GY + 11, GY + 37, F, G - 73)
    p.block('Shed/Gallery', x - 11, x + 11, GY + 36, SY1, G - 72, G - 36, collide=False)
p.block('Shed/Gallery', SX0 + 303, SX0 + 329, CY0 - 71, CY0 - 45, F, G - 73)
LOOK = (6590, 7060)                         # here one looks down into the wagon with the lamps: only a low steel plate, too high to step over by accident
p.rail('Shed/Rail', SX0 + 331, GY + 9, LOOK[0], GY + 9, G)
p.rail('Shed/Rail', LOOK[1], GY + 9, GX, GY + 9, G)
p.block('Shed/Rail', LOOK[0] + 3, LOOK[1] - 3, GY + 4, GY + 14, G - 1, G + 52)
p.block('Shed/Rail', LOOK[0] + 2, LOOK[1] - 2, GY + 1, GY + 17, G + 52, G + 57, collide=False)
p.rail('Shed/Rail', SX0 + 331, CY0 - 71, SX0 + 331, GY + 9, G)
p.rail('Shed/Rail', SX0, CY0 - 71, SX0 + 331, CY0 - 71, G)
p.add('Shed/Stair', 'SM_Stair', GX + 800, (GY + SY1) / 2 + 4, F - 0.5, yaw=180, collide=True)
for x in (5180, 6040, 7300):                # girders, the first two carry a wagon
    p.add('Shed/Girders', 'SM_Truss', x, SY0, F + 868, yaw=90, scale=((SY1 - SY0) / 1000, 0.6, 0.6))
HANG = (5610, 1690, F + 330 - kit.SILL)     # one walks below it
p.add('Shed/Wagons', 'SM_Line_Deck_Wagon', *HANG, yaw=90, collide=True)
for x in (5180, 6040):
    c = HANG[0] + (x - HANG[0]) * 0.86
    for y in (-110, 110):
        p.block('Shed/Chains', c - 4, c + 4, HANG[1] + y - 4, HANG[1] + y + 4, HANG[2] + kit.ROOF - 4, F + 790, collide=False)
    p.block('Shed/Chains', *sorted((x - 40, c + (14 if c > x else -14))), HANG[1] - 124, HANG[1] + 124, F + 786, F + 806, collide=False)
BULK = (6760, 1330, F - kit.SILL)           # its door is open towards the way
p.add('Shed/Wagons', 'SM_Line_Deck_Wagon_Open', *BULK, yaw=90, collide=True)
for y in (-75, 75):
    p.block('Shed/Track', SX0 + 60, SX1 - 60, BULK[1] + y - 4, BULK[1] + y + 4, F - 1, F + 1.5, collide=False)
p.add('Shed/Wagons', 'SM_Line_Wheels', 7820, 1240, F, yaw=90, collide=True)
p.add('Shed/Wagons', 'SM_Line_Wheels', 4640, 1190, F, yaw=68, collide=True)


def heap(x, y):
    """Height of the lamps above the floor of the wagon: a ridge that slides out of the door."""
    door = max(0.0, 1 - ((x - BULK[0]) / 190) ** 2) * min(max((y - BULK[1] + 45) / 160, 0.0), 1.0)
    return 20 + (14 + 132 * max(0.0, 1 - ((x - BULK[0] + 40) / 400) ** 2) * (1 - 0.35 * ((y - BULK[1]) / 130) ** 2)) * (1 - 0.95 * door)


LOOSE = random.Random(29)
KINDS = ('Trough',) * 6 + ('Trough_Broken',) * 4 + ('Ship',) + ('Shade',)          # what lies there, see loose_trough() in build_kit_line.py and the ones after it


def loose(kind, x, y, z, yaw, pitch=0.0, lit=False):
    """A lamp that was taken off somewhere. Dead, or with a last glow"""
    p.add('Shed/Lamps', f'SM_Line_Loose_{kind}', x, y, z, yaw=yaw, pitch=pitch)
    inside = {'Trough': 'Tube', 'Ship': 'Glass'}.get(kind)
    if inside:
        p.add('Shed/Lamps', f'SM_Line_Loose_{inside}' + ('' if lit else '_Dead'), x, y, z, yaw=yaw, pitch=pitch)


def spine(kind, x, y, yaw):
    """Points along the middle of a lamp, and how far it reaches around them"""
    half = {'Ship': 0, 'Shade': 6}.get(kind, 23)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(x + half * k * c, y + half * k * s) for k in (-1, -0.5, 0, 0.5, 1)], {'Ship': 12, 'Shade': 16}.get(kind, 10)


def spread(count, spot, height, lean, lit):
    """Lamps beside each other, none sticks in another one of the same layer. `spot()` says where one could lie"""
    there = []
    for _ in range(60 * count):
        if len(there) == count:
            break
        kind, (x, y), yaw = LOOSE.choice(KINDS), spot(), LOOSE.uniform(0, 360)
        points, reach = spine(kind, x, y, yaw)
        if all(math.dist(a, b) > reach + other for q, other in there for a in points for b in q):
            there.append((points, reach))
            loose(kind, x, y, height(x, y), yaw, LOOSE.uniform(-lean, lean), LOOSE.random() < lit)


for dx, wide, y0, y1 in ((-275, 220, -110, 110), (-90, 150, -110, -40), (60, 150, -110, -40), (250, 230, -110, 110), (0, 270, -40, 10), (0, 240, 10, 55), (0, 220, 55, 95)):      # what they lie on
    tall = min(heap(BULK[0] + dx + k * wide / 2, BULK[1] + y) for k in (-1, 0, 1) for y in (y0, y1)) - 15
    p.turned('Shed/Lamps', BULK[0] + dx, BULK[1] + (y0 + y1) / 2, BULK[2] + tall, wide, y1 - y0, tall + 1, 0, 0, False)
for layer in range(3):
    spread(75, lambda: (BULK[0] + LOOSE.uniform(-385, 385), BULK[1] + LOOSE.uniform(-108, 108)), lambda x, y: BULK[2] + heap(x, y) - 14 + 5.5 * layer, 15, 0.13)
# They slid out of the door: some still hang over its edge, the others lie below it, the fewer the further
for k in range(7):
    loose('Trough_Broken' if k % 3 == 1 else 'Trough', BULK[0] - 88 + 29 * k, BULK[1] + LOOSE.uniform(118, 130), BULK[2] + LOOSE.uniform(6, 10), 90 + LOOSE.uniform(-24, 24), LOOSE.uniform(-22, -14), k == 4)
FOOT = BULK[1] + kit.HALF + 12
for count, wide, far, up, lean, lit in ((30, 175, 175, 0, 0, 0.10), (13, 105, 95, 7, 7, 0.12), (6, 60, 55, 14, 11, 0.0)):
    spread(count, lambda: (BULK[0] + wide * LOOSE.uniform(-1, 1) * LOOSE.uniform(0.4, 1), FOOT + far * LOOSE.random() ** 1.4), lambda x, y: F + up, lean, lit)
p.add('Shed/Crate', 'SM_Line_Loose_Crate', BULK[0] + 262, FOOT + 66, F, yaw=14, collide=True)         # the beginning of an order: somebody sorted them

# --- 4. The train and both stations --------------------------------------------------------------------------------------

scenery, behind = {'A': [], 'B': []}, {'A': [], 'B': []}
PLACES = {'A': TRAIN, 'B': TRAIN_B}


def moves(end, a):
    """Passes the train together with this station. Moving things must not touch the distance map of the scene."""
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c:
        c.set_mobility(MOVABLE)
        for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
            c.set_editor_property(key, False)
    scenery[end].append(stay(a))
    return a


def part(end, name, mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, solid=False, **more):
    """One mesh of a station. The position is seen from the train that stands there."""
    o = PLACES[end]
    return moves(end, p.single(f'Line_{end}_{name}', mesh, o[0] + x, o[1] + y, o[2] + z, yaw, only_seen=not solid, folder=f'Station {end}', **more))


def shine(end, name, x, y, z, intensity, radius, **more):
    o = PLACES[end]
    return moves(end, p.lamp(f'Line_{end}_{name}', o[0] + x, o[1] + y, o[2] + z, intensity, radius, strip=0, **more))


def ride_time(way):
    """Seconds from the start until the train has gone so far, as FStratumRide does it: the push grows and fades within SOFT_TIME."""
    start = SPEED / ACCELERATION + SOFT_TIME
    if way > LENGTH / 2:
        return LENGTH / SPEED + start - ride_time(LENGTH - way)
    t = v = x = 0.0
    while x < way and t < start:
        v += 0.01 * ACCELERATION * min(t / SOFT_TIME, 1, (start - t) / SOFT_TIME)
        x, t = x + 0.01 * v, t + 0.01
    return t + max(way - x, 0) / SPEED


LENGTH = kit.MOUTH_A + TUNNEL_PIECES * train_kit.PIECE + kit.MOUTH_B
HALL_AT, BRIDGE_AT = (kit.MOUTH_A - kit.WORKS) / LENGTH, 1 - kit.MOUTH_B / LENGTH
CHANGE = kit.MOUTH_A + TUNNEL_PIECES * train_kit.PIECE / 2                      # here the player goes on in the second cabin
cabin_lamps = []
for end, (x, y, z) in PLACES.items():       # two cabins, exactly alike. They stand still
    for name in ('Deck', 'Cabin', 'Trim', 'Seats', 'Lights', 'Hull', 'Rubber', 'Glass', 'Lights_Front'):
        if name == 'Lights' and end == 'B':
            continue
        a = stay(p.single(f'Line_Cabin_{end}_{name}', f'SM_Maglev_{name}', x, y, z, folder='Train', only_seen=name in ('Trim', 'Lights', 'Hull', 'Rubber', 'Glass', 'Lights_Front')))
        a.static_mesh_component.set_editor_property('cast_shadow', name in ('Trim', 'Seats'))          # as in place_ring.py
        if name.startswith('Lights'):
            cabin_lamps.append(a)
    # What its lamps throw ahead, at the end one walks up to: in the first station the back, in the last one the front
    out = -1 if end == 'A' else 1
    ahead = (f'Line_Cabin_{end}_Ahead', x + out * 668, y, z + train_kit.LAMP_AT, (x + out * 1700, y, z - 190), 55, 1500, 36, 6, False, (255, 232, 200))
    if end == 'A':
        cabin_lamps.append(stay(p.spot(*ahead)))
    else:
        moves('B', p.spot(*ahead))
    if end == 'B':
        # On the bridge the cabin is dark, so that the lit tower is what one sees. Only the train itself can switch these lamps, and not during a ride. So they hang on a
        # mover that is hidden at its end, 1 cm higher, together with all that hangs on it
        up = p.mover('Line_Cabin_Lamps', 'SM_Maglev_Lights', x, y, z, (0, 0, 1), 1.0e6, sounds=None, hide_at_end=True, loop_sound='None', start_sound='Button', stop_sound='None')
        leaf = up.get_editor_property('moving_mesh')
        leaf.set_editor_property('cast_shadow', False)
        quiet(leaf)
        cabin_lamps.append(up)
        dark, bright = (ride_time(way) - ride_time(CHANGE) for way in (BRIDGE_AT * LENGTH - 1500, BRIDGE_AT * LENGTH + kit.CHASM - 1000))
        p.trigger('Line_Cabin_Dark', x - 360, x + 360, y - 150, y + 150, z - 30, z + 240, [(L('Line_Cabin_Lamps'), ACT.MOVE_TO_END, dark), (L('Line_Cabin_Lamps'), ACT.MOVE_TO_START, bright)])
    for i, dx in enumerate((-190, 190)):
        a = stay(p.lamp(f'Line_Cabin_{end}_{i}', x + dx, y, z + 205, CABIN_LIGHT, 620, strip=0, color=CANDLE))
        cabin_lamps.append(p.attach(a, up) if end == 'B' else a)
    p.lever('Lever_Train' if end == 'A' else 'Lever_Train_B', x + train_kit.CABIN_X, y + 104, z + 115, 180, [(L('Line_Train'), ACT.TOGGLE, 0)], once=False)
    p.reflection(f'Line_Cabin_{end}', x, y, z + 150, 420)
    stay(p.sound(f'Line_Cabin_{end}', 'Hum_Loop', x, y, z + 225, 0.16, 700, 0.9))

# Station A: 44 m of platform. The last lamp gives power to the train
part('A', 'Station', 'SM_Line_Station', solid=True)
part('A', 'Station_Metal', 'SM_Line_Station_Metal', solid=True)
for i, x in enumerate(kit.LAMPS):           # each wakes when one stands at the one before. The last has no light of its own, the one at the train door is there
    row = p.light_row(f'Line_Lamps_{i + 1}', [(TX + x, TY + kit.BACK + 7, F + kit.LAMP_Z, 90), (TX + x, TY + kit.ST_FAR - 7, F + kit.LAMP_Z, -90)][:1 if i == kit.BAY else 2], fix=None, dead=False, length=150, high=0.7,
                      interval=0.5, max_lights=int(i < 4), light_intensity=19, light_radius=1800.0, **({'power_sound': 'Power_Up'} if i in (0, 4) else {}))
    scenery['A'].append(row)                # its lamps hang on the station, so they leave with it
    on = [(L(f'Line_Lamps_{i + 1}'), ACT.POWER_ON, 0.2)] + ([(L('Line_Train'), ACT.POWER_ON, 1.6)] if i == 4 else [])
    p.trigger(f'Line_Wakes_{i + 1}', TX + x - 940, TX + x + 260, (WY - 180) if i == 0 else TY + kit.BACK, TY + kit.EDGE, F - 20, F + 300, on)
# The way on: a warm lamp in the frame at the train door. It burns before the station wakes, so there is something to walk to
DOOR_Y = train_kit.RAIL_Y
part('A', 'Strip_Door', 'SM_LightStrip_Warm', 0, DOOR_Y, 263, 90, scale=(0.8, 0.33, 0.5))
shine('A', 'Light_Door', 0, DOOR_Y - 14, 238, 26, 1150)
# Behind the fallen wall cold light comes down through a hole in the ceiling. Its lamp hangs far up in the shaft, what it hits throws a little back into the hall
BX, BY = kit.BEAM[:2]
AIM = (kit.LAMPS[kit.BAY] + 345, 975, -90)
part('A', 'Strip_Bay', 'SM_LightStrip', BX, BY, 1925, 90, scale=(2, 0.96, 0.8))          # from wall to wall of the shaft
moves('A', p.spot('Line_A_Light_Bay', TX + BX, TY + BY, F + 1890, tuple(a + b for a, b in zip((TX, TY, F), AIM)), 2300, 2700, 12, 6, shadows=False, color=COLD))
shine('A', 'Light_Bay_Back', kit.LAMPS[kit.BAY] - 60, 1650, 300, 42, 2100, color=COLD)
moves('A', p.haze('Line_Bay_Beam', TX + (BX + AIM[0]) / 2, TY + (BY + AIM[1]) / 2, F + 780, 165, 165, 1250, [7.5 * v for v in HAZE], 0.0, 0.45, 2.0))
moves('A', p.haze('Line_Bay_Dust', TX + AIM[0], TY + AIM[1] + 60, F - 60, 420, 330, 190, [3.4 * v for v in HAZE], 0.0, 0.6))
moves('A', p.haze('Line_Bay', TX + kit.LAMPS[kit.BAY], TY + 2500, F + 60, 1300, 620, 760, [4.5 * v for v in HAZE], 0.0))
moves('A', p.haze('Line_Bay_Far', TX + kit.LAMPS[kit.BAY] + 100, TY + 3000, F + 150, 900, 420, 800, [4.0 * v for v in HAZE], 0.0))
for name in ('SM_Crate_Wood', 'SM_Crate_Wood_Bands'):       # somebody waited here
    part('A', name[3:], name, 270, -690, 0, 77, solid=name == 'SM_Crate_Wood').static_mesh_component.set_editor_property('cast_shadow', True)
part('A', 'Stool', 'SM_Stool', 352, -668, 0, 20, solid=True).static_mesh_component.set_editor_property('cast_shadow', True)
for i in range(kit.PIECES_A):
    part('A', f'Tunnel_{i}', 'SM_Maglev_Tunnel', kit.TUNNEL_A + i * train_kit.PIECE)
for name in ('Works', 'Works_Molten', 'Works_Sparks'):      # a foundry, see line_works.py
    part('A', name, f'SM_Line_{name}', kit.MOUTH_A - kit.WORKS)
for i, (x, kind, way) in enumerate(kit.line_works.stations()):          # what pours shines into the train while it passes
    if kind == 'pour':
        shine('A', f'Works_Pour_{i}', kit.MOUTH_A - kit.WORKS + x + 1300 * way, 2500, -500, 420, 4300, color=(255, 138, 52))

# Station B: bridge, one piece of tunnel, vault
part('B', 'Chasm', 'SM_Line_Chasm', kit.CHASM_B)
for i in range(round(kit.CHASM / train_kit.PIECE)):
    part('B', f'Bridge_{i}', 'SM_Line_Bridge', kit.CHASM_B + i * train_kit.PIECE)
TOWER_X = kit.CHASM_B + kit.TOWER
part('B', 'Tower', 'SM_Line_Tower', TOWER_X)
o = TRAIN_B
# Its lift goes up and down all the time. The mover is scenery like the tower, so it passes the train together with it
low, high = kit.LIFT_Z
lift = p.mover('Line_B_Tower_Lift', 'SM_Line_Lift', o[0] + TOWER_X + kit.LIFT_X, o[1] + kit.TOWER_Y[1] - kit.LIFT_OUT - 127, o[2] + low, (0, 0, high - low), 290, sounds=None,
               cycle_pause=2.5, cycle_ramp=2.5, cycle_shift=0.1, loop_sound='None', start_sound='None', stop_sound='None')
lift.root_component.set_mobility(MOVABLE)
quiet(lift.get_editor_property('moving_mesh'))
moves('B', lift)
# Air behind both shafts, so that they are black in front of it: cold on both sides, and warm where the fire of the gate shines into it
x, y, z = kit.FORGE
moves('B', p.haze('Line_Tower_Warm', o[0] + TOWER_X + x - 100, o[1] + y - 300, o[2] + z + 420, 1500, 900, 1150, (0.0300, 0.0140, 0.0050), 0.0, -1.0))
moves('B', p.haze('Line_Tower_Back', o[0] + TOWER_X, o[1] + kit.TOWER_Y[1] + 8000, o[2] + 1500, 11000, 3200, 13000, (0.0100, 0.0150, 0.0200), 0.0, 0.0))
moves('B', p.haze('Line_Tower_Cold', o[0] + TOWER_X, o[1] + kit.TOWER_Y[-1] - 25000, o[2] + 600, 44000, 15000, 30000, (0.0050, 0.0074, 0.0098), 0.0, 0.0))     # wide and faint: it is seen from far away
# The space on both sides, without an end: light at +Y, dark and deep at -Y. It is only there during the ride, see Area_line_space
for name in ('Space_Light', 'Space_Dark', 'Sky'):
    part('B', name, f'SM_Line_{name}', kit.CHASM_B)


def builds(name, mesh, at, offset, speed, shift, scale=None):
    """Something out there that is still at work, slowly and for ever. `at`: meters from the beginning of the bridge, `offset`: cm."""
    a = p.mover(f'Line_B_Space_{name}', mesh, o[0] + kit.CHASM_B + 100 * at[0], o[1] + 100 * at[1], o[2] + 100 * at[2], offset, speed, sounds=None, scale=scale,
                cycle_pause=5.0, cycle_ramp=5.0, cycle_shift=shift, loop_sound='None', start_sound='None', stop_sound='None')
    a.root_component.set_mobility(MOVABLE)
    quiet(a.get_editor_property('moving_mesh'))
    return moves('B', a)


fx, fy, fz = kit.FRAME
builds('Hoist', 'SM_Line_Hoist', (fx + 26, fy - 24, fz + 114), (0, 0, 9500), 230, 0.55)          # sets a block onto the skeleton
builds('Hoist_Far', 'SM_Line_Hoist', (520, 1240, 92), (21000, 0, 0), 420, 0.2, (1.8, 1.8, 1.3))                     # carries one along below the layer
builds('Climber', 'SM_Line_Climber', (kit.RISER[0] + 6, kit.RISER[1] - 50, -150), (0, 0, 27000), 520, 0.30)
builds('Float', 'SM_Line_Float', (*kit.WELL, 62), (0, 0, -24000), 480, 0.97)
# Light falls through the hole in the layer above (`hole` in space_light() of the kit): (x, y, width, height of foot and head, brightness, a number that makes it different), in meters.
# The mesh belongs to `dawn`, where one sees more of it
for i, (x, y, wide, foot, head, power, seed) in enumerate(((540, 1260, 420, -330, 290, 0.55, 0.21), (270, 940, 130, -330, 275, 0.70, 0.66), (820, 1020, 200, -330, 280, 0.60, 0.38))):
    beam = p.single(f'Line_B_Space_Beam_{i}', 'SM_Dawn_Beam', o[0] + kit.CHASM_B + 100 * x, o[1] + 100 * y, o[2] + 100 * foot, -90, 0, (1, wide, head - foot), (power, seed), folder='Mechanisms')
    beam.set_actor_rotation(unreal.Rotator(roll=8.0, pitch=0.0, yaw=beam.get_actor_rotation().yaw), False)
    moves('B', beam)
crane = p.drifter('Line_B_Space_Crane', 'SM_Line_Jib', o[0] + kit.CHASM_B + 100 * kit.CRANE[0], o[1] + 100 * kit.CRANE[1], o[2] + 100 * (kit.CRANE[2] + 26), yaw=200, turn=1.1)     # one turn in five and a half minutes
crane.root_component.set_mobility(MOVABLE)
moves('B', crane)
part('B', 'Tunnel', 'SM_Maglev_Tunnel', kit.TUNNEL_B - train_kit.PIECE)
WET = p.to_map(0, 0, TRAIN_B[2] + kit.VAULT_LOW + 96)[2]    # up to here the plaster is dark: water once stood higher
part('B', 'Vault', 'SM_Line_Vault', solid=True, data=(WET, 1.0, 0.0))
part('B', 'Vault_Metal', 'SM_Line_Vault_Metal', solid=True)
part('B', 'Water', 'SM_Water_Disc', 0, kit.VAULT_Y, kit.WATER, scale=(kit.BASIN / 1001, kit.BASIN / 1001, 1))
part('B', 'Drops', 'SM_Drops', 0, kit.VAULT_Y, 2900, scale=(0.8, 0.8, 1))
part('B', 'Boat', 'SM_Paper_Boat', 500, kit.VAULT_Y + 520, kit.WATER - 0.8, 38)     # the second trace of a person
for i, x in enumerate((-1100, 1100)):
    part('B', f'Strip_{i}', 'SM_LightStrip_Warm', x, kit.BACK + 14, kit.LAMP_Z, 90, scale=(1, 0.4, 0.7))
    shine('B', f'Light_{i}', x, kit.BACK + 46, kit.LAMP_Z, 13, 1150)
part('B', 'Mound', 'SM_Line_Mound', solid=True)
for i, (a, dead) in enumerate(((40, True), (150, False), (210, True), (270, False), (310, True))):      # on fields of the round wall that have no rib. Most have failed
    t = math.radians(a)
    part('B', f'Strip_Round_{i}', 'SM_LightStrip_Dead' if dead else 'SM_LightStrip', (kit.VAULT_R - 24) * math.cos(t), kit.VAULT_Y + (kit.VAULT_R - 24) * math.sin(t),
         kit.VAULT_LOW + (250, 262, 244, 250, 256)[i], a + 180, scale=(1, 0.36, 0.5))
# The only warm light down here is at the way out: above it and in the room behind it
MID = (kit.OUT_X[0] + kit.OUT_X[1]) / 2
part('B', 'Strip_Gate', 'SM_LightStrip_Warm', kit.VAULT_R - 8, kit.VAULT_Y, kit.VAULT_LOW + 386, scale=(1, 0.6, 0.8))
shine('B', 'Light_Gate', kit.VAULT_R - 62, kit.VAULT_Y, kit.VAULT_LOW + 372, 30, 1500)
part('B', 'Strip_Out', 'SM_LightStrip_Warm', MID, kit.VAULT_Y, kit.VAULT_LOW + kit.OUT_TOP - 8, scale=(1, 0.3, 0.6))
shine('B', 'Light_Out', MID, kit.VAULT_Y, kit.VAULT_LOW + kit.OUT_TOP - 44, 14, 900)
for i, yaw in enumerate((0, 90)):           # cold light at the end of the shaft, far above the basin
    part('B', f'Strip_Eye_{i}', 'SM_LightStrip', 0, kit.VAULT_Y, 3288 - 3 * i, yaw, scale=(3, 1.2, 0.6))
moves('B', p.spot('Line_B_Light_Eye', o[0], o[1] + kit.VAULT_Y, o[2] + 3200, (o[0], o[1] + kit.VAULT_Y, o[2]), 2600, 4600, 14, 10, shadows=False, color=PALE_TEAL))
# What the wet stone gives back. One soft light in the middle reaches the wall, its ribs and the rim of the basin all around
shine('B', 'Light_Wet', 0, kit.VAULT_Y, 330, 90, 3600, color=TEAL)
moves('B', p.haze('Line_Eye', o[0], o[1] + kit.VAULT_Y, o[2] + 350, 390, 390, 2600, (0.0100, 0.0195, 0.0205), 0.35))
# Where the shaft of light ends: a bright disc on the black water, with rings around what falls
moves('B', p.haze('Line_Disc', o[0], o[1] + kit.VAULT_Y, o[2] + kit.WATER + 6, 830, 830, 14, (0.0260, 0.0520, 0.0540), 0.0))
for i, (a, away, size) in enumerate(((24, 640, 0.8), (98, 600, 0.95), (171, 655, 0.7), (236, 620, 0.9), (305, 640, 0.75))):
    t = math.radians(a)
    part('B', f'Rings_{i}', 'SM_Drain_Rings', away * math.cos(t), kit.VAULT_Y + away * math.sin(t), kit.WATER + 1.3 + 0.2 * i, 70 * i, scale=(size, size, 1))

# What one hears of it through the windows: the machines of the hall, open air on both sides of the bridge, and the tower at work
moves('A', p.sound('Line_Works', 'Works_Loop', TX + kit.MOUTH_A - kit.WORKS / 2, TY + 3300, F - 800, 0.9, 20000, 0.7))
for i, x in enumerate((17000, 50000)):
    moves('B', p.sound(f'Line_Bridge_{i}', 'Wind_Open_Loop', o[0] + kit.CHASM_B + x, o[1] + 9000, o[2] + 1500, 0.9, 45000, 0.7 + 0.12 * i))
moves('B', p.sound('Line_Tower', 'Works_Loop', o[0] + TOWER_X, o[1] + 6000, o[2], 1.0, 22000, 0.85))

train = p.spawn(unreal.StratumMaglev, 'Line_Train', f'{p.tag}/Mechanisms', *TRAIN)
p.put(train, length=float(LENGTH), speed=SPEED, acceleration=ACCELERATION, soft_time=SOFT_TIME, tunnel_piece=float(train_kit.PIECE), tunnel_mesh=p.mesh('SM_Maglev_Tunnel'),
      mouth_mesh=p.mesh('SM_Maglev_Mouth'), door_mesh=p.mesh('SM_Maglev_Door'), ride_sound='Maglev_Loop', ride_volume=0.8, depart_sound='Maglev_Start', arrive_sound='Maglev_Stop',
      door_sound='Door_Loop', door_stop_sound='Door_Stop', real_places=True, powered=False, only_with_power=cabin_lamps,
      fast_tunnel_mesh=p.mesh('SM_Maglev_Tunnel_Fast'), fast_pieces=FAST)

# --- 5. The end: a last small room out of sight of the train -----------------------------------------------------------------

XB = TRAIN_B[0]
ROOM = XB + MID
door = p.door('Line_Door', XB + kit.OUT_X[1] + 85, 0, 0, 0, areas=['line', 'drain'], stays=True)
ball = p.sphere('Sphere_Line', ROOM + 130, kit.OUT_Y, 0, -90, view=0)
behind['B'] += [door, ball]                 # they stand where they are while the vault comes, so they only show once it is there
p.ending('Ending_2', XB - kit.VAULT_R, EXIT - 60, -kit.VAULT_R, 1000, -40, 400, 'Below, water is still falling.')

moves('B', p.stream('Line_B_Stream', 10, ((871050, 9000, -2200), (885050, 13450, 300), (899050, 11450, 1500), (912050, 9000, 200)), power=1.4, speed=12))          # beside the bridge, only to look at
for end, mouth in (('A', kit.MOUTH_A), ('B', kit.MOUTH_B)):
    station = unreal.StratumMaglevStation()
    away = [b - a for a, b in zip(TRAIN, PLACES[end])]
    for key, value in (('scenery', scenery[end]), ('behind', behind[end]), ('placed', unreal.Vector(*away)), ('tunnel_at', float(mouth)), ('glow', unreal.LinearColor(0, 0, 0, 1))):
        station.set_editor_property(key, value)
    p.put(train, **{f'station_{end.lower()}': station})

# --- 6. Light, sound -----------------------------------------------------------------------------------------------------------

p.wall_lamp('Balcony', 100, 360, 250, 0, 14, 1200, 110, trail=True)
p.post_lamp('Stair', 660, -1330, F, 90, 15, 1300, trail=True, reach=900)
p.wall_lamp('Lane', 620, HY0, F + 235, 90, 16, 1300, 140, trail=True, reach=1500)
p.wall_lamp('Exit', HX, slot(WAY_OUT), F + 455, 180, 16.2, 1900, 190, color=COLD)
for side in (-1, 1):                        # its frame of light can be seen from the balcony, above the roofs
    p.wall_lamp(None, HX, slot(WAY_OUT) + side * 215, F + 190, 180, length=200, slope=90, color=COLD)
for i, (x, y, strong) in enumerate(((900, -760, 24), (1695, 1130, 26), (1695, -1850, 24), (2445, -80, 26), (2445, -1710, 24), (3245, -1000, 24))):
    # Cold and low above the platforms, between the trusses: the wagons get an edge of light, and from above one sees where one can stand
    p.ceiling_lamp(f'Yard_{i}', x, y, 100, 0, strong, 1350, 170, gap=690 - 24 * (i % 3), color=COLD)
# Lamps in the edges of the platforms: they shine across the gaps onto wheels, rails and what carries them
for i, (lane, y, side, real) in enumerate(((1, 300, 1, True), (1, -1000, -1, False), (2, -1500, 1, False), (2, -2400, 1, True), (3, slot(WAY_OUT) - REACH, -1, True))):
    x, z = sum(LANES[lane]) / 2, F - (18 if lane < 3 else 90)               # the last one lies below the end of the drawbridge
    p.add('Light', 'SM_LightStrip', x, y + side * 5, z, yaw=90, scale=(1, 0.5, 0.7))
    if real:
        p.lamp(f'Line_Edge_{i}', x, y + side * 70, z - 42, 24, 1050, strip=0, color=COLD)
p.wall_lamp('Hall_End', 3835, CY0, F + 215, 90, length=110, light=False, trail=True, reach=900)
p.ceiling_lamp('Shed_Wagon', 5610, 2140, STOP - 300, 90, 30, 1500, 170, gap=300, color=COLD)
p.ceiling_lamp('Shed_End', 7760, 1900, STOP - 300, 0, 24, 1400, 150, gap=330, color=COLD)
p.lamp('Line_Shed_Heap', BULK[0] - 40, BULK[1] + 40, BULK[2] + 300, 26, 1050, strip=0)     # all the lamps in the wagon together
p.wall_lamp('Stairs', WX0, 2400, G + 120, 0, 14, 1100, 130, trail=True, reach=800)
for i, (x, y) in enumerate(((1695, -4350), (3560, -4900), (2445, -5900), (4690, -6100), (1695, -7500), (3560, -8100))):      # masts between the tracks outside
    high = F + (560, 720, 610, 660, 580, 700)[i]
    p.block('Yard/Masts', x - 13, x + 13, y - 13, y + 13, PIT, high, collide=False)
    p.block('Yard/Masts', x - 105, x + 105, y - 8, y + 8, high - 30, high - 18, collide=False)
    p.add('Light', 'SM_LightStrip', x, y, high - 37, yaw=90, scale=(0.9, 0.5, 0.6))
    p.haze(f'Line_Mast_{i}', x, y, high - 60, 210, 210, 170, [2.6 * v for v in HAZE], 0.0, -2.0)
for x, y, up, size in ((2050, -8650, 600, 0.7), (4250, -8950, 640, 0.6), (3050, -9300, 520, 0.45)):         # the last ones are only small lights
    p.block('Yard/Masts', x - 11, x + 11, y - 11, y + 11, PIT, F + up, collide=False)
    p.add('Light', 'SM_LightStrip', x, y, F + up - 30, yaw=90, scale=(0.9, 0.5 * size, 0.6 * size))
p.haze('Line_Pit', 2070, -350, PIT + 700, 1700, 3000, 900, HAZE, 0.0, 0.5)
p.haze('Line_Pit_Far', 3000, -5700, PIT + 800, 3000, 2500, 1100, [2.4 * v for v in HAZE], 0.0, 0.4)
p.haze('Line_Far', 2900, END + 900, 250, 5800, 3600, 4500, [6.4 * v for v in HAZE], 0.0)                    # the end of the hall is only light
p.haze('Line_Above', 2000, -500, 1950, 1200, 3200, 1330, [4.5 * v for v in HAZE], 0.0)                         # and so is its top, the lifted wagon hangs in front of it
p.haze('Line_Air_Far', HX + 60, -900, F + 560, 260, 2500, 560, [2.0 * v for v in HAZE], 0.0)                 # in front of the last wall

p.sound('Line_Yard', 'Works_Loop', 2070, -350, PIT + 400, 0.7, 6000, 0.8)
p.sound('Line_Chains', 'Chains_Loop', *HOOK, 0.45, 3200, 0.9)
p.sound('Line_Outside', 'Wind_Open_Loop', R3, OUTSIDE - 300, F + 100, 0.6, 2600, 0.8)
p.sound('Line_Station', 'Fan_Loop', WX0 + 120, 2300, F + 250, 0.25, 1800, 0.7)
p.sound('Line_Lamps', 'Hum_Loop', *BULK[:2], BULK[2] + 150, 0.3, 1200, 1.2)
stay(p.sound('Line_Vault', 'Cistern_Loop', XB, 0, 200, 0.9, 3600))
p.reflection('Line_Yard', 1900, -350, F + 260, 3200)
p.reflection('Line_Shed', 6200, 1900, F + 420, 2300)
p.reflection('Line_Station', TX - 1600, TY - 480, F + 200, 1900)
p.reflection('Line_Vault', XB, 300, 220, 2600)

# --- 7. Zones -------------------------------------------------------------------------------------------------------------------

p.fall_zone('Line_Fall', 1100, WIDE, END, HY1, PIT - 50, F - 230, (900, slot(START), F), 0)
p.here(-300, WX0 - 440, OUTSIDE, HY1 + 100, PIT - 100, TOP + 100, 'yard')
# Not with `drain`: its pipe lies across the tunnel of the second cabin. A place stays 4 s longer than it is needed, and in these one saw the pipe on the tracks. The yard has loaded it, so it
# is in the memory when the player steps out
p.here(WX0 - 440, 12000, SY0 - 100, TY + 300, F - 400, STOP + 60, 'station', without=('drain',))
# The second cabin is in none of these: on the bridge nothing of the next places may be loaded, one would see it. It loads when the player steps out
ZY = TRAIN_B[1] - 172
p.here(XB - 1700, EXIT + 300, -kit.VAULT_R - 100, ZY, -300, 1500, 'vault')
# It reaches back over the whole bridge, where nobody can be except the camera of the benchmark
BRIDGE_X = XB + kit.CHASM_B
ride = p.zone_box(unreal.StratumZone, 'Line_Zone_Ride', 'Zones', BRIDGE_X, XB + 420, ZY, TRAIN_B[1] + 172, TRAIN_B[2] - 60, TRAIN_B[2] + 300)
ride.set_editor_property('zone_name', 'ride')
# The bridge, its two walls and the tower stand in the first horizon of `dawn`, so they only show for somebody in this place
for a in scenery['B']:
    if a.get_actor_label().startswith(('Line_B_Chasm', 'Line_B_Bridge', 'Line_B_Tower', 'Line_B_Stream', 'Haze_Line_Tower')):
        a.tags = [*a.tags, 'Far_Line']
hall = p.spawn(unreal.StratumLoadArea, 'Area_line_hall', f'{p.tag}/Mechanisms')
p.put(hall, far_tag='Far_Line')
p.link(hall, zones=[L(z) for z in p.zones] + [L('Line_Zone_Ride')])
# The open space is 5 km wide and lies around the next places, so it is only there during the ride. Their mechanisms are always in the map. They would hang in the air
# beside the bridge, so they are gone for that time: they are what stands in for this space
for a in scenery['B']:
    if a.get_actor_label().startswith(('Line_B_Space', 'Line_B_Sky')):
        a.tags = [*a.tags, 'Far_Line_Space']
space = p.spawn(unreal.StratumLoadArea, 'Area_line_space', f'{p.tag}/Mechanisms')
p.put(space, far_tag='Far_Line_Space')
p.link(space, zones=[L('Line_Zone_Ride')])
for name, info in place_lib.strata.PLACES.items():
    if info['at'][0] > 5000 and name != 'drain':        # that one hides them by itself, see areas() in place_lib.py
        a = p.spawn(unreal.StratumLoadArea, f'Area_line_without_{name}', f'{p.tag}/Mechanisms')
        p.put(a, stand_in_tag=f'P_{name}')
        p.link(a, zones=[L('Line_Zone_Ride')])
p.mood('Yard', 0, HX + 50, OUTSIDE, HY1, PIT, TOP, fog_density=0.0035, fog_z=PIT, ambient_intensity=0.14)
p.mood('Station', HX + 50, 12000, SY0 - 60, TY + 400, F - 400, STOP + 60, ambient_intensity=0.10)
# The same as at the station, the change of cabins must not show. Only the fog is gone: the mist outside is in the material, and the fog would lie over it as one gray
p.mood('Ride', BRIDGE_X, XB + 420, ZY, TRAIN_B[1] + 400, TRAIN_B[2] - 100, TRAIN_B[2] + 400, ambient_intensity=0.10, fog_density=0.0001)
p.mood('Vault', XB - 1700, EXIT, -kit.VAULT_R - 100, ZY, -100, 3600, fog_density=0.004, fog_color=(0.006, 0.013, 0.014), fog_glow=(0.012, 0.028, 0.030),
       ambient_intensity=0.20, ambient_color=(120, 200, 205))

# --- 8. The route: on foot through the yard ------------------------------------------------------------------------------------------

L0, L1, L2, L3 = 900, 1695, 2445, 3245


def pull(i, end):
    x, y, yaw = LEVER_AT[i]
    p.go('walk', x + 95 * round(math.cos(math.radians(yaw))), y + 95 * round(math.sin(math.radians(yaw))), F)
    p.go('use', f'Lever_Wagon_{i + 1}')
    return lambda: p.go('wait', f'Line_Row_{i + 1}', end)


p.go('walk', 260, 0, 0)
p.go('walk', 330, 520, 0)
p.go('expect', 'Sphere_Yard')
p.go('walk', 545, 790, 0)
p.go('shot', '03_Garden', 15, -34)
p.go('walk', 400, 420, 0)
p.go('walk', 400, 245, 0)
p.go('shot', '01_Model', 0, -32)
p.go('walk', 395, 60, 0)
p.go('walk', 545, 50, 0)
p.go('shot', '02_Yard', -8, -11)
p.go('walk', 420, -385, 0)
p.go('walk', 420, -1500, F)
p.go('walk', L0, slot(4), F)
p.go('walk', L1, slot(4), F)
p.go('walk', 2300, slot(4), F)
p.go('walk', 2530, slot(4), F)               # around the stand
arrived = pull(1, 1)                        # row 2
p.go('walk', 2610, -1800, F)                # beside it, one sees the open wagon come
p.go('sleep', WARN + 0.35 * TIME)
p.go('shot', '04_RowMoves', 158, 3)
arrived()
p.go('walk', 2530, slot(4), F)
p.go('walk', L1, slot(4), F)
p.go('walk', L1, slot(5), F)
p.go('walk', 2300, slot(5), F)
arrived = pull(2, 1)                        # row 3 goes out
arrived()
p.go('turn', 'Line_Lean', 1)
p.go('walk', R3, slot(5), F)                # a look into the porch: two barred doors, one lamp
p.go('walk', 2445, slot(5), F)
p.go('walk', L1, slot(5), F)
p.go('walk', L1, slot(4), F)
p.go('walk', L0, slot(4), F)
p.go('walk', L0, slot(1), F)
p.go('walk', 1560, slot(1), F)              # through the garden
p.go('walk', 1560, LEVER_AT[0][1] + 95, F)
pull(0, 1)()                                # row 1: the garden goes to the next platform
p.go('wait', 'Line_Door_Home', 1)
p.go('walk', 1560, LEVER_AT[0][1] + 95, F)
p.go('walk', 1560, slot(1), F)
p.go('walk', L0, slot(1), F)
p.go('walk', L0, slot(2), F)
p.go('walk', L1, slot(2), F)                # through the garden again, on the way to somewhere else
p.go('walk', L1, slot(3), F)
p.go('walk', L2, slot(3), F)
p.go('walk', R3 - 30, slot(3), F)
p.go('shot', '05_Home', 50, -8)
p.go('walk', R3 - 25, slot(3) - 330, F)
p.go('walk', R3, slot(3) - 450, F)
p.go('walk', R3, slot(5), F)
p.go('walk', R3, slot(6), F)
t = math.radians(kit.LAST[2])
p.go('walk', LX + 95 * math.cos(t), LY - kit.PITCH + 95 * math.sin(t), F)
p.go('use', 'Lever_Wagon_4')                # the last push, from here on one rides
p.go('sleep', WARN + 3.6)
p.go('shot', '06_LastPush', -83, -6)
p.go('wait', 'Line_Row_3', 0)
p.go('gone', f'Line_Drop_{FALLING - 1}')
p.go('walk', R3 - 30, LY + 60, F)
p.go('shot', '07_TracksRunOn', -90, -4)
p.go('wait', 'Line_Door_Porch', 1)
p.go('walk', R3, LY + 200, F)
p.go('walk', R3, slot(4), F)
p.go('walk', L3, slot(4), F)
p.go('walk', L3, 150, F)                    # it comes down by itself meanwhile
p.go('sleep', 0.7)
p.go('shot', '07a_Drawbridge', 90, 3)
p.go('turn', 'Line_Drawbridge', 1)
p.go('walk', L3, 1100, F)
p.go('walk', L3, slot(0), F)
p.go('walk', 3400, slot(0), F)
p.go('walk', 4700, slot(0), F)
p.go('walk', 5000, 1700, F)
p.go('walk', 6350, 1700, F)                 # below the hanging wagon
p.go('walk', 7500, 1900, F)
p.go('walk', 8100, 2300, F)
p.go('walk', 8100, 2612, F)
p.go('walk', GX - 60, 2612, G)
p.go('walk', 6900, 2560, G)
p.go('shot', '08_LampWagon', -100, -22)
p.go('walk', 4540, 2600, G)
p.go('walk', 4540, slot(0), G)
p.go('walk', 4180, slot(0), G)
p.go('walk', 4180, 2840, F)
p.go('walk', 4180, 3380, F)
for x in (kit.LAMPS[1], kit.LAMPS[2]):
    p.go('walk', TX + x, 3380, F)
p.go('sleep', 1.0)
p.go('shot', '09_StationBay', 38, 3)
p.go('walk', TX + kit.LAMPS[3], 3380, F)
p.go('walk', TX, 3380, F)
p.go('sleep', 2.5)
p.go('walk', TX, TY, F)
p.go('walk', TX + 290, TY + 100, F)
p.go('use', 'Lever_Train')
p.go('walk', TX, TY + 66, F)                # at the window in the middle: 45 to 135 degrees are free of posts
p.go('train', 'Line_Train', round(HALL_AT + 0.45 * kit.WORKS / LENGTH, 4))
p.go('shot', '10_Works', 90, 4)
p.go('train', 'Line_Train', round((CHANGE - 1.2 * train_kit.PIECE) / LENGTH, 4))
p.go('shot', '10b_OnlyALine', 50, 2)
p.go('train', 'Line_Train', round(BRIDGE_AT + 9000 / LENGTH, 4))
p.go('sleep', 0.5)
p.go('walk', XB + 235, TRAIN_B[1] - 70, TRAIN_B[2])        # in the second cabin now, at the window beside the door
p.go('train', 'Line_Train', round(BRIDGE_AT + 22000 / LENGTH, 4))
p.go('walk', XB, TRAIN_B[1] + 66, TRAIN_B[2])
for name, ahead, yaw in (('11_OnTheBridge', 25000, 90), ('12_TowerBeside', 500, 90)):
    p.go('train', 'Line_Train', round(BRIDGE_AT + (kit.TOWER - ahead) / LENGTH, 4))
    p.go('shot', name, yaw, 6)
p.go('train', 'Line_Train', 1)
p.go('walk', XB, TRAIN_B[1] - 330, TRAIN_B[2])
p.go('walk', XB, TRAIN_B[1] + kit.BACK + 60, TRAIN_B[2])
p.go('shot', '13_Vault', -72, -10)
p.go('walk', XB, TRAIN_B[1] + kit.BACK - kit.STAIR[1] - 50, 0)
p.go('walk', XB + 1130, 760, 0)
p.go('walk', XB + 1480, 130, 0)
p.go('shot', '14_VaultBack', 160, 8)
p.go('walk', ROOM - 60, 0, 0)
p.go('walk', ROOM + 60, 40, 0)
p.go('expect', 'Sphere_Line')
p.go('wait', 'Line_Door', 1)
p.go('walk', EXIT - 50, 0, 0)

p.bench('440_LineYard', 545, 50, 165, -8, -11)
p.bench('441_LineRows', L2, 300, F + 165, -135, 0)
p.bench('446_LineGarden', L0 + 230, slot(1), F + 165, 0, 4)
p.bench('442_LineStation', TX - 3700, TY - 330, F + 165, 0, 2)
p.bench('443_LineVault', XB, TRAIN_B[1] + kit.BACK + 60, TRAIN_B[2] + 165, -90, -8)
p.bench('469_LineWorks', TX + kit.MOUTH_A - 0.55 * kit.WORKS, TY + 66, F + 165, 90, 4)          # the foundry as it stands before the ride: later it moves past, and the player stays where the train is
p.bench('444_LineOut', ROOM - 700, 200, 165, 150, 8)
p.bench('445_LineBridge', BRIDGE_X + 33000, TRAIN_B[1] + 66, TRAIN_B[2] + 165, 74, 3)        # the open side, the tower comes into view at the left edge
RESULT = p.finish()
RESULT['yard'] = f'{FOOT} pulls on foot, {RIDING} with riding, {len(found)} mistakes'
