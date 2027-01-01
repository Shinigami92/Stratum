"""Stratum 3, the cistern: a round lake 120 m across below a dome, a slim tower in its middle. Three controls let the water out: 5 m, 7 m, and then 28 m in 45 s.
What comes out of it is the way. Units are cm, own coordinates. Needs build_kit_cistern.py.

      floor   what                                                                                           comes free with
          0   entrance (180 degrees), first ledge 135 to 255, the crank at 243, the loop stair at 250, Door_Lake at 253.75, which only opens from the top of `spiral`
       -500   ring 1, 127 down to -20: a gap to jump, the valve room behind the mains, the chain at -8        Crank_Valve_1
      -1200   ring 2, 321 to 246, the bridge at 270, the loop stair back to the first ledge                   Chain_Valve_2
          0   balcony of the tower: Sphere_Tower, the lookout towards the plug (225 degrees) with Lever_Plug. From here one sees the hall come up
      -2167   ledge A below the entrance, 227 to 137, into the drowned rooms                                  Lever_Plug
      -3133   ledge B, 127 to 112
      -4100   floor of the drowned hall, the hole of the plug
      -4800   the sump below it, exit at (7000, -6200). Just before it the vault is broken open: a ledge over the water without end (V9, place_basin.py). From its balcony
              two stairs lead down to a landing stage at -5767, a side way of 40 m and back

Angles are seen from the middle of the lake: 0 is +X, 90 is +Y. One degree on a ledge is one meter. The way always goes on with falling angles.

The water is three movers inside each other, one for each control. Each one only knows its own start and end, so it is right after loading by itself.
Below the surface lies a disc that nobody sees (SM_Water_Catch). It ends every fall into the water within half a second, and the zones bring the player back to
a floor that is dry for sure. No stair can be used before the water has left it: a gate at its head opens last.

Lever_Plug: winch and plug at once, water and whirl after 2 s. Four rows of lamps come on when the lake sinks past them: on the wall, above the arches, at the gallows of the plug,
on the columns. Water runs from the edge above the arches for a minute after that. The gate to the drowned stairs opens at the end.

What is drawn over the water and what below it: the surface has translucency_sort_priority -5. The mist of the hall, the whirl and the glow of the lamps (SM_LightStrip_Glow) come before
it, so the lake lies over them and what burns in the depth is dimmer than the lamps of the way.

Colors: the first ledge and the tower at its height were never under water and have warm lamps. Everything below is black and cold white. Turquoise belongs to `spiral`.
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
from place_lib import ACT, CLIP, COLD, L, WARM

p = place_lib.Place('cistern')
r = p.rng

# --- Numbers to tune ------------------------------------------------------------------------------------------------------

WATER = 'M_Cistern_Lake'                    # one sees the drowned lamps through it. 'M_Water_Still' is cheaper and hides everything below the surface
LAKE = (-60, -560, -1260, -4106)            # the surface at the start and after each control. At the end it is gone, below the floor
CRANK_TURNS, SPEED_1 = 4, 110.0             # the lake follows the hand on the crank, but not faster than this
SPEED_2, RAMP_2 = 60.0, 15.0                # 16 s
SPEED_3, RAMP_3 = 72.0, 14.0                # 45 s
DEEP = 300                                  # how far the catching disc lies below the surface
GATE_1, GATE_2, GATE_3 = 3.0, 11.5, 48.0    # s after which the gates open. The water has to be below the stairs when one fits through, 3 s later
ON_WALL, CROWN, GALLOWS, COLUMNS = 4.9, 20.8, 27.2, 35.4      # s after which the rows of lamps begin to come on, just when the water has uncovered them
RUN_OFF, DRY = 60.0, 70.0                   # s for which water still runs out of the hall when the lake is gone, and the cm that its mover goes in that time

# --- Sizes ------------------------------------------------------------------------------------------------------------------

CX, CY, R = 7000, 0, 6000
L0, L1, L2 = 0, -500, -1200
STEP = 2900 / 6                             # a flight of the drowned stairs
LA, LB, FLOOR = L2 - 2 * STEP, L2 - 4 * STEP, -4100
TOP = 1200                                  # here the dome begins
LANE, WALK = 5805, 5832                     # radius of the stairs, and where one walks on a ledge
FLIGHT = 2 * math.degrees(math.atan(400 / LANE))        # what a stair of 8 m takes of the circle
REST = 3.0                                  # and a landing
DOWN = 2 * FLIGHT + REST

FIRST = (135.0, 255.0)
RING_A = (135 - FLIGHT - 45, 135 - FLIGHT)
RING_B = (49.3, 79.3)                       # the gap before it is 2.8 m
RING_2 = (246.25, 321.25)
RING_C = (RING_2[1] + DOWN - 360, RING_2[1] + DOWN - 300)
LEDGE_A = (RING_2[0] - DOWN - 90, RING_2[0] - DOWN)
LEDGE_B = (111.9, 126.9)
LAND = LEDGE_B[0] - DOWN                    # where the last stair ends on the floor

SHORE = (170, 172.5)                        # the only gap in the railing of the first ledge
CRANK, CHAIN = 243, -8
# As in build_kit_cistern.py: where the pipe and the rod stand on the plate beside the wheel, and (height, radius) of the platforms of the mast
GAUGE_Y, ROD_Y, GAUGE_LOW, GAUGE_X, ROD_X = -54.0, 54.0, 30.0, 22.0, 15.0
PLATFORMS = ((1240.0, 230.0), (1500.0, 170.0))
MAST_AT = -7.5                              # the pillar of the arches behind the chain, as one looks over the lake from there
LOOK, LOOK_OUT = 225, 918                   # the lookout of the balcony towards the plug, and its railing. Part of SM_Cistern_Balcony
LOOP, LOOP_REACH = 250, 5382                # the loop stair: a spiral in front of the ledges
SHORTCUT, END = 253.7, 256.45               # Door_Lake, shut until one comes back from the top of `spiral` (loop L3 of docs/spoilers/WORLD_LOOPS.md), and the end of the ledge in front of it
VALVES, VALVE_DOORS = 45, (54, 36)          # room behind ring 1
ROOMS, ROOM_DOORS = 135, (148, 122)         # the drowned rooms
HX, HY = CX - 2400, CY - 2400               # the plug. build_kit_cistern.py knows it too, and these: how far a light hangs in front of its glow or lamp, the middle of the mud, the
GLOW_BACK, FLOOD_UP, MUD_ROOM, SHOW = 650, 150, (-5700, 4800), 100       # cm beside the hole at which the whirl can't be seen
BREAK = 30                                  # direction of the hole in the dome
SUMP = -4800
EXIT = 7000, -6200
# The ledge over the water without end. place_basin.py knows them too, as WATER, WALL_X, WALL_Y and SLOTS
WATER_LOW, CATCH = -5840, -6120             # its level, and the floor that ends a fall into it. That one has to be more than 2.6 m below the stage
OPEN, BRINK = -5250, 7290                   # y where the vault ends, x of the edge
SHORE_Y, PIER, PULPIT = -6190, 8750, (8330, -5430)       # the wall in the south, x where the stairs begin, and the corner of the balcony that sticks out over the water
STAIR_1, REST_X, STAIR_2, STAGE_END = PIER + 800, PIER + 1100, PIER + 1900, PIER + 2700          # where the first stair ends, its landing, the second stair, the stage
STAGE = SUMP - 2 * STEP


def c(angle, reach):
    return CX + reach * math.cos(math.radians(angle)), CY + reach * math.sin(math.radians(angle))


def off(x, y, angle, reach):
    return x + reach * math.cos(math.radians(angle)), y + reach * math.sin(math.radians(angle))


class Bay:
    """What lies behind the round wall in one direction. `u` counts from the middle of the lake outwards, `v` along the wall with growing angles."""

    def __init__(self, angle):
        self.angle = angle

    def at(self, u, v):
        return off(*c(self.angle, u), self.angle + 90, v)

    def box(self, group, u0, u1, v0, v1, z0, z1, collide=True):
        v0, v1 = sorted((v0, v1))
        p.turned(group, *self.at((u0 + u1) / 2, (v0 + v1) / 2), z1, u1 - u0, v1 - v0, z1 - z0, self.angle, collide=collide)

    def rail(self, group, u0, v0, u1, v1, z):
        p.rail(group, *self.at(u0, v0), *self.at(u1, v1), z)


def strut(group, a, b, wide):
    """A beam between two points."""
    flat = math.dist(a[:2], b[:2])
    p.add(group, 'SM_Block', *((a[k] + b[k]) / 2 for k in range(3)), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)),
          scale=(math.dist(a, b) / 100, wide / 100, wide / 100))


def glow(angle, reach, z, slope=0, warm=False, group='Glow'):
    """The light of a lamp on a round wall whose surface is at `reach`, without a real light."""
    p.add(group, 'SM_LightStrip_Glow_Warm' if warm else 'SM_LightStrip_Glow', *c(angle, reach - GLOW_BACK), z, yaw=angle + 180, roll=slope)


def disc(group, x, y, top, half, thick=30, collide=True):
    """A round floor out of four squares. It reaches from 1.08 to 1.4 times `half`, so its edge belongs into a wall."""
    for k in range(4):
        p.turned(group, x, y, top - 0.8 * k, 2 * half, 2 * half, thick, 22.5 * k, collide=collide)


# --- 1. The passage from the drain ----------------------------------------------------------------------------------------

p.block('Entry/Floor', 0, 1002, -210, 210, -60, -0.7)
p.block('Entry/Ceiling', 0, 905, -210, 210, 320, 380)
for s in (-1, 1):
    p.block('Entry/Walls', 0, 930, *sorted((s * 150, s * 210)), -1, 321)
    for x0, x1, z0, z1, out in ((60, 860, -1, 18, 9), (60, 860, 236, 262, 12)):
        p.block('Entry/Ribs', x0, x1, *sorted((s * 151, s * (150 - out))), z0, z1, collide=False)
for x in (40, 330, 620, 880):               # rings of iron, the last one lies against the wall of the lake
    for s in (-1, 1):
        p.block('Entry/Ribs', x - 18, x + 18, *sorted((s * 151, s * 130)), -1, 321, collide=False)
        strut('Entry/Ribs', (x, s * 137, 232), (x, s * 52, 311), 24)
    p.block('Entry/Ribs', x - 18.6, x + 18.6, -131, 131, 298, 321, collide=False)
for y, z, thick in ((-128, 214, 1.6), (-131, 190, 1.0), (133, 206, 2.2)):
    p.add('Entry/Pipes', 'SM_Cable', -4, y, z, scale=(0.93, thick, thick))

# --- 2. The lake: wall, dome, floor, colonnade ------------------------------------------------------------------------------

openings, frames = [], []
MIDDLE = {}
for angle, z in ((180, L0), (VALVE_DOORS[0], L1), (VALVE_DOORS[1], L1), (ROOM_DOORS[0], LA), (ROOM_DOORS[1], LB)):
    hole, frame = rp.door(60, angle, z - FLOOR, CX, CY, FLOOR)
    openings.append(hole)
    frames += frame
    MIDDLE[angle] = (hole[0] + hole[1]) / 2
openings.append((266.25, 275.625, 1309, 1878))      # the window of `spiral`
walls = rp.round_room(60, TOP - FLOOR, openings, CX, CY, FLOOR, seed=11, style='water')
# The shut door cuts one more panel. Only that one is made again: in one call all panels after it would get another face
hole, frame = rp.door(60, SHORTCUT, L0 - FLOOR, CX, CY, FLOOR)
SHORTCUT = (hole[0] + hole[1]) / 2
again = rp.round_room(60, TOP - FLOOR, [hole], CX, CY, FLOOR, seed=11, sectors=[int(SHORTCUT // 15)])
whole = [q for q in again if 'Plain' not in q[0]]
kept = {round(q[3]) for q in whole}
walls = [q for q in walls if math.dist(q[1:3], whole[0][1:3]) > 1 or round(q[3]) in kept] + [q for q in again if 'Plain' in q[0]]
p.rows('Hall/Walls', walls + frames + frame)
p.rows('Hall/Dome', [rp.on_wall({1: 'SM_Cistern_Dome_Broken_A', 2: 'SM_Cistern_Dome_Broken_B'}.get(k, 'SM_Cistern_Dome'), 60, 15 * k + 7.5, CX, CY, TOP, collide=False)
                      for k in range(24)])
for k in range(24):
    if k != 3:                              # the mains stand there
        p.add('Hall/Pilasters', 'SM_Pilaster_Round', *c(15 * k, R), 420, yaw=15 * k + 180, scale=(1, 1, (TOP - 420) / 1000), collide=True)
        p.turned('Hall/Pilasters', *c(15 * k, 5965), 424, 90, 170, 30, 15 * k)
for k, a in enumerate((42.3, 44.7, 47.1)):  # three mains, their valves are in the room behind them
    for i in range(5):
        p.add('Hall/Mains', 'SM_Pipe', *c(a, 5862), FLOOR + 1060 * i, yaw=a + 180, scale=(1.5, 1.5, 1.06), collide=True)
for a in (97.5, 202.5, 292.5, 337.5):       # where the water once came in
    p.add('Hall/Mains', 'SM_BigPipe_End', *c(a, 6008), 520, yaw=a + 180, collide=True)

GRID_X = (850, 1950, 3050, HX - 450, HX + 450, 6150, 7250, 8350, 9450, 10550, 11650, 13150)
GRID_Y = (-6150, -5050, -3950, HY - 450, HY + 450, -850, 250, 1350, 2450, 3550, 4650, 6150)
for x0, x1 in zip(GRID_X, GRID_X[1:]):      # many blocks, because the mist is worked out per vertex
    for y0, y1 in zip(GRID_Y, GRID_Y[1:]):
        dx, dy = max(x0 - CX, CX - x1, 0), max(y0 - CY, CY - y1, 0)
        if math.hypot(dx, dy) < 6100 and (x0, y0) != (HX - 450, HY - 450):
            wide, deep = math.sqrt(6180 ** 2 - dy * dy), math.sqrt(6180 ** 2 - dx * dx)          # not further than the wall: one sees it from below, see place_basin.py
            p.block('Hall/Floor', max(x0, CX - wide), min(x1, CX + wide), max(y0, CY - deep), min(y1, CY + deep), FLOOR - 100, FLOOR)
for k in range(24):
    p.add('Hall/Arcade', 'SM_Cistern_Arcade', *c(15 * k + 7.5, 4500), FLOOR, yaw=15 * k + 7.5, collide=True)
p.add('Hall/Mud', 'SM_Cistern_Mud', CX, CY, FLOOR)
# The lake stood long enough at each of these levels to leave a line. Panels have it in their material (LAKE_LINES in wall_lib.py), everything else gets a band right on its surface
smooth = [(int(math.degrees(math.atan2(q[2] - CY, q[1] - CX)) % 360 // 15), q[3], q[3] + 100 * q[6][2]) for q in walls if 'Plain' in q[0]]
for i, z in enumerate(LAKE[:3]):
    for k in range(24):
        r.uniform(-2, 2)                    # what comes later stays where it is
        if any(k == n and low < z - 90 and high > z + 10 for n, low, high in smooth):
            p.add('Hall/Tide', 'SM_Cistern_Tide_Wall', CX, CY, z, yaw=15 * k + 7.5)
    p.add('Hall/Tide', 'SM_Cistern_Tide_Tower', CX, CY, z, yaw=240)          # its pattern has a seam at -X, away from the shore and the bridge
    for a in (42.3, 44.7, 47.1):
        p.add('Hall/Tide', 'SM_Cistern_Tide_Ring', *c(a, 5862), z, yaw=a + 180 + r.uniform(0, 360) / 12, scale=(0.907, 0.907, 1))        # the pipes have a radius of 90, the seam looks at the wall
    if i == 2:                              # the piers of the bridge only reach up to this one
        for y in (-2050, -3900):
            p.add('Hall/Tide', 'SM_Cistern_Tide_Pier', CX, y, z)

# --- 2b. The hole in the dome, and what is behind it: still being built --------------------------------------------------------------------


def above(a, b):
    """Seen from the axis of the lake: `a` towards the hole, `b` along the circle with growing angles."""
    return off(*c(BREAK, a), BREAK + 90, b)


for z, x0 in ((2600, 13100), (3420, 12800), (4300, 13300), (5150, 12950)):          # floors that nobody has closed yet
    p.block('Above/Floors', x0, 14450, 500, 6900, z - 46, z, collide=False)
    p.block('Above/Floors', x0 + 60, x0 + 120, 500, 6900, z - 110, z - 45, collide=False)
for i, y in enumerate((900, 2150, 3300, 4700, 6200)):
    p.block('Above/Columns', 13420, 13560, y - 70, y + 70, 1500, 5900 if i % 2 else 5400, collide=False)
for a, low in ((2650, 3120), (5880, 1240)):                 # the rails of the crane
    p.turned('Above/Crane', *above(a, 0), 3300, 60, 3300, 90, BREAK, collide=False)
    for b in (-1560, 1560):
        p.turned('Above/Crane', *above(a, b), 3212, 90, 90, 3212 - low, BREAK, collide=False)
crane = p.drifter('Cistern_Crane', 'SM_Truss', *above(2700, -420), 3470, BREAK, travel=(0, 840, 0), speed=32.0)


def on_crane(label, mesh, a, b, z, yaw=0.0, pitch=0.0, **more):
    return p.attach(p.single(f'Cistern_Crane_{label}', mesh, *above(a, b - 420), z, BREAK + yaw, pitch, **more), crane, 'mesh')


for i in (1, 2):
    on_crane(f'Truss_{i}', 'SM_Truss', 2700 + 1070 * i, 0, 3470)
for s in (-1, 1):                           # a new plate for the dome hangs on it, through the hole
    on_crane(f'Rope_{s + 1}', 'SM_Block', 3900, 170 * s, 2745, scale=(0.05, 0.05, 11.5))
    on_crane(f'Strip_{s + 1}', 'SM_LightStrip', 3900 + 260 * s, 0, 3290, yaw=90, pitch=0, scale=(1, 0.4, 0.8))
on_crane('Trolley', 'SM_Block', 3900, 0, 3318, scale=(1.5, 4.2, 0.5))
on_crane('Plate', 'SM_Cistern_Plate', 3900, 0, 1775, yaw=0, pitch=88)

# Cables from the roof of the tower to the wall
for angle, sag in ((158, 0.8), (201, 0.62), (246, 0.75), (318, 0.9), (72, 0.66)):
    p.add('Hall/Cables', 'SM_Cistern_Line', *c(angle, 440), 1000 + 480 * sag + 40, yaw=angle, scale=(1, 1, sag))

# --- 3. Ledges and stairs along the wall --------------------------------------------------------------------------------------


def ledge(name, z, ends, gaps=()):
    p.rows(f'Way/{name}', rp.ring_ledge(60, z, *ends, gaps, CX, CY))
    p.rows(CLIP, rp.ring_ledge_clip(60, z, *ends, gaps, CX, CY))


def across(angle, z):
    """A railing at the end of a ledge."""
    p.rail('Way/Rail', *c(angle, 5710), *c(angle, 5950), z)


def edge(angle, z):
    """A line of light on the side of a floor where one jumps."""
    p.add('Light', 'SM_LightStrip', *c(angle, 5832), z - 10, yaw=angle + 90, scale=(0.5, 0.55, 0.25))


def stair(rise):
    """Mesh and scale. SM_Stair must not be scaled in height: the engine keeps the angle of the ramp one walks on, and the player gets stuck at its ends."""
    return {500: ('SM_Stair', (1, 0.9, 1)), 483: ('SM_Cistern_Stair', (1, 1, 1)), 350: ('SM_Cistern_Stair_Low', (1, 1, 1))}[round(rise)]


def flight(head, z, rise):
    """One stair down with falling angles, from `head` at height z."""
    m = head - FLIGHT / 2
    mesh, scale = stair(rise)
    p.add('Way/Stairs', mesh, *off(*c(m, LANE), m - 90, 400), z - rise - 0.5, yaw=m + 90, scale=scale, collide=True)
    for angle, height in ((head, z), (head - FLIGHT, z - rise)):            # covers the wedge between the straight stair and the round ledge
        p.turned('Way/Stairs', *c(angle, 5810), height - 1.4, 296, 40, 16, angle)


def flights(head, z, rise):
    """Two of them with a landing. Returns the angle where they end."""
    flight(head, z, rise)
    m = head - FLIGHT - REST / 2
    z -= rise
    p.turned('Way/Stairs', *c(m, 5806), z + 0.4, 304, 334, 40, m)
    p.rail('Way/Rail', *c(m - 1.55, 5672), *c(m + 1.55, 5672), z)
    for long, wide, high, low in ((290, 44, 62, 39), (190, 34, 62, 100), (90, 24, 70, 161)):        # it rests on a corbel
        p.turned('Way/Corbels', *c(m, R - long / 2 + 6), z - low, long, wide, high, m, collide=False)
    flight(head - FLIGHT - REST, z, rise)
    return head - DOWN


def gate(label, x, y, z, yaw):
    """Closes a stair for as long as it is wet, then goes up between its posts. `yaw`: the way through it."""
    for s in (-1, 1):
        p.turned('Way/Gates', *off(x, y, yaw + 90, s * 126), z + 424, 22, 18, 424, yaw)
        p.turned('Way/Gates', *off(x, y, yaw + 90, s * 126), z + 12, 40, 26, 12, yaw, collide=False)
    p.turned('Way/Gates', x, y, z + 430, 26, 282, 36, yaw)
    return p.mover(label, 'SM_Cistern_Gate', x, y, z + 3, (0, 0, 234), 60, yaw, 'door', acceleration=60.0, start_sound='Chain_Tighten', sound_radius=3000.0)


ledge('First', L0, FIRST, [(SHORE[0] + 0.01, SHORE[1] - 0.01), (LOOP + 0.01, LOOP + 2.49)])
m = (FIRST[1] + END) / 2                    # the frame of the shut door is wider than what is left of the ledge
p.turned('Way/First', *c(m, 5832), L0 - 0.8, 362, 2 * 6012 * math.tan(math.radians(END - m)) + 4, 40, m)
for long, wide, high, low in ((290, 44, 62, 39), (190, 34, 62, 100), (90, 24, 70, 161)):
    p.turned('Way/Corbels', *c(m, R - long / 2 + 6), L0 - low, long, wide, high, m, collide=False)
p.rail('Way/Rail', *c(FIRST[1], rp.rail_radius(60)), *c(END - 0.1, rp.rail_radius(60)), L0)
across(END - 0.12, L0)
gate('Cistern_Gate_1', *c(FIRST[0] + 0.22, 5833), L0, FIRST[0] + 90)
flight(FIRST[0], L0, L0 - L1)

ledge('Ring_1a', L1, RING_A)
ledge('Ring_1b', L1, RING_B)
ledge('Ring_1c', L1, RING_C)
edge(RING_A[0] - 0.03, L1)
edge(RING_B[1] + 0.03, L1)
across(RING_B[0] + 0.2, L1)
across(RING_C[1] - 0.2, L1)
gate('Cistern_Gate_2', *c(RING_C[0] + 0.22, 5833), L1, RING_C[0] + 90)
flights(RING_C[0], L1, (L1 - L2) / 2)

ledge('Ring_2', L2, RING_2, [(LOOP - 2.49, LOOP - 0.01), (267.6, 272.4)])
gate('Cistern_Gate_3', *c(RING_2[0] + 0.22, 5833), L2, RING_2[0] + 90)
flights(RING_2[0], L2, STEP)

ledge('Ledge_A', LA, LEDGE_A, [(188.1, 193.3)])            # here the railing broke off
across(LEDGE_A[0] + 0.2, LA)
ledge('Ledge_B', LB, LEDGE_B)
across(LEDGE_B[1] - 0.2, LB)
flights(LEDGE_B[0], LB, STEP)

p.turned('Way/Plates', *c(CRANK, 5962), 222, 76, 150, 222, CRANK)
p.turned('Way/Plates', *c(CRANK, 5962), 14, 96, 176, 14, CRANK, collide=False)
p.turned('Way/Plates', *c(CRANK, 5962), 240, 96, 176, 20, CRANK, collide=False)
p.turned('Way/Plates', *c(CRANK, 5917), 75, 9, 9, 79, CRANK, collide=False)            # the shaft that goes down to the valve
p.add('Way/Gauge', 'SM_Cistern_Gauge', *c(CRANK, 5924), L0, yaw=CRANK + 180, collide=False)          # beside the wheel: whoever turns it looks at the wall and not at the lake
p.turned('Way/Plates', *c(186, 5965), 218, 70, 132, 218, 186)

# The loop: a spiral stair from ring 2 up to the first ledge, so that nobody has to go all the way around again
SX, SY = c(LOOP, LOOP_REACH)


def loop(a, b):
    """Seen from the column of the spiral: `a` towards the wall, `b` along it with growing angles."""
    return off(*off(SX, SY, LOOP, a), LOOP + 90, b)


LOOP_LANDINGS = [(0, True), (L0 - L2, True)]
p.rows('Loop', rp.spiral(SX, SY, L2, LOOP - 60, L0 - L2, LOOP_LANDINGS)[0])
for s, z, end in ((-1, L2, 332), (1, L0, 298)):              # the upper one leaves a slot in front of the ledge for the gate
    p.turned('Loop', *loop((150 + end) / 2, s * 130), z - 1.2, end - 150, 240, 30, LOOP)
    p.turned('Loop', *loop((152 + end) / 2, s * 130), z - 30, end - 156, 40, 40, LOOP, collide=False)
    p.rail('Loop/Rail', *loop(152, s * 246), *loop(316, s * 246), z)
    p.rail('Loop/Rail', *off(SX, SY, LOOP + s * 58.5, 78), *off(SX, SY, LOOP + s * 58.5, 296), z)
for i in range(3):                          # its column goes down to the floor
    p.add('Loop', 'SM_Pipe', SX, SY, FLOOR + 955 * i, yaw=LOOP + 180, scale=(1.16, 1.16, 0.955), collide=True)
p.turned('Loop', SX, SY, FLOOR + 40, 260, 260, 44, LOOP)
p.mover('Cistern_Gate_Loop', 'SM_Cistern_Gate', *c(LOOP + 1.25, 5692), L0 + 3, (0, 0, -157), 60, LOOP + 1.25, 'door', acceleration=60.0, start_sound='Chain_Tighten', sound_radius=3000.0)

def silt(g, at, z, yaw, wide, high=1.0):
    """What the water left at a wall: a low bank of mud along its foot, and above it a film that dried up to where the water stood."""
    p.add(f'{g}/Silt', 'SM_Cistern_Silt_Wall', *at, z, yaw=yaw, scale=(1, wide / 480, max(high, 0.7)))
    p.add(f'{g}/Stain', 'SM_Cistern_Stain', *at, z, yaw=yaw, scale=(1, wide / 480, high), collide=False)


# --- 4. The valve room -----------------------------------------------------------------------------------------------------------


def passage(bay, group, v, z, start, front, deep):
    """From a door in the round wall to the front wall of a room. `start`: where its walls begin inside of the round wall, `deep`: its floor."""
    bay.box(group, deep, front + 62, v - 185, v + 185, z - 50, z - 0.7)
    bay.box(group, start, front + 2, v - 185, v + 185, z + 290, z + 340)
    for s in (-1, 1):
        bay.box(group, start, front + 2, v + s * 125, v + s * 185, z - 1, z + 291)
    bay.box(group, front - 60, front - 34, v - 126, v + 126, z + 268, z + 291, False)
    for s in (-1, 1):
        bay.box(group, front - 61, front - 33, v + s * 126, v + s * 106, z - 1, z + 291, False)


def jambs(bay, group, v, z):
    """Behind the round frame of a door. The passage doesn't lie square to the frame, so on one side there is a hand's width between both, and one looked through it."""
    m = bay.angle + math.degrees(math.asin(v / 6000))
    for s in (-1, 1):
        p.turned(group, *off(*c(m, 6077), m + 90, s * 160.3), z + 291, 54, 82, 292, m)
    p.turned(group, *c(m, 6076.5), z + 341, 53, 402, 51.4, m)


def front_wall(bay, group, u0, u1, half, doors, z0, z1):
    """A wall across the bay with openings of 250 x 290. `doors`: (v, floor)"""
    at = -half
    for v, z in sorted(doors):
        bay.box(group, u0, u1, at, v - 125, z0, z1)
        if z > z0 + 1:
            bay.box(group, u0, u1, v - 125, v + 125, z0, z)
        bay.box(group, u0, u1, v - 125, v + 125, z + 290, z1)
        at = v + 125
    bay.box(group, u0, u1, at, half, z0, z1)


valve = Bay(VALVES)
V1, V2 = (6000 * math.sin(math.radians(MIDDLE[a] - VALVES)) for a in VALVE_DOORS)
U0, U1, VS, VH = 6250, 7450, 1350, 640
g = 'Valves'
valve.box(f'{g}/Floor', U0 - 60, U1 + 60, -VS - 60, VS + 60, L1 - 60, L1)
valve.box(f'{g}/Ceiling', U0 - 60, U1 + 60, -VS - 60, VS + 60, L1 + VH, L1 + VH + 60)
valve.box(f'{g}/Walls', U1, U1 + 60, -VS - 60, VS + 60, L1 - 1, L1 + VH + 1)
for s in (-1, 1):
    valve.box(f'{g}/Walls', U0 - 1, U1 + 1, s * VS, s * (VS + 60), L1 - 1, L1 + VH + 1)
front_wall(valve, f'{g}/Walls', U0 - 60, U0, VS + 60, ((V1, L1), (V2, L1)), L1 - 1, L1 + VH + 1)
for v in (V1, V2):
    passage(valve, f'{g}/Passage', v, L1, 5990, U0 - 60, 5890)
    jambs(valve, f'{g}/Passage', v, L1)
for i, v in enumerate((-1150, -690, -230, 230, 690, 1150)):
    valve.box(f'{g}/Ribs', U0, U1, v - 17, v + 17, L1 + VH - 44, L1 + VH + 1, False)
    valve.box(f'{g}/Ribs', U1 - 34, U1 + 1, v - 17.8, v + 17.8, L1 - 1, L1 + VH, False)
    if abs(v) < 900:
        valve.box(f'{g}/Ribs', U0 - 1, U0 + 26, v - 17.8, v + 17.8, L1 - 1, L1 + VH, False)
valve.box(f'{g}/Ribs', U0 - 1, U0 + 14, -VS, VS, L1 + 330, L1 + 352, False)
PIPE = L1 + 171                             # the main that feeds the lake, thick enough to walk in
for i in range(3):
    p.add(f'{g}/Main', 'SM_BigPipe_Straight', *valve.at(7050, -1352 + 901.4 * i), PIPE, yaw=VALVES + 90, scale=(0.9014, 1, 1), collide=True)
for v in (-900, 0, 900):
    p.add(f'{g}/Main', 'SM_BigPipe_Saddle', *valve.at(7050, v), PIPE, yaw=VALVES + 90, collide=True)
for v in (-820, 500):                       # stems of its smaller valves, they go up through the ceiling
    p.add(f'{g}/Main', 'SM_Pipe', *valve.at(7050, v + 60), PIPE + 330, yaw=VALVES, scale=(0.42, 0.42, 0.142))
    valve.box(f'{g}/Main', 6960, 7140, v - 28, v + 148, PIPE + 340, PIPE + 372, False)
VALVE_V, AXIS = 90, PIPE + 150              # the large valve, and three pipes from the main through the wall to those that stand in the lake
p.add(f'{g}/Main', 'SM_Cistern_Valve', *valve.at(7050, VALVE_V), AXIS, yaw=VALVES + 180, collide=True)
p.add(f'{g}/Main', 'SM_Cistern_Valve_Wheel', *valve.at(6735, VALVE_V + 215), L1 + 9 - 372, yaw=VALVES + 205, pitch=90, collide=True)       # came off and lies on the floor. On its stem everybody would try to turn it
for a in (42.3, 44.7, 47.1):
    p.add(f'{g}/Main', 'SM_Cistern_Branch', *valve.at(6900, 5862 * math.sin(math.radians(a - VALVES))), L1 + 500, yaw=VALVES + 180)
for v in (-920, -460, 0, 460, 920):         # it stood under water as well
    silt(g, valve.at(U1, v), L1, VALVES + 180, 424, 0.42)
    if abs(v) < 500:
        silt(g, valve.at(U0, v), L1, VALVES, 424, 0.42)
for u in (6500, 7000):
    silt(g, valve.at(u, -VS), L1, VALVES + 90, 490, 0.42)
    silt(g, valve.at(u, VS), L1, VALVES - 90, 490, 0.42)
for z, thick in ((L1 + 392, 4.0), (L1 + 428, 6.0), (L1 + 372, 3.0)):
    p.add(f'{g}/Main', 'SM_Cable', *valve.at(U0 + 16 + 3 * thick, -VS - 4), z, yaw=VALVES + 90, scale=(1.354, thick, thick))
    p.add(f'{g}/Main', 'SM_Cable', *valve.at(U0 + 16 + 3 * thick, -4), z, yaw=VALVES + 90, scale=(1.358, thick, thick))

# --- 5. The drowned rooms: one tall chamber with a gallery. In up there, out below --------------------------------------------------------

rooms = Bay(ROOMS)
D1, D2 = (6000 * math.sin(math.radians(MIDDLE[a] - ROOMS)) for a in ROOM_DOORS)
RU0, RU1, RV, RT = 6300, 7800, 1650, LA + 430
STAIR_U, HEAD_V = 7638, 1150
g = 'Rooms'
rooms.box(f'{g}/Floor', RU0 - 60, RU1 + 60, -RV - 60, RV + 60, LB - 60, LB)
rooms.box(f'{g}/Ceiling', RU0 - 60, RU1 + 60, -RV - 60, RV + 60, RT, RT + 60)
rooms.box(f'{g}/Walls', RU1, RU1 + 60, -RV - 60, RV + 60, LB - 1, RT + 1)
for s in (-1, 1):
    rooms.box(f'{g}/Walls', RU0 - 1, RU1 + 1, s * RV, s * (RV + 60), LB - 1, RT + 1)
front_wall(rooms, f'{g}/Walls', RU0 - 60, RU0, RV + 60, ((D1, LA), (D2, LB)), LB - 1, RT + 1)
passage(rooms, f'{g}/Passage', D1, LA, 5900, RU0 - 60, 5770)
passage(rooms, f'{g}/Passage', D2, LB, 5900, RU0 - 60, 5770)
jambs(rooms, f'{g}/Passage', D1, LA)
jambs(rooms, f'{g}/Passage', D2, LB)
rooms.box(f'{g}/Gallery', RU0 - 1, RU1 + 1, HEAD_V, RV + 1, LA - 40, LA)
rooms.box(f'{g}/Gallery', RU0 - 1, 7480, HEAD_V + 14, HEAD_V + 52, LA - 78, LA - 39, False)
rooms.box(f'{g}/Gallery', 7470, RU1 + 1, HEAD_V + 60, HEAD_V + 98, LA - 78, LA - 39, False)
rooms.rail(f'{g}/Rail', RU0 + 6, HEAD_V + 9, 7490, HEAD_V + 9, LA)
for u in (6620, 7300):                      # what the gallery stands on
    rooms.box(f'{g}/Gallery', u - 24, u + 24, HEAD_V + 8, HEAD_V + 56, LB - 1, LA - 77)
    rooms.box(f'{g}/Gallery', u - 34, u + 34, HEAD_V - 2, HEAD_V + 66, LB - 1, LB + 20, False)
    rooms.box(f'{g}/Gallery', u - 17, u + 17, HEAD_V + 50, RV + 1, LA - 72, LA - 39, False)
for k in range(2):                          # two flights along the back wall with a landing
    p.add(f'{g}/Stairs', 'SM_Cistern_Stair', *rooms.at(STAIR_U, HEAD_V - 800 - 1100 * k), LA - STEP * (k + 1) - 0.5, yaw=ROOMS + 90, scale=(1, 1.05, 1), collide=True)
rooms.box(f'{g}/Stairs', 7484, RU1 + 1, HEAD_V - 1102, HEAD_V - 798, LA - STEP - 40, LA - STEP + 0.4)
rooms.rail(f'{g}/Rail', 7492, HEAD_V - 1098, 7492, HEAD_V - 802, LA - STEP)
rooms.box(f'{g}/Stairs', 7500, 7540, HEAD_V - 970, HEAD_V - 930, LB - 1, LA - STEP - 39)
rooms.box(f'{g}/Stairs', 7488, 7552, HEAD_V - 982, HEAD_V - 918, LB - 1, LB + 20, False)
for i, v in enumerate((-1250, -700, -150, 400, 950)):       # half columns and beams: a nave
    rooms.box(f'{g}/Ribs', RU0, RU1, v - 30, v + 30, RT - 110, RT + 1, False)
    rooms.box(f'{g}/Ribs', RU0, RU1, v - 48, v + 48, RT - 136, RT - 108, False)
    rooms.box(f'{g}/Ribs', RU1 - 30, RU1 + 1, v - 31, v + 31, LB - 1, RT, False)
    if not v - 48 < D1 < v + 48:
        rooms.box(f'{g}/Ribs', RU0 - 1, RU0 + 44, v - 31, v + 31, LB + 380 if v < -1000 else LB - 1, RT)
for z in (LB + 330, LB + 660, LB + 1010):
    rooms.box(f'{g}/Ribs', RU0 - 1, RU0 + 15, -1000, 1190, z, z + 26, False)
    rooms.box(f'{g}/Ribs', RU1 - 15, RU1 + 1, -RV, RV if z < LA - 200 else 100, z, z + 26, False)
p.add(f'{g}/Pipe', 'SM_BigPipe_End', *rooms.at(RU1 + 8, -1130), LB + 171, yaw=ROOMS + 180, collide=True)            # it filled the rooms
p.add(f'{g}/Pipe', 'SM_BigPipe_Saddle', *rooms.at(RU1 - 62, -1130), LB + 171, yaw=ROOMS + 180, collide=True)

# What the water left: mud on the floor, a line of it at 2 m, on the steps, and a heap of things beside the door through which it ran out
p.add(f'{g}/Mud', 'SM_Cistern_Mud_Room', *rooms.at((RU0 + RU1) / 2 - MUD_ROOM[0], -MUD_ROOM[1]), LB, yaw=ROOMS)
for v, wide in ((-1563, 172), (-978, 490), (-425, 488), (125, 488), (675, 488), (1315, 666)):
    silt(g, rooms.at(RU0, v), LB, ROOMS, wide)
for v, wide in ((-1515, 266), (-812, 160), (-425, 488), (125, 488), (675, 488), (1315, 666)):
    silt(g, rooms.at(RU1, v), LB, ROOMS + 180, wide)
for v in (-700, -150, 400, 950):            # on the three sides of the half columns only what dried there
    for s, deep, turn in ((1, 44, 0), (-1, 30, 180)):
        u = RU0 + 44 if s > 0 else RU1 - 30
        p.add(f'{g}/Stain', 'SM_Cistern_Stain', *rooms.at(u, v), LB, yaw=ROOMS + turn, scale=(1, 62 / 480, 1), collide=False)
        for k in (-1, 1):
            p.add(f'{g}/Stain', 'SM_Cistern_Stain', *rooms.at(u - s * deep / 2, v + k * 31), LB, yaw=ROOMS + k * 90, scale=(1, deep / 480, 1), collide=False)
for u, wide in ((6570, 538), (7430, 736)):
    silt(g, rooms.at(u, -RV), LB, ROOMS + 90, wide)
for u in (6550, 7050, 7550):
    silt(g, rooms.at(u, RV), LB, ROOMS - 90, 500)
for k in range(2):
    p.add(f'{g}/Silt', 'SM_Cistern_Silt_Step', *rooms.at(STAIR_U, HEAD_V - 800 - 1100 * k), LA - STEP * (k + 1) - 0.5, yaw=ROOMS + 90, scale=(1, 1, 1))
HEAP = -950
p.add(f'{g}/Heap', 'SM_Cistern_Heap', *rooms.at(RU0, HEAP), LB, yaw=ROOMS, collide=True)
for name, u, v, z, yaw, pitch in (('SM_Chair_Wood_Broken', 170, -70, 22, 35, 16), ('SM_Crate_Wood', 85, 95, 34, -20, 22), ('SM_Crate_Plastic', 225, 120, 8, 63, -14),
                                  ('SM_Bucket_Dented', 285, 10, 1, 15, 0), ('SM_Stool', 110, -165, 30, 200, 74), ('SM_Jerrycan', 205, 40, 15, 80, 38), ('SM_Crate_Wood', 60, -20, 44, 70, -9),
                                  ('SM_Broom', 0, 36, 43, 0, 0), ('SM_Boots', 300, -120, 0, 150, 0), ('SM_Paper_Boat', 330, 70, 0, 40, 0)):        # the broom stands in the mud and leans on the wall
    if name == 'SM_Paper_Boat':             # that one came later
        p.rows(f'{g}/Heap', rp.thing(name, *rooms.at(RU0 + u, HEAP + v), LB + z, ROOMS + yaw, pitch))
        continue
    for i, (mesh, *at, turn, tilt, size, solid) in enumerate(rp.thing(name, *rooms.at(RU0 + u, HEAP + v), LB + z, ROOMS + yaw, pitch)):      # as muddy as all that lay in the lake
        p.single(f'Cistern_Silted_{name[3:]}_{u}_{i}', mesh, *at, turn, tilt, size, material='M_Cistern_Silted', only_seen=not solid)
WET = 6640, -300                            # the middle of the puddle
LAMP_TURN = ROOMS + 48                      # a lamp that came down with its cable and still burns. The cable hangs from the ceiling to the end of its housing
p.add('Light', 'SM_LightStrip', *rooms.at(*WET), LB + 11, yaw=LAMP_TURN, pitch=-90, scale=(0.5, 0.35, 0.55))
p.add(f'{g}/Pipe', 'SM_Cistern_Fallen_Lamp', *rooms.at(*WET), LB + 9.5, yaw=LAMP_TURN, collide=False)
p.add(f'{g}/Pipe', 'SM_Cistern_Torn_Cable', *off(*rooms.at(*WET), LAMP_TURN + 90, 103), LB, yaw=LAMP_TURN, collide=False)

# --- 6. Bridge and tower ---------------------------------------------------------------------------------------------------------------------

for i in range(5):                          # bars and not planks: one sees 28 m of air between the feet
    p.add('Way/Bridge', 'SM_Cistern_Walkway', CX, -5712 + 1060 * i, L2 - 0.8, yaw=90, scale=(1.06, 1, 1), collide=True)
p.rail('Way/Bridge_Rail', CX + 191, -5690, CX + 191, -452, L2)              # the other side is open: first above the water, later above 28 m of air
for i in range(17):                         # small lights along the open edge
    p.add('Light', 'SM_LightStrip', CX - 201.5, -5300 + 300 * i, L2 - 8, scale=(0.4, 0.08, 0.25))
for y in (-2050, -3900):                    # its piers, up to the beams below the bars
    p.block('Way/Piers', CX - 105, CX + 105, y - 70, y + 70, FLOOR - 1, L2 - 46)
    p.block('Way/Piers', CX - 196, CX + 196, y - 92, y + 92, L2 - 84, L2 - 38, collide=False)
    p.block('Way/Piers', CX - 150, CX + 150, y - 110, y + 110, FLOOR - 1, FLOOR + 70)
    for z in (-3300, -2500, -1700):
        p.block('Way/Piers', CX - 116, CX + 116, y - 81, y + 81, z, z + 40, collide=False)

for i in range(6):
    p.add('Tower/Shell', 'SM_Cistern_Tower', CX, CY, FLOOR + STEP * i, scale=(1, 1, STEP / 500), collide=True)
p.add('Tower/Shell', 'SM_Cistern_Tower_Door', CX, CY, L2, yaw=270, collide=True)
for i in range(2):
    p.add('Tower/Shell', 'SM_Cistern_Tower', CX, CY, L2 + 500 + 350 * i, scale=(1, 1, 0.7), collide=True)
p.add('Tower/Shell', 'SM_Cistern_Tower_Door', CX, CY, L0, yaw=330, collide=True)
for i in range(2):
    p.add('Tower/Shell', 'SM_Cistern_Tower', CX, CY, 500 + 500 * i, scale=(1, 1, 1), collide=True)
p.add('Tower/Shell', 'SM_Cistern_Cap', CX, CY, 1500, collide=True)
p.add('Tower/Balcony', 'SM_Cistern_Balcony', CX, CY, L0, collide=True)
p.ring_of_blocks('Tower/Foot', CX, CY, FLOOR + 90, 470, 130, 92, 12, collide=True)
p.ring_of_blocks('Tower/Foot', CX, CY, FLOOR + 40, 545, 130, 42, 12, collide=True)
TOWER_LANDINGS = [(0, True), (L0 - L2, True)]
p.rows('Tower/Stair', rp.spiral(CX, CY, L2, 240, L0 - L2, TOWER_LANDINGS)[0])
disc('Tower/Floors', CX, CY, L2 - 1.2, 295)
disc('Tower/Floors', CX, CY, 492, 295)
p.add('Tower/Stair', 'SM_Pipe', CX, CY, L0 - 2, scale=(1.16, 1.16, 0.47), collide=True)                 # the column goes on up to the ceiling
p.turned('Tower/Floors', *c(270, 372), L2 - 1.4, 180, 234, 30, 270)
p.turned('Tower/Floors', *c(330, 352), L0 - 1.4, 138, 234, 30, 330)
p.rail('Tower/Rail', *c(358, 78), *c(358, 334), L0)
p.turned('Tower/Plates', *c(285, 427), 216, 32, 118, 216, 285)


def lookout(a, b):
    """`a`: from the middle of the tower, `b`: to the right for somebody who looks out."""
    return off(*c(LOOK, a), LOOK + 90, b)


# The lever stands in the right corner and looks to the middle: whoever pulls it has the lake above the plug in view, and one step to the left nothing is in the way
LEVER, LEVER_YAW = lookout(878, 106), LOOK + 180 + 30
p.add('Tower/Plates', 'SM_Cistern_Console', *LEVER, L0 - 0.8, yaw=LEVER_YAW, collide=True)

# --- 7. The plug, and the gallows that lifts it -----------------------------------------------------------------------------------------------------

WINCH = (*lookout(985, -105), -47)          # below the front edge of the lookout, to the left: the chain leads the eye to the plug and hides nothing
PULL = math.degrees(math.atan2(WINCH[1] - HY, WINCH[0] - HX))
LIFT, HANG = 480, FLOOR + 126               # how far it is pulled up, and where its chain begins
WHEEL = HANG + 2 * LIFT + 45                # the pulley above it
p.add('Sink', 'SM_Cistern_Sink', HX, HY, FLOOR, collide=True)
SINK_IN = 60                                # one enters the stair in the hole from here, the side of the tower
for k in range(12):
    a = SINK_IN + 30 * k
    if k:
        p.rail('Sink/Rail', *off(HX, HY, a - 14.9, 520), *off(HX, HY, a + 14.9, 520), FLOOR + 3)
for s in (-1, 1):
    x, y = off(HX, HY, 135, s * 640)
    p.turned('Sink/Frame', x, y, WHEEL + 90, 46, 56, WHEEL + 92 - FLOOR, 135)
    p.turned('Sink/Frame', x, y, FLOOR + 40, 90, 100, 42, 135)
    for z in (-3700, -3320):
        p.turned('Sink/Frame', x, y, z, 62, 72, 22, 135, collide=False)
    q = off(HX, HY, 135, s * 300)
    strut('Sink/Frame', (x, y, WHEEL - 260), (*q, WHEEL + 70), 26)
p.turned('Sink/Frame', HX, HY, WHEEL + 124, 1400, 60, 56, 135)
for s in (-1, 1):                           # the pulley hangs below the beam
    p.turned('Sink/Frame', *off(*off(HX, HY, PULL, 45), PULL + 90, s * 15), WHEEL + 70, 70, 5, 96, PULL, collide=False)
p.add('Sink/Frame', 'SM_Crane_Sheave', *off(HX, HY, PULL, 45), WHEEL, yaw=PULL, scale=(0.5, 0.6, 0.5))
p.add('Sink/Chain', 'SM_Wheel_Chain', HX, HY, HANG + LIFT, scale=(0.5, 0.5, LIFT / 1000))
plug = p.mover('Cistern_Plug', 'SM_Cistern_Plug', HX, HY, FLOOR + 8, (0, 0, LIFT), 110, 45, 'weight', acceleration=60.0, sound_radius=6000.0)
p.attach(p.single('Cistern_Plug_Chain', 'SM_Wheel_Chain', HX, HY, HANG, scale=(0.5, 0.5, LIFT / 1000)), plug)         # lies in the upper one when the plug hangs
# Somebody left a lamp below it, where a beam is missing. From the sump it is what one looks up to: beams, rings and torn cables stand black in its light
UNDER = off(HX, HY, 117, 125)
p.attach(p.single('Cistern_Plug_Lamp', 'SM_LightStrip', *UNDER, FLOOR + 1, yaw=117, pitch=-90, scale=(0.9, 0.29, 0.6)), plug)
p.attach(p.single('Cistern_Plug_Glow', 'SM_LightStrip_Glow', *off(HX, HY, 117, 132), FLOOR + 6.6 - 0.5 * GLOW_BACK, yaw=117, pitch=-90, scale=(0.5, 0.5, 0.5)), plug)

# From the pulley the chain goes up to the winch
SIDE, DROP = 45 * math.sin(math.radians(50)), 45 * math.cos(math.radians(50))           # where it leaves both wheels
a, b = (*off(HX, HY, PULL, 45 + SIDE), WHEEL + DROP), (*off(WINCH[0], WINCH[1], PULL, SIDE), WINCH[2] - DROP)
flat, high = math.dist(a[:2], b[:2]), b[2] - a[2]
for i in range(4):
    p.add('Sink/Chain', 'SM_Wheel_Chain', *(a[k] + (b[k] - a[k]) * i / 4 for k in range(3)), yaw=PULL, pitch=-math.degrees(math.atan2(flat, high)),
          scale=(0.5, 0.5, math.hypot(flat, high) / 4000))
for s in (-1, 1):
    p.turned('Tower/Winch', *lookout(925, -105 + s * 24), -28, 176, 6, 40, LOOK, collide=False)
winch = p.drifter('Cistern_Winch', 'SM_Crane_Sheave', *WINCH, yaw=PULL, scale=(0.5, 0.6, 0.5))
p.scenery.remove(winch)
p.put(winch, turn_rate=unreal.Rotator(pitch=110.0), powered=False, start_time=0.6, loop_sound='Chains_Loop', loop_volume=0.6, loop_radius=2500.0)

# --- 8. The water --------------------------------------------------------------------------------------------------------------------------------------------


def still(label, x, y, z, drop, speed, ramp, parent=None, **more):
    """A mover without a mesh. What is attached to it moves with it."""
    a = p.mover(label, 'SM_Water_Disc', x, y, z, drop if isinstance(drop, tuple) else (0, 0, drop), speed, sounds=None, acceleration=float(ramp), **{'loop_sound': 'None', 'start_sound': 'None', 'stop_sound': 'None', **more})
    a.get_editor_property('moving_mesh').set_static_mesh(None)
    return p.attach(a, parent) if parent else a


def shown(a, order, part='static_mesh_component'):
    """`order`: what is drawn over what. The surface of the lake has -5, what has less is seen through it."""
    a.get_editor_property(part).set_editor_property('translucency_sort_priority', order)
    return a


SURFACE, BELOW_IT = -5, -6


drops = [b - a for a, b in zip(LAKE, LAKE[1:])]
# These have no mesh, so they stand where their part of the lake is heard: in the pipe beside the wheel, in front of the chain, and above the plug
one = still('Cistern_Water_1', *c(CRANK, 5905), LAKE[0], drops[0], SPEED_1, 60, loop_sound='Water_Pipe_Loop', loop_volume=0.75, start_sound='Water_Gush', stop_sound='Water_Choke', sound_radius=9000.0)
two = still('Cistern_Water_2', *c(MAST_AT, 4300), LAKE[0], drops[1], SPEED_2, RAMP_2, one, loop_sound='Water_Sink_Loop', loop_volume=1.2, start_sound='Water_Gate', stop_sound='Water_Settle', sound_radius=14000.0)
three = still('Cistern_Water_3', HX, HY, LAKE[0], drops[2], SPEED_3, RAMP_3, two, loop_sound='Water_Plug_Loop', loop_volume=1.2, start_sound='Water_Gate', stop_sound='Water_Gulp',
              sound_radius=14000.0)
p.attach(shown(p.single('Cistern_Lake', 'SM_Water_Lake', CX, CY, LAKE[0], material=WATER), SURFACE), three)
# The rod sinks as far as the lake, and the water in the pipe runs past its window. When the wheel is at its end the pipe draws air
FLAG = 575                                  # where the upper end of the rod stands before. It ends above its lower guide
side = lambda v: off(*c(CRANK, 5924), CRANK - 90, v)
p.attach(p.single('Cistern_Float_Rod', 'SM_Cistern_Float_Rod', *off(*side(ROD_Y), CRANK + 180, ROD_X), L0 + FLAG, CRANK + 180), one)
p.attach(p.single('Cistern_Gauge_Water', 'SM_Cistern_Gauge_Water', *off(*side(GAUGE_Y), CRANK + 180, GAUGE_X), L0 + GAUGE_LOW - 4, CRANK + 180), one)
still('Cistern_Water_1_End', *c(CRANK, 5905), L0 + 100, -1, 10, 0, start_sound='Water_Settle', sound_radius=9000.0)

# Falls end on this disc. It goes away with the last of the water, or it would close the rooms below
catch = p.mover('Cistern_Catch', 'SM_Water_Catch', CX, CY, LAKE[0] - DEEP, (0, 0, drops[2]), SPEED_3, sounds=None, acceleration=RAMP_3, hide_at_end=True,
                loop_sound='Rumble_Loop', loop_volume=0.25, start_sound='Structure_Groan_3', stop_sound='None', sound_radius=14000.0)
leaf = catch.get_editor_property('moving_mesh')
leaf.set_visibility(False)
leaf.set_collision_profile_name('InvisibleWallDynamic')     # rays that look for something to see pass through it
p.attach(catch, two)

# Above the plug the lake has a hole. A lid of water closes it until the whirl is there, and that one leaves before it reaches the floor
lid = p.mover('Cistern_Lid', 'SM_Water_Disc', HX, HY, LAKE[0], (0, 0, -6), 60, scale=(0.85, 0.85, 1), sounds=None, hide_at_end=True, loop_sound='None', start_sound='None', stop_sound='None')
lid.get_editor_property('moving_mesh').set_material(0, place_lib.lib.load_asset(f'{place_lib.KIT}/{WATER}'))
shown(lid, SURFACE, 'moving_mesh')
p.attach(lid, three)
# It waits below the lid, SHOW cm beside the hole. Its material only draws it as far as it is in its place, or one would see it waiting
RISE = 420
whirl = still('Cistern_Whirl', HX - SHOW, HY, LAKE[0] - RISE, (SHOW, 0, RISE), 170, 170, three)
gone = still('Cistern_Whirl_Out', HX - SHOW, HY, LAKE[0] - RISE, (-SHOW, 0, -RISE), 90, 40, whirl, hide_at_end=True)
swirl = p.drifter('Cistern_Swirl', 'SM_Water_Swirl', HX - SHOW, HY, LAKE[0] - RISE, turn=-38.0)
swirl.get_editor_property('mesh').set_material(0, place_lib.lib.load_asset(f'{place_lib.KIT}/M_Cistern_Whirl'))        # actors are used again, and it once had another one
for i, value in enumerate((p.to_map(HX, HY, 0)[0], p.to_map(0, 0, FLOOR)[2])):         # where it is seen, and the floor: near it the whirl gets small and ends
    swirl.get_editor_property('mesh').set_default_custom_primitive_data_float(i, value)
p.put(swirl, powered=False, start_time=3.0)
shown(swirl, BELOW_IT, 'mesh')
p.attach(swirl, gone)
# Its light on the wall behind it, from below the funnel, so the foam is not burnt out by it. It waits below the floor of the hall, or one would see it on the wall before,
# comes up through the lake, and goes out with the whirl
SUNK = 4400
foam = still('Cistern_Foam', HX - SHOW, HY, LAKE[0] - SUNK, SUNK - 2 * RISE, 1600, 1300, gone)
p.attach(p.lamp('Cistern_Light_Foam', HX - SHOW, HY, LAKE[0] - SUNK, 800, 3200, color=COLD, strip=0), foam)

# Somebody let it go here. In the end it lies on the mud, so it has its own way down
afloat = still('Cistern_Afloat', *c(SHORE[0] + 1.6, 5585), LAKE[0], FLOOR + 3 - LAKE[2], SPEED_3, RAMP_3, two, stop_sound='Structure_Groan_5', sound_radius=14000.0)
p.attach(p.single('Cistern_Boat', 'SM_Paper_Boat', *c(SHORE[0] + 1.6, 5585), LAKE[0] - 1.2, yaw=64), afloat)

# Water that runs from the edge above the arches. It is there from the start and sinks with the lake: each fall only draws what lies between that edge and the surface.
# When the lake is gone, its mover goes on by DRY cm, and the less is left of that, the less water comes.
# The mud is wet below them: M_Cistern_Mud in build_kit_cistern.py has the same directions and widths
EDGE = FLOOR + 1800
map_z = lambda z: p.to_map(0, 0, z)[2]
runoff = still('Cistern_Runoff', *c(LOOK, 4300), LAKE[0], -DRY, DRY / RUN_OFF, 0, three, hide_at_end=True, loop_sound='Water_Rain_Loop', loop_volume=0.8, sound_radius=9000.0)
for i, (angle, wide) in enumerate(((219, 1.9), (236, 0.9), (207.5, 1.2), (248, 2.4), (262.5, 1.0), (193, 1.7), (176, 0.8), (281, 1.5), (303, 2.1), (156, 1.3), (327, 0.9), (24, 1.8), (68, 1.1))):
    a = p.single(f'Cistern_Fall_{i}', 'SM_Cistern_Fall', *c(angle, 4406), LAKE[0], angle + 180, scale=(1, 1.7 * wide, 1), data=(map_z(EDGE), map_z(LAKE[3] - DRY), 45, 0.37 * i))
    p.attach(a, runoff)

# What comes out of the lake in front of whoever pulls the chain: a mast on a pillar of the arches. Only the tip of its pole looks out before. Seven meters of it rise out of the water,
# with lamps that nobody has switched off, and the lake runs off its platforms until they are empty
MAST = c(MAST_AT, 4500)
MAST_LOW, FACES = EDGE - 2, MAST_AT + 22.5          # a flat side of the platforms looks at the chain
p.add('Hall/Mast', 'SM_Cistern_Mast', *MAST, MAST_LOW, yaw=FACES, collide=True)
for k in range(4):
    p.add('Light', 'SM_LightStrip', *off(*MAST, FACES + 90 * k + 22.5, 23), MAST_LOW + 1640, yaw=FACES + 90 * k + 22.5, roll=90, scale=(0.5, 0.26, 0.4))
for k in (-1, 1):
    p.add('Light', 'SM_LightStrip', *off(*MAST, MAST_AT + 45 * k, PLATFORMS[0][1] * math.cos(math.radians(22.5)) + 8), MAST_LOW + PLATFORMS[0][0] - 10, yaw=MAST_AT + 45 * k, scale=(0.4, 0.33, 0.4))
p.lamp('Cistern_Light_Mast', *off(*MAST, MAST_AT + 12, 105), MAST_LOW + 1420, 30, 1400, color=COLD, strip=0)
MAST_DRY = 45
mast_run = still('Cistern_Mast_Run', *MAST, LAKE[0], -MAST_DRY, MAST_DRY / 26.0, 0, two, hide_at_end=True, loop_sound='Water_Rain_Loop', loop_volume=1.0, sound_radius=6000.0)
for i, (k, turn, wide) in enumerate(((0, -45, 0.62), (0, 45, 0.80), (0, 90, 0.5), (0, -135, 0.6), (1, 0, 0.26), (1, 90, 0.42), (1, -90, 0.50))):
    high, reach = PLATFORMS[k]
    a = p.single(f'Cistern_Mast_Fall_{i}', 'SM_Cistern_Stream', *off(*MAST, MAST_AT + turn, reach * math.cos(math.radians(22.5)) + 10), LAKE[0], MAST_AT + turn, scale=(1, wide, 1),
                 data=(map_z(MAST_LOW + high), map_z(LAKE[2] - MAST_DRY), MAST_DRY, 0.9 + 0.31 * i))
    p.attach(a, mast_run)

# --- 9. Controls and spheres -------------------------------------------------------------------------------------------------------------------------------------------

p.sphere('Sphere_Lake', *c(186, 5930), L0, 6, view=-84, later=[(L('Crank_Valve_1'), 96), (L('Chain_Valve_2'), -84)])
p.sphere('Sphere_Ring_Low', *c(96, 5930), L1, 276, view=6, reach=1250)          # before the gap of ring 1. As far beside the rib as Sphere_Lake
p.crank('Crank_Valve_1', *c(CRANK, 5924), L0 + 110, CRANK - 180, driven=L('Cistern_Water_1'), turns=CRANK_TURNS, rows=[(L('Cistern_Gate_1'), ACT.MOVE_TO_END, GATE_1), (L('Cistern_Water_1_End'), ACT.MOVE_TO_END, 0.2)])

CHAIN_REACH, ARM = 5755, 600                # it hangs beside the railing. One stands at the wall and looks over it at the lake
p.chain('Chain_Valve_2', *c(CHAIN, CHAIN_REACH), L1 + 150, CHAIN, [
    (L('Cistern_Water_2'), ACT.MOVE_TO_END, 0.8), (L('Cistern_Mast_Run'), ACT.MOVE_TO_END, 12.0), (L('Cistern_Gate_2'), ACT.MOVE_TO_END, GATE_2), (L('Cistern_Gate_Loop'), ACT.MOVE_TO_END, GATE_2 + 1.5)], up=ARM - L1 - 150)
p.add('Way/Arm', 'SM_Crane_Sheave', *c(CHAIN, CHAIN_REACH + 45), ARM, yaw=CHAIN, scale=(0.5, 0.6, 0.5))
for s in (-1, 1):
    p.turned('Way/Arm', *off(*c(CHAIN, CHAIN_REACH + 45), CHAIN + 90, s * 15), ARM + 92, 60, 5, 116, CHAIN, collide=False)
p.turned('Way/Arm', *c(CHAIN, 5860), ARM + 130, 300, 46, 42, CHAIN)
strut('Way/Arm', (*c(CHAIN, 5730), ARM + 112), (*c(CHAIN, 5985), ARM + 330), 16)
p.turned('Way/Arm', *c(CHAIN, 5930), ARM + 62, 160, 92, 140, CHAIN)         # here it goes into the wall

p.sphere('Sphere_Tower', *c(285, 443), L0, 285, view=195, later=[(L('Lever_Plug'), 15)])
p.lever('Lever_Plug', *LEVER, L0 + 115, LEVER_YAW, [
    (L('Cistern_Winch'), ACT.POWER_ON, 0.1), (L('Cistern_Plug'), ACT.MOVE_TO_END, 0.5), (L('Cistern_Water_3'), ACT.MOVE_TO_END, 2.0), (L('Cistern_Catch'), ACT.MOVE_TO_END, 2.0),
    (L('Cistern_Swirl'), ACT.POWER_ON, 1.0), (L('Cistern_Whirl'), ACT.MOVE_TO_END, 2.0), (L('Cistern_Foam'), ACT.MOVE_TO_END, 0.8), (L('Cistern_Lid'), ACT.MOVE_TO_END, 5.3), (L('Cistern_Winch'), ACT.POWER_OFF, 5.6),
    (L('Cistern_Afloat'), ACT.MOVE_TO_END, 2.0), (L('Row_Cistern_Wall'), ACT.POWER_ON, ON_WALL), (L('Glow_Cistern_Wall'), ACT.POWER_ON, ON_WALL),
    (L('Row_Cistern'), ACT.POWER_ON, CROWN), (L('Glow_Cistern'), ACT.POWER_ON, CROWN), (L('Row_Cistern_Gallows'), ACT.POWER_ON, GALLOWS), (L('Row_Thread_Cistern'), ACT.POWER_ON, ON_WALL),
    (L('Row_Cistern_Columns'), ACT.POWER_ON, COLUMNS), (L('Glow_Cistern_Columns'), ACT.POWER_ON, COLUMNS), (L('Cistern_Runoff'), ACT.MOVE_TO_END, GATE_3),
    (L('Cistern_Whirl_Out'), ACT.MOVE_TO_END, 37.0), (L('Cistern_Swirl'), ACT.POWER_OFF, 47.0), (L('Cistern_Gate_3'), ACT.MOVE_TO_END, GATE_3)])
p.sphere('Sphere_Drowned', *rooms.at(6950, -RV), LB, ROOMS + 90, view=ROOMS + 180)

# --- 10. The sump: down through the hole, out through a vault ----------------------------------------------------------------------------------------------------------------------

hole, frame = rp.door(6, -45, 0, HX, HY, SUMP)
OUT = (hole[0] + hole[1]) / 2
p.rows('Sump/Walls', [(*q[:3], q[3] - 1.2, *q[4:]) if 'Floor' in q[0] or q[0] == 'SM_Block' else q for q in rp.round_room(6, FLOOR - 100 - SUMP, [hole], HX, HY, SUMP, floor=True, seed=4, style='water')] + frame)     # its floor lies a little lower, because that of the vault reaches into the room
SUMP_LANDINGS = [(FLOOR - SUMP, True)]
SUMP_YAW = SINK_IN - 30 - 630               # so that the landing at the top looks towards SINK_IN
p.rows('Sump/Stair', rp.spiral(HX, HY, SUMP, SUMP_YAW, FLOOR - SUMP, SUMP_LANDINGS)[0])
# What one sees from the floor of the sump is the lower side of this stair: ribs of iron across it, and two lamps between them. It rises by 400 a turn, and is level at the top
for a in (-222, -199, -176, -156, -131, -108, -88, -62, -39, -2, 21, 46, 69):
    z = FLOOR - 34 if a > 30 else FLOOR - 67 + a * 400 / 360
    p.turned('Sump/Ribs', *off(HX, HY, a, 184), z + 3, 244, 8, 16, a, collide=False)
for a in (-20, -210):
    x, y = off(HX, HY, a, 190)
    z, slope = FLOOR - 67 + a * 400 / 360, math.degrees(math.atan(400 / math.tau / 190))
    p.ceiling_lamp('', x, y, z - 120, a + 90, length=90, gap=10, color=COLD, light=False)
    c0, s0, down = *rp.direction(a + 90), 0.25 * GLOW_BACK      # the glow lies a hand below the slope
    p.add('Glow', 'SM_LightStrip_Glow', x + c0 * down * math.sin(math.radians(slope)), y + s0 * down * math.sin(math.radians(slope)), z - 7 - down * math.cos(math.radians(slope)),
          yaw=a + 90, pitch=slope - 90, scale=(0.25, 0.25, 0.25))
p.rail('Sump/Rail', *off(HX, HY, SINK_IN + 28.5, 78), *off(HX, HY, SINK_IN + 28.5, 296), FLOOR)
start = off(HX, HY, OUT, 640)
bend = EXIT[0], start[1] - (EXIT[0] - start[0])
vault = [(*start, SUMP), (*bend, SUMP), (EXIT[0], OPEN, SUMP)]
p.rows('Sump/Vault', rp.curve(vault, 'vault'))
p.block('Exit', EXIT[0] - 220, EXIT[0] + 220, EXIT[1], EXIT[1] + 110, SUMP - 60, SUMP + 600)
p.cut_block('Exit', (EXIT[0], EXIT[1] + 55, SUMP + 100), 240, 110, SUMP, SUMP + 260)
for s in (-1, 1):
    p.block('Exit/Frame', *sorted((EXIT[0] + s * 118, EXIT[0] + s * 146)), EXIT[1] + 100, EXIT[1] + 128, SUMP - 1, SUMP + 288, collide=False)
p.block('Exit/Frame', EXIT[0] - 147, EXIT[0] + 147, EXIT[1] + 100, EXIT[1] + 130, SUMP + 258, SUMP + 290, collide=False)
p.door('Cistern_Door', EXIT[0], EXIT[1] + 52, SUMP, -90, areas=['cistern', 'spiral'])

# --- 10a. The water without end (V9). Everything one can stand on. What is out there belongs to place_basin.py ----------------------------------------------------------------------------------

p.block('Quay/Floor', 6800, 7225, EXIT[1] + 105, SHORE_Y + 340, SUMP - 70, SUMP)
p.block('Quay/Floor', 6800, BRINK, SHORE_Y + 340, OPEN, SUMP - 70, SUMP)
p.block('Quay/Wall', 6780, 6850, EXIT[1] + 105, OPEN + 6, SUMP - 80, FLOOR - 98)
for x0, x1, z0 in ((6780, 6852, SUMP - 60), (7148, 7262, SUMP - 60), (6851, 7149, SUMP + 318)):         # around the end of the vault
    p.block('Quay/Portal', x0, x1, OPEN - 8, OPEN + 44, z0, FLOOR - 98)
p.block('Quay/Beam', 7120, 7262, EXIT[1] + 105, OPEN, SUMP + 505, FLOOR - 97)                             # what is left of the wall that was here
p.block('Quay/Posts', 7196, 7262, -5346, -5280, SUMP - 1, SUMP + 506)
p.turned('Quay/Posts', 7229, -5722, SUMP + 74, 62, 70, 76, 4)
for x, y, high, pitch, turn in ((7214, -5706, 122, 80, 20), (7243, -5712, 150, 71, 100), (7222, -5741, 96, 84, 230), (7244, -5738, 131, 62, 300)):
    p.add('Quay/Rods', 'SM_Block', x, y, SUMP + 60 + high / 2, yaw=turn, pitch=pitch, scale=(high / 100, 0.025, 0.025))
for x, y, size, turn in ((7170, -5668, 46, 25), (7122, -5782, 30, 60), (7262, -5636, 34, 10), (6905, -5590, 24, 40), (7196, -5790, 20, 75)):
    p.turned('Quay/Rubble', x, y, SUMP + 0.42 * size, size, 0.8 * size, 0.5 * size, turn, pitch=9)
for y in (-5480, -5700, -5925):             # and of the vault
    p.block('Quay/Ribs', 6849, 6874, y - 14, y + 14, SUMP - 1, SUMP + 250 - (y % 7) * 9, collide=False)
# The wall in the south goes down to the bottom, and once more as far as its reflection
for i, (x0, x1) in enumerate(((7216, 8700), (8700, 10150), (10150, STAGE_END + 60))):
    p.block('Quay/Back', x0, x1, SHORE_Y - 40, SHORE_Y + i % 2, 2 * WATER_LOW - FLOOR + 72, FLOOR - 72)
p.rail('Quay/Rail', BRINK - 9, -5268, BRINK - 9, -5440, SUMP)

p.ledge('Quay/Pier', '+y', SHORE_Y, 7225, PIER, SUMP, wide=340, rails=[(BRINK + 20, 7790)])
p.block('Quay/Pulpit', PULPIT[0], PIER, SHORE_Y + 340, PULPIT[1], SUMP - 44, SUMP)
for y in (PULPIT[1] - 60, PULPIT[1] - 230):
    p.block('Quay/Pulpit', PULPIT[0] + 12, PIER - 12, y - 30, y + 30, SUMP - 98, SUMP - 43, collide=False)
for x in (PULPIT[0] + 60, PIER - 60):
    p.block('Quay/Pulpit', x - 32, x + 32, SHORE_Y + 200, PULPIT[1] - 14, SUMP - 132, SUMP - 42, collide=False)
x, y = (PULPIT[0] + PIER) / 2, PULPIT[1] - 150
p.turned('Quay/Legs', x, y, SUMP - 99, 170, 130, 2 * (SUMP - 99 - WATER_LOW), 0)                         # stands on its reflection, like everything out there
p.turned('Quay/Legs', x, y, SUMP - 97, 300, 190, 60, 0, collide=False)
p.rail('Quay/Rail', PULPIT[0] + 9, SHORE_Y + 344, PULPIT[0] + 9, PULPIT[1] - 9, SUMP)
p.rail('Quay/Rail', PULPIT[0] + 9, PULPIT[1] - 9, PIER - 9, PULPIT[1] - 9, SUMP)
p.rail('Quay/Rail', PIER - 9, PULPIT[1] - 9, PIER - 9, PULPIT[1] - 148, SUMP)


STAIR_Y = SHORE_Y + 148                     # middle of the stairs. They have railings
for x, z in ((STAIR_1, SUMP - STEP), (STAIR_2, STAGE)):
    p.add('Quay/Stairs', 'SM_Cistern_Stair', x, STAIR_Y, z - 0.5, yaw=180, scale=(1, 1.02, 1), collide=True)
p.ledge('Quay/Landing', '+y', SHORE_Y, STAIR_1, REST_X, SUMP - STEP, wide=303, rails=[(STAIR_1 + 2, REST_X - 2)])
p.block('Quay/Stage', STAIR_2, STAGE_END, SHORE_Y - 10, SHORE_Y + 520, STAGE - 24, STAGE)
for x in (STAIR_2 + 50, (STAIR_2 + STAGE_END) / 2, STAGE_END - 50):
    p.block('Quay/Stage', x - 20, x + 20, SHORE_Y - 5, SHORE_Y + 506, STAGE - 52, STAGE - 23, collide=False)
    for y in (SHORE_Y + 90, SHORE_Y + 470):
        p.turned('Quay/Legs', x, y, STAGE - 50, 34, 34, 2 * (STAGE - 50 - WATER_LOW), 0, collide=False)
for x in (STAIR_2 + 14, STAGE_END - 14):    # bollards
    p.turned('Quay/Legs', x, SHORE_Y + 500, STAGE + 62, 26, 26, 90, 0)
p.block(CLIP, 7262, STAGE_END + 2600, SHORE_Y - 60, -2600, CATCH - 40, CATCH)

# Somebody lives from what comes down with the water: paper boats that were let go on the lake are hung up to dry like clothes
p.post_lamp('Stage', STAIR_2 + 190, SHORE_Y + 60, STAGE, 90, 15, 1500, 225, trail=True, reach=1000)
for name, x, y, turn in (('SM_Stool', STAIR_2 + 330, SHORE_Y + 130, 70), ('SM_Bucket_Dented', STAIR_2 + 395, SHORE_Y + 86, 10), ('SM_Boots', STAIR_2 + 262, SHORE_Y + 48, 95),
                         ('SM_Kettle', STAIR_2 + 430, SHORE_Y + 142, 200), ('SM_Blankets', STAIR_2 + 88, SHORE_Y + 70, 4), ('SM_Fishing_Pole', STAGE_END - 70, SHORE_Y + 330, 12)):
    p.rows('Quay/Things', rp.thing(name, x, y, STAGE, turn))
string = (STAIR_2 + 420, SHORE_Y + 6, STAGE + 206), (STAGE_END - 40, SHORE_Y + 74, STAGE + 196)
p.turned('Quay/Things', STAGE_END - 40, SHORE_Y + 78, STAGE + 204, 7, 7, 206, 0, collide=False)
strut('Quay/String', *string, 0.9)
for i, t in enumerate((0.08, 0.2, 0.31, 0.47, 0.6, 0.71, 0.88)):
    x, y, z = (a + (b - a) * t for a, b in zip(*string))
    p.add('Quay/Things', 'SM_Paper_Boat', x, y, z - 10.5, yaw=8 + 14 * (i % 3) + 180 * (i % 2), pitch=(78, 70, 84, 74)[i % 4])
for x, y, turn in ((STAGE_END - 118, SHORE_Y + 262, 30), (STAGE_END - 96, SHORE_Y + 236, 80), (STAGE_END - 131, SHORE_Y + 229, 140)):        # the last ones it brought
    p.add('Quay/Things', 'SM_Paper_Boat', x, y, STAGE, yaw=turn)

# Above it hangs a chain. It lights the lamps on their posts in the water one after another, 600 m of them, up to where somebody else lives
x, y = STAIR_2 + 585, SHORE_Y + 118
p.block('Quay/Chain', x - 9, x + 9, SHORE_Y - 6, y + 22, STAGE + 452, STAGE + 474, collide=False)
strut('Quay/Chain', (x, SHORE_Y, STAGE + 392), (x, y - 20, STAGE + 458), 10)
p.chain('Chain_Basin', x, y, STAGE + 150, 90, [(L('Row_Basin_Lane'), ACT.POWER_ON, 0.6), (L('Row_Basin_Lane_Twin'), ACT.POWER_ON, 0.6),
                                               (L('Row_Basin_End'), ACT.POWER_ON, 12.5), (L('Row_Basin_End_Twin'), ACT.POWER_ON, 12.5)])
# Whoever comes to the edge sees it give way: twice as much water from then on
p.trigger('Trigger_Basin', PULPIT[0] - 420, PIER, SHORE_Y, PULPIT[1], SUMP - 20, SUMP + 240, [(L('Basin_Flap'), ACT.MOVE_TO_END, 0.8), (L('Basin_Fall_More'), ACT.MOVE_TO_END, 1.5)])

# --- 10b. The door beside the crank. One of the first things to see here, and it only opens from the other side ------------------------------------------------------------------------------

p.door('Door_Lake', *c(SHORTCUT, 6080), L0, SHORTCUT, height=290, areas=['spiral', 'cistern'], needs=L('Button_Lake'), stays=True)
p.add('Light', 'SM_LightStrip', *c(SHORTCUT, 6055), L0 + 1, yaw=SHORTCUT, scale=(0.6, 0.585, 0.2))         # cold light below it
p.add('Way/Door', 'SM_Door', *c(SHORTCUT - 2.8, 5998), L0 + 103, yaw=SHORTCUT - 2.8, scale=(0.25, 0.14, 0.125), collide=False)          # where a button would be is only a plate

# --- 11. Somebody waited here ---------------------------------------------------------------------------------------------------------------------------------------------------------------

for angle, reach, yaw in ((246.05, 5915, 20), (246.3, 5898, 75), (246.12, 5880, 140)):         # a small fleet at the wall behind the crank, one more floats on the lake
    p.add('Things', 'SM_Paper_Boat', *c(angle, reach), L0, yaw=yaw)

# --- Light ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

NEAR = 5945                                 # in front of the round wall, the lamps find it from there


def ring_lamp(label, angle, z, intensity=15, radius=1900, haze=0, light=True, color=None, high=1.0, trail=False):
    """Below the first ledge the lamps are cold: all of that was drowned once. `trail`: dark until the player comes, see on_trail()."""
    if trail:
        p.wall_lamp(label, *c(angle, NEAR), z + 288, angle + 180, intensity, radius, 160, light=light, high=high, trail=True, reach=1300)
        return
    color = color or (WARM if z > L0 - 100 else COLD)
    p.wall_lamp(label, *c(angle, NEAR), z + 288, angle + 180, intensity, radius, 160, light=light, glow=haze, color=color, high=high)
    glow(angle, R - 14, z + 288, warm=color == WARM)


def light_row(label, lamps, mesh, interval, scale=(1, 1, 1), roll=0.0, **more):
    """Like p.light_row(), for any mesh and exactly at these places. `lamps`: (x, y, z, yaw)"""
    x0, y0, z0 = lamps[0][:3]
    a = p.spawn(unreal.StratumLightRow, label, f'{p.tag}/Light', x0, y0, z0)
    p.put(a, lamp_mesh=p.mesh(mesh), interval=float(interval), **more)
    p.put(a, lamps=[unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(yaw=yaw, roll=roll), scale=list(scale)) for x, y, z, yaw in lamps])
    return a


def glow_row(label, lamps, interval, roll=0.0, **more):
    """What a row of lamps does to the wall behind them. `lamps`: (angle, radius of the wall, z). Its real lights hang GLOW_BACK in front of the wall and light the hall."""
    return light_row(label, [(*c(angle, reach - GLOW_BACK), z, angle + 180) for angle, reach, z in lamps], 'SM_LightStrip_Glow', interval, roll=roll, thud=False, **more)


COLD_LIGHT = unreal.Color(r=COLD[0], g=COLD[1], b=COLD[2], a=255)
p.ceiling_lamp('Entrance', 475, 0, 200, 0, 7, 1100, 130, trail=True)
ring_lamp('Shore', 192, L0, 17, 2100, trail=True)
ring_lamp('Crank', 244.4, L0, 8.1, 2100, 240, color=COLD)       # beyond the crank, so it also shows the shut door
ring_lamp('Ring_1', 121, L1, 10, 2400)
ring_lamp('Gap', 77.4, L1, 8.5, 2100)
ring_lamp('Ring_1c', 26, L1, 7, 1800)
ring_lamp('Chain', -4, L1, 9, 2000, 220)
ring_lamp('Stairs_C', RING_C[0] - FLIGHT - REST / 2, L1 - 350, 8, 1900, 170)        # at the head of the stairs, just below the water: it comes out first when the chain is pulled
ring_lamp('Ring_2', 306, L2, 7.5, 1900)
ring_lamp('Bridge', 277, L2, 9, 2200, 220)
ring_lamp('Stairs_2', RING_2[0] - FLIGHT - REST / 2, L2 - STEP, 9, 2000)
ring_lamp('Ledge_A', 199, LA, 9, 2100)
# Cold lamps are more than twice as bright as warm ones with the same number, see p.lamp(). The rest only glows. One sees them through the water before they come out of it
for angle, z in ((212, L0), (222, L0), (165, L0), (152, L0), (142, L0), (131.5, L0 - 70), (101, L1), (90, L1), (66, L1), (58.5, L1), (12, L1),
                 (316, L2), (293, L2), (256, L2), (222, LA), (211, LA), (185, LA), (158, LA), (117.5, LB), (LEDGE_B[0] - FLIGHT - REST / 2, LB - STEP), (92, FLOOR), (87, FLOOR)):
    if z > L0 - 100:
        ring_lamp(f'Shore_{angle:g}'.replace('.', '_'), angle, z, light=False, trail=True)
    else:
        ring_lamp('', angle, z, light=False)
p.wall_lamp('', *c(-3.6, NEAR), ARM + 40, 176.4, length=200, light=False, color=COLD)            # the arm of the chain, seen across the whole lake
p.wall_lamp('Tower_Stair', *c(240, 326), L2 + 560, 60, 10, 1400, 70, slope=90, color=COLD)
p.wall_lamp('', *c(4, 326), L0 + 260, 184, length=70, slope=90, light=False, color=COLD)
p.wall_lamp('Balcony', *c(255, 440), L0 + 270, 255, 17, 1400, 110, glow=200, trail=True, reach=900)
for angle in (180, 300, 60):                # three rows of lamps down the tower. It is the gauge of the lake: one after another comes out of the water
    for z in range(-3900, 1400, 250):
        if not -230 < z < 130:
            p.wall_lamp('', *c(angle, 445), z, angle, length=130, slope=90, color=COLD, light=False, bare=True)
for k in range(24):
    p.wall_lamp('', *c(15 * k + 7.5, NEAR), TOP - 90, 15 * k + 187.5, length=240, color=COLD, light=False, high=0.8)

# On the columns, FLOOR + 640. Six of them burn below the water, one sees from the tower that there is something. The other six come on when they are out of it
UPRIGHT = [15 * k + 7.5 for k in (0, 5, 8, 12, 17, 20)]
SLEEPING = [15 * k + 7.5 for k in (14, 18, 10, 22, 3, 6)]
for angle in UPRIGHT + SLEEPING:
    p.wall_lamp('', *c(angle, 4430), FLOOR + 640, angle + 180, length=200, slope=90, color=COLD, light=False, dead=angle in SLEEPING)
for angle in UPRIGHT:
    glow(angle, 4452, FLOOR + 640, 90)
light_row('Row_Cistern_Columns', [(*c(a, 4426.5), FLOOR + 640, a + 180) for a in SLEEPING], 'SM_LightStrip', 0.35, (1.15, 0.51, 1.06), 90.0)
glow_row('Glow_Cistern_Columns', [(a, 4452, FLOOR + 640) for a in SLEEPING], 0.35, 90.0)

# Down the round wall, one lamp every EVERY s just when the lake has sunk past it, on both sides of the plug. (angle, radius of the wall there, z)
EVERY = 0.9
wall_row = [(220.3, 5964, -1289), (250.5, 5964, -1331), (213.6, 6000, -1385), (258.6, 6000, -1448), (205.4, 6000, -1513), (264.3, 6000, -1578), (184.6, 5986, -1642), (275.1, 6000, -1707),
            (189.3, 6000, -1772), (280.8, 5967, -1837), (176.9, 6000, -1902), (290.1, 5980, -1966)]
p.light_row('Row_Cistern_Wall', [(*c(a, NEAR), z, a + 180) for a, _, z in wall_row], length=220, high=0.9, interval=EVERY, cold=True, max_lights=0)
glow_row('Glow_Cistern_Wall', [(a, wall - 14, z) for a, wall, z in wall_row], EVERY)
for a, z in ((245.2, -1560), (174.4, -1560), (256.8, -1760)):
    p.wall_lamp('', *c(a, NEAR), z, a + 180, length=220, high=0.9, dead=True)

# The line of docs/spoilers/REASON.md goes down into the lake here. Its bulbs wake with the lamps, as the water leaves them
p.thread('Cistern', 'Row_Thread_Cistern', interval=1.3)

# The crown above the arches, from behind the plug to both sides. A third of it is dead, two of these hang askew. The real lights belong to the 2nd, 6th, 10th and 14th
crown = [225, 210, 240, 195, 255, 270, 180, 165, 300, 120, 330, 90, 345, 15, 60, 45]
FACE = 4452                                 # the flat side of the arches
p.light_row('Row_Cistern', [(*c(a, FACE - 12), FLOOR + 1694, a + 180) for a in crown], length=220, high=0.9, interval=0.22, cold=True, max_lights=0)
glow_row('Glow_Cistern', [(a, FACE - 10, FLOOR + 1694) for a in crown], 0.22, max_lights=4, light_intensity=480.0, light_radius=4400.0, light_color=COLD_LIGHT)
for a in range(0, 360, 15):
    if a not in crown:
        askew = a in (285, 75)
        p.wall_lamp('', *c(a + (0.6 if askew else 0), FACE - 12), FLOOR + (1672 if askew else 1694), a + 180, length=220, high=0.9, dead=True, slope=27 if askew else 0)

ring_lamp('', SHORTCUT + 4.6, L0, light=False, color=COLD)          # cold, behind the shut door. The warm ones between it and the lamp at the crank come on with Button_Lake
back_row = [SHORTCUT - 3.45, SHORTCUT - 6.4]
p.light_row('Row_Cistern_Lake', [(*c(a, NEAR), L0 + 288, a + 180) for a in back_row], length=160, high=1.0, interval=0.4, max_lights=0)
light_row('Glow_Cistern_Lake', [(*c(a, R - 14 - GLOW_BACK), L0 + 288, a + 180) for a in back_row], 'SM_LightStrip_Glow_Warm', 0.4, thud=False, max_lights=0)

# Two lamps below the beam of the gallows. The first one lights the plug and the floor, and through the hole the sump: from there rim, chain and plug stand black against it
light_row('Row_Cistern_Gallows', [(*off(HX, HY, 135, s * 330), WHEEL + 68 - FLOOD_UP - 6, 45) for s in (1, -1)], 'SM_Cistern_Flood', 0.8,
          max_lights=1, light_intensity=340.0, light_radius=3000.0, light_color=COLD_LIGHT)

# No lamp hangs in the middle of the dome: what there is of light up there comes through the hole
p.lamp('Cistern_Light_Dome', *c(BREAK, 3350), 2250, 260, 7000, color=COLD, strip=0)
for y, z in ((1500, 2600), (3650, 2600), (2500, 3420), (4300, 3420), (1200, 4300), (3000, 4300), (5200, 4300), (2100, 5150)):
    p.add('Light', 'SM_LightStrip', 13040 if z == 2600 else 12740 if z == 3420 else 13240 if z == 4300 else 12890, y, z - 80, yaw=180, scale=(1, 0.6, 0.8))

for x, y in ((6560, 3150), (6080, 1700), (5620, 420), (5180, -900)):            # the last meters across the floor, seen from the tower as four sparks below the water
    p.turned('Light/Posts', x, y, FLOOR + 300, 9, 9, 300, 60)
    p.turned('Light/Posts', x, y, FLOOR + 300, 16, 150, 8, 60, collide=False)
    p.add('Light', 'SM_LightStrip', x, y, FLOOR + 285, yaw=60, scale=(1, 0.35, 0.6))

p.ceiling_lamp('Valve_Room', *valve.at(6565, VALVE_V), L1 + 420, VALVES - 90, 20, 1700, 170, gap=200, color=COLD)            # right in front of the large valve
for s in (-1, 1):
    p.wall_lamp('', *valve.at(6600, s * (VS - 60)), L1 + 300, VALVES - s * 90, length=150, color=COLD, light=False)
p.wall_lamp('Rooms_High', *rooms.at(6900, RV - 60), LA + 290, ROOMS - 90, 34, 2500, 160, color=COLD)
p.wall_lamp('', *rooms.at(6950, -RV + 60), LB + 300, ROOMS + 90, length=160, color=COLD, light=False)
p.lamp('Cistern_Rooms_Puddle', *rooms.at(*WET), LB + 90, 55, 2300, yaw=0, color=COLD, strip=0)
p.wall_lamp('', *off(HX, HY, 157, 540), SUMP + 270, -23, length=90, light=False, color=COLD)
c0, s0 = rp.direction(-45)
for i, t in enumerate((0.16, 0.5, 0.84)):
    x, y = start[0] + (bend[0] - start[0]) * t, start[1] + (bend[1] - start[1]) * t
    p.wall_lamp('Vault' if i == 1 else '', x - s0 * 110, y + c0 * 110, SUMP + 128, 225, 5, 1500, 90, color=COLD, light=i == 1)
p.wall_lamp('Quay', 6890, -5815, SUMP + 236, 0, 5, 1500, 110, color=COLD)                            # weak: it is the water that counts
p.wall_lamp('Landing', (STAIR_1 + REST_X) / 2, SHORE_Y + 40, SUMP - STEP + 230, 90, 5, 1500, 110, color=COLD)

# A floodlight on the wall behind the plug, about as high as the eyes on the lookout: so its mirror image lies in the middle between both, on the whirl, however low the water is.
# When the water is gone it shines on the plug and the floor of the hall
FLOOD = (*c(LOOK, NEAR), 352)
p.wall_lamp('', *FLOOD, LOOK + 180, length=210, high=1.3, color=COLD, light=False)
p.spot('Cistern_Light_Whirl', *c(LOOK, 5880), FLOOD[2], (HX, HY, -2300), 1700, 5450, 27, 8, False)

# --- Mist and water ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# Black and cold white. Turquoise belongs to `spiral` and `fans`

AIR = (0.0150, 0.0172, 0.0200)
p.haze('Cistern_Air_Far', CX + 3300, 900, 420, 1700, 3900, 800, AIR, noise=0.35)
p.haze('Cistern_Air_Above', 12900, 3600, 3800, 1400, 2900, 1750, tuple(3.4 * v for v in AIR), top=0.3, noise=0.45)          # what is behind the hole in the dome stands black in it
p.haze('Cistern_Air_Beam', *above(3500, 0), 1900, 900, 900, 1300, tuple(1.3 * v for v in AIR), top=0.8, noise=0.5, pitch=0)
for i, (angle, reach) in enumerate(((305, 3000), (25, 2900), (140, 2900))):         # the drowned hall
    shown(p.haze(f'Cistern_Drowned_{i}', *c(angle, reach), FLOOR + 650, 1500, 1500, 620, tuple(1.5 * v for v in AIR), noise=0.3), BELOW_IT)
shown(p.haze('Cistern_Spray', HX, HY, FLOOR + 1150, 620, 620, 1250, tuple(2.5 * v for v in AIR), noise=0.5), BELOW_IT)
# Below the plug, where the lamp of the gallows shines: seen from the sump, the bright ring behind the stair, the bars and the chain. Below the floor the light falls on through the grate
shown(p.haze('Cistern_Under_Plug', HX, HY, FLOOR + 240, 620, 620, 420, tuple(9.0 * v for v in AIR), noise=0.35), BELOW_IT)
shown(p.haze('Cistern_Shaft', HX, HY, FLOOR - 280, 335, 335, 520, tuple(2.6 * v for v in AIR), top=0.5, noise=0.4), BELOW_IT)
for i, (x, y) in enumerate((c(196, 4200), c(330, 3500), c(100, 2600))):             # drops out of the dome
    p.single(f'Cistern_Drops_{i}', 'SM_Drops', x, y, 1900)
for i, (x, y, z) in enumerate(((*rooms.at(*WET), RT - 112), (*rooms.at(7060, 640), RT - 112), (*valve.at(6380, -420), L1 + VH - 4), (*off(HX, HY, 20, 330), FLOOR - 104))):
    p.single(f'Cistern_Drip_{i}', 'SM_Drops', x, y, z, scale=(0.7, 0.7, 1))
p.single('Cistern_Rings_Rooms', 'SM_Drain_Rings', *rooms.at(*WET), LB + 5, scale=(0.6, 0.6, 1))

# Below the plug the last of the lake runs through the grate, thin threads of it, into a puddle, and on into the vault
for i, (angle, wide) in enumerate(((205, 0.62), (150, 0.34), (262, 0.4))):
    p.single(f'Cistern_Stream_{i}', 'SM_Cistern_Stream', *off(HX, HY, angle, 384), SUMP, angle + 180, scale=(1, wide, 1), data=(map_z(FLOOR - 14), map_z(SUMP - 38), 100, 0.21 + 0.3 * i))
for x, y, size, turn in ((*off(HX, HY, 200, 330), 1.7, 20), (*off(HX, HY, 268, 350), 1.2, 140), (*off(HX, HY, OUT - 14, 500), 1.1, 60)):
    p.add('Sump/Water', 'SM_Cistern_Pool', x, y, SUMP + 1.2, yaw=turn, scale=(size, size, 1))
p.single('Cistern_Rings_Sump', 'SM_Drain_Rings', *off(HX, HY, 200, 330), SUMP + 2.4, scale=(0.5, 0.5, 1))
for i, t in enumerate((0.1, 0.3, 0.47, 0.69, 0.9)):
    x, y = start[0] + (bend[0] - start[0]) * t, start[1] + (bend[1] - start[1]) * t
    p.add('Sump/Water', 'SM_Cistern_Pool', x + r.uniform(-20, 20), y + r.uniform(-20, 20), SUMP + 1.2, yaw=-45 + r.uniform(-8, 8), scale=(1.9, r.uniform(0.35, 0.6), 1))

# --- Sound --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

p.sound('Cistern_Lake', 'Cistern_Loop', CX, CY, 300, 0.3, 16000)         # quiet, like all water here: see WATER in make_sounds_strata.py
p.sound('Cistern_Hall', 'Cistern_Loop', *c(80, 2600), FLOOR + 300, 0.25, 9000, 0.78)
p.sound('Cistern_Stream', 'Water_Rain_Loop', *off(HX, HY, 205, 316), SUMP + 60, 0.4, 1400, 0.95)
p.sound('Cistern_Valves', 'Water_Pipe_Loop', *valve.at(7050, 0), L1 + 300, 0.16, 1500, 0.7)
p.link(p.sound('Cistern_Sink', 'Water_Plug_Loop', HX, HY, FLOOR - 100, 0.32, 4500, 0.7, closed_volume=0.0), door=L('Cistern_Water_3'))      # what is left of the roar

# --- Zones ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

DRY_LAND = ('basin',)                       # only the sump and the ledge see the water without end
p.here(-30, 905, -230, 230, -100, 420, 'cistern entry', without=DRY_LAND)
p.here(890, 13110, -6110, 6110, FLOOR - 60, 3650, 'cistern', without=DRY_LAND)
p.here(10500, 13400, 3000, 6600, L1 - 80, L1 + 700, 'cistern valves', without=DRY_LAND)
p.here(200, 4000, 3000, 6900, LB - 80, RT + 60, 'cistern rooms', without=DRY_LAND)
p.here(3850, 7300, -6500, -1650, SUMP - 100, FLOOR + 10, 'cistern sump')
p.here(6860, STAGE_END + 2700, SHORE_Y - 80, -2500, CATCH - 200, FLOOR - 105, 'cistern quay')
GREY = dict(fog_color=(0.0125, 0.0145, 0.0170), fog_glow=(0.038, 0.045, 0.053), ambient_color=(178, 190, 204), sun_color=(190, 204, 220))           # the mood of the stratum is teal
p.mood('Hall', 0, 14500, -6200, 7500, SUMP - 60, 3700, fog_z=FLOOR + 200, exposure=2.35, **GREY)
p.mood('Entry', 0, 900, -220, 220, -60, 400, priority=1, blend=2.0, fog_density=0.003, **GREY)
p.mood('Quay', 6860, STAGE_END + 2700, EXIT[1] + 30, -2500, CATCH - 200, FLOOR - 105, priority=2, blend=3.0, fog_z=WATER_LOW, fog_density=0.0062, fog_color=(0.0065, 0.0205, 0.0235),
       fog_glow=(0.018, 0.057, 0.064), ambient_color=(140, 195, 205))            # colder than `spiral`

# Where a fall leads to. They lie above each other and don't move: how deep somebody has fallen says how low the water was, and what is dry then.
# A fall counts from 2.6 m, or 9 m if nothing is below, with the middle of the body 90 above the feet
SKIN = 905, 13095, -6095, 6095
FAR = CX - 1500, CX + 1500, -1500, 1500     # around the tower
SPLIT = 8110                                # x of the gap in ring 1
shore, first, second = (*c(175.5, WALK), L0), (*c(95, WALK), L1), (*c(74, WALK), L1)
# In all of these lies the disc below the lake (Cistern_Catch) at one time: who lands on it is in the water and has to be brought back, although it is only 3 m deep
p.fall_zone('Fall_Cistern_Shore', SKIN[0], FAR[0], SKIN[2], SKIN[3], -480, 900, shore, -5, no_way_out=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Shore_South', FAR[0], FAR[1], SKIN[2], FAR[2], -480, 900, shore, -5, no_way_out=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ring_West', SKIN[0], FAR[0], SKIN[2], SKIN[3], -1150, -481, first, 5, no_way_out=True, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ring_South', FAR[0], FAR[1], SKIN[2], FAR[2], -1150, -481, first, 5, no_way_out=True, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ring_Gap', FAR[0], SPLIT, FAR[3], SKIN[3], -1150, -481, first, 5, no_way_out=True, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ring_North', SPLIT + 1, FAR[1], FAR[3], SKIN[3], -1150, -481, second, -16, no_way_out=True, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ring_East', FAR[1] + 1, SKIN[1], SKIN[2], SKIN[3], -1150, -481, second, -16, no_way_out=True, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Tower', FAR[0], FAR[1], FAR[2], FAR[3], -1150, 900, (*c(300, 585), L0), 210, no_way_out=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Bridge', *SKIN, -2500, -1151, (*c(276.5, WALK), L2), 100, no_way_out=True, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ledge_A', *SKIN, -3250, -2501, (*c(223, WALK), LA), 133, only_own_place=True, water='Cistern_Lake')
p.fall_zone('Fall_Cistern_Ledge_B', *SKIN, FLOOR, -3251, (*c(121, WALK), LB), 31, only_own_place=True, water='Cistern_Lake')
LOWEST = CATCH - 260, FLOOR - 160
p.fall_zone('Fall_Cistern_Quay', 6860, 8250, SHORE_Y - 60, -2500, *LOWEST, (7060, -5880, SUMP), 25)
p.fall_zone('Fall_Cistern_Pier', 8251, STAIR_2 - 420, SHORE_Y - 60, -2500, *LOWEST, (8540, SHORE_Y + 170, SUMP), 35)
p.fall_zone('Fall_Cistern_Stage', STAIR_2 - 419, STAGE_END + 2700, SHORE_Y - 60, -2500, *LOWEST, (STAIR_2 + 330, SHORE_Y + 300, STAGE), 35)

# --- Route ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


def along(first, last, z, step=8):
    n = max(1, math.ceil(abs(last - first) / step))
    for i in range(n + 1):
        p.go('walk', *c(first + (last - first) * i / n, WALK), z)


def stairs(head, z, rise, count=2):
    for k in range(count):
        a = head - k * (FLIGHT + REST)
        p.go('walk', *c(a, 5815), z - k * rise)
        p.go('walk', *c(a - FLIGHT, 5815), z - (k + 1) * rise)


def aim(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def points(rows):
    for q in rows:
        p.go('walk', *q)


p.go('walk', 450, 0, 0)
p.go('walk', 880, 0, 0)
p.go('shot', '01_Lake', 0, 3)
p.go('walk', 1168, 0, 0)
along(179, 173.5, L0)
p.go('walk', *c(171.25, 5790), 0)
p.go('shot', '02_Shore', -9, -38)
p.go('fall', *c(171.25, 5350), more=' Fall_Cistern_Shore')
along(178, 187, L0)
p.go('expect', 'Sphere_Lake')
along(195, CRANK - 1, L0)
p.go('walk', *c(CRANK, 5840), L0)
p.go('crank', 'Crank_Valve_1')
p.go('wait', 'Cistern_Water_1', 1)
p.go('shot', '03_FiveMeters', 72, -14)
along(240, FIRST[0] + 1.5, L0)
p.go('wait', 'Cistern_Gate_1', 1)
p.go('shot', '04_FirstStair', 40, -24)
stairs(FIRST[0], L0, L0 - L1, 1)
along(RING_A[1] - 1, RING_A[0] + 2, L1)
p.go('expect', 'Sphere_Ring_Low')
p.go('shot', '05_Gap', -14, -8)
p.go('jump', *c(RING_A[0] + 0.55, WALK), *c(RING_B[1] - 0.9, WALK), L1)
along(77, MIDDLE[VALVE_DOORS[0]] + 0.3, L1)
points([(*c(MIDDLE[VALVE_DOORS[0]], WALK), L1), (*valve.at(6080, V1), L1), (*valve.at(6530, V1), L1), (*valve.at(6530, 470), L1)])
p.go('shot', '06_ValveRoom', aim(valve.at(6530, 470), valve.at(6840, VALVE_V - 40)), 10)
points([(*valve.at(6530, V2), L1), (*valve.at(6080, V2), L1), (*c(MIDDLE[VALVE_DOORS[1]], WALK), L1)])
along(34, CHAIN + 1.5, L1)
p.go('walk', *c(CHAIN, 5852), L1)
p.go('shot', '07_Chain', 172, 4)
p.go('use', 'Chain_Valve_2')
p.go('sleep', 6.0)
p.go('shot', '08_SevenMeters', 196, -18)
p.go('wait', 'Cistern_Water_2', 1)
along(CHAIN - 1.5, RING_C[0] + 1.5, L1)
p.go('wait', 'Cistern_Gate_2', 1)
stairs(RING_C[0], L1, (L1 - L2) / 2)
along(RING_2[1] - 1, LOOP - 1.25, L2)
p.go('wait', 'Cistern_Gate_Loop', 1)
climb = rp.spiral_points(SX, SY, L2, LOOP - 60, L0 - L2, LOOP_LANDINGS)
climb = [(*loop(241, -130), L2)] + [q for q in climb if q[2] > L2 + 1 and q[2] < L0 - 1] + [(*off(SX, SY, LOOP + 28, 195), L0), (*loop(241, 130), L0), (*c(LOOP + 1.25, WALK), L0)]
points(climb)
p.go('shot', '09_LoopedBack', 48, -13)
points(climb[::-1])
p.go('walk', *c(LOOP - 1.25, WALK), L2)
along(252, 270, L2)
p.go('walk', CX, -5350, L2)
p.go('shot', '10_Bridge', 90, 6)
p.go('walk', CX, -3000, L2)
p.go('walk', CX, -620, L2)
up = rp.spiral_points(CX, CY, L2, 240, L0 - L2, TOWER_LANDINGS)
up = [(CX, -500, L2), (*c(270, 195), L2)] + [q for q in up if L2 + 1 < q[2] < L0 - 1] + [(*c(303, 195), L0), (*c(330, 195), L0), (*c(330, 430), L0), (*c(330, 585), L0)]
points(up)
for a in (315, 300, 285):
    p.go('walk', *c(a, 585), L0)
p.go('expect', 'Sphere_Tower')
for a in (265, 245, LOOK):
    p.go('walk', *c(a, 585), L0)
p.go('walk', *lookout(874, -10), L0)
p.go('shot', '11_Lookout', LOOK, -26)
p.go('walk', *lookout(812, 68), L0)
p.go('use', 'Lever_Plug')
p.go('walk', *lookout(874, -10), L0)
p.go('sleep', 5.0)
p.go('shot', '12_Whirl', LOOK, -32)
p.go('sleep', 9.5)
p.go('shot', '13_HallComesUp', LOOK, -34)
p.go('sleep', 11.0)
p.go('shot', '13_Crown', LOOK - 8, -40)
p.go('wait', 'Cistern_Water_3', 1)
p.go('shot', '14_Drained', LOOK - 4, -52)
for a in (LOOK, 245, 265, 285, 300, 315):
    p.go('walk', *c(a, 585), L0)
points(up[::-1])
p.go('walk', CX - 120, -1400, L2)
p.go('shot', '15_AbyssBelowTheBridge', -122, -36)
p.go('walk', CX, -5350, L2)
along(270, RING_2[0] + 1.5, L2)
p.go('wait', 'Cistern_Gate_3', 1)
stairs(RING_2[0], L2, STEP)
along(LEDGE_A[1] - 1, 200, LA)
p.go('shot', '16_LedgeA', 10, -14)
along(192, MIDDLE[ROOM_DOORS[0]] + 0.3, LA)
points([(*c(MIDDLE[ROOM_DOORS[0]], WALK), LA), (*rooms.at(6000, D1), LA), (*rooms.at(6480, D1 + 40), LA), (*rooms.at(STAIR_U, 1400), LA), (*rooms.at(STAIR_U, HEAD_V + 20), LA)])
p.go('shot', '17_DrownedRooms', aim(rooms.at(STAIR_U, HEAD_V + 20), rooms.at(6560, -560)), -27)
for k in range(2):
    points([(*rooms.at(STAIR_U, HEAD_V - 1100 * k), LA - STEP * k), (*rooms.at(STAIR_U, HEAD_V - 800 - 1100 * k), LA - STEP * (k + 1))])
points([(*rooms.at(7450, -920), LB), (*rooms.at(6950, -1420), LB)])
p.go('expect', 'Sphere_Drowned')
points([(*rooms.at(6480, D2), LB), (*rooms.at(6000, D2), LB), (*c(MIDDLE[ROOM_DOORS[1]], WALK), LB)])
along(120, LEDGE_B[0] + 0.5, LB)
stairs(LEDGE_B[0], LB, STEP)
p.go('walk', *c(LAND - 1.5, 5600), FLOOR)
p.go('walk', CX, 4950, FLOOR)
p.go('shot', '18_Floor', -92, 14)
p.go('walk', CX, 4050, FLOOR)
p.go('walk', 6800, 2900, FLOOR)
p.go('walk', 6250, 1100, FLOOR)
p.go('shot', '19_LookingBack', 60, 22)
p.go('walk', 5500, -700, FLOOR)
down = rp.spiral_points(HX, HY, SUMP, SUMP_YAW, FLOOR - SUMP, SUMP_LANDINGS)
points([(*off(HX, HY, SINK_IN, 760), FLOOR), (*off(HX, HY, SINK_IN, 440), FLOOR + 8), (*off(HX, HY, SINK_IN - 4, 195), FLOOR)] + [q for q in down if q[2] < FLOOR - 1][::-1])
points([(*off(HX, HY, 100, 230), SUMP), (*off(HX, HY, 82, 420), SUMP), (*off(HX, HY, 40, 430), SUMP), (*off(HX, HY, 0, 430), SUMP)])
p.go('shot', '20_UpThroughTheHole', 170, 52)
points([(*off(HX, HY, OUT, 470), SUMP), (*off(HX, HY, OUT, 720), SUMP), (*off(*bend, 135, 260), SUMP), (bend[0], bend[1] - 260, SUMP), (7150, -5610, SUMP)])
p.go('shot', '21_Quay', 22, -3)
p.go('fall', BRINK + 330, -5640, more=' Fall_Cistern_Quay')
points([(7080, SHORE_Y + 180, SUMP), (PIER - 130, SHORE_Y + 180, SUMP), (PIER - 130, PULPIT[1] - 110, SUMP)])
p.go('sleep', 5.0)
p.go('shot', '22_WaterWithoutEnd', 16, -3)
points([(PIER - 130, STAIR_Y, SUMP), (PIER, STAIR_Y, SUMP), (STAIR_1, STAIR_Y, SUMP - STEP), (REST_X, STAIR_Y, SUMP - STEP), (STAIR_2, STAIR_Y, STAGE), (STAIR_2 + 480, SHORE_Y + 240, STAGE)])
p.go('shot', '23_Stage', 175, -4)
p.go('walk', STAIR_2 + 585, SHORE_Y + 200, STAGE)
p.go('use', 'Chain_Basin')
p.go('walk', STAGE_END - 160, SHORE_Y + 400, STAGE)
p.go('sleep', 14.0)
p.go('shot', '24_Lane', 24, 3)
p.go('shot', '25_Fall', 92, 6)
points([(STAIR_2 + 100, STAIR_Y, STAGE), (STAIR_2, STAIR_Y, STAGE), (REST_X, STAIR_Y, SUMP - STEP), (STAIR_1, STAIR_Y, SUMP - STEP), (PIER, STAIR_Y, SUMP), (7080, SHORE_Y + 180, SUMP),
        (EXIT[0], EXIT[1] + 330, SUMP)])
p.go('wait', 'Cistern_Door', 1)
p.go('walk', EXIT[0], EXIT[1] + 20, SUMP)

p.reflection('Cistern_Entry', 450, 0, 180, 600)
p.reflection('Cistern_Lake', *c(214, 2900), 450, 7600)
p.reflection('Cistern_Hall', *c(40, 2600), FLOOR + 700, 2700)
p.reflection('Cistern_Valves', *valve.at(6560, 0), L1 + 260, 1500)
p.reflection('Cistern_Rooms', *rooms.at(6900, -300), LB + 420, 2000)
p.reflection('Cistern_Sump', *off(HX, HY, 20, 430), SUMP + 230, 800)
p.reflection('Cistern_Vault', *off(*bend, 135, 1200), SUMP + 170, 1300)
p.reflection('Cistern_Quay', 7900, -5700, SUMP + 180, 1700)
p.reflection('Cistern_Stage', STAIR_2 + 500, SHORE_Y + 420, STAGE + 190, 1500)
p.bench('461_Lake', *c(179, WALK), 165, 0, 0)
p.bench('462_Chain', *c(CHAIN, 5852), L1 + 165, 180, -8)
p.bench('463_Bridge', CX, -5350, L2 + 165, 90, 2)
p.bench('464_Lookout', *lookout(874, -10), L0 + 165, LOOK, -38)
p.bench('465_Drowned', *c(170, WALK), LA + 165, 8, -12)
p.bench('476_BasinQuay', 7150, -5610, SUMP + 165, 22, -3)
p.bench('477_Basin', PIER - 130, PULPIT[1] - 110, SUMP + 165, 16, -3)
p.bench('478_BasinStage', STAGE_END - 160, SHORE_Y + 400, STAGE + 165, 24, 3)
p.bench('479_BasinFall', STAGE_END - 160, SHORE_Y + 400, STAGE + 165, 92, 6)
# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Cistern_Stream_Air', 3, ((10900, 2250, 2350), (7900, 3300, 1700), (4000, 1500, 900), (3900, -1700, 100)), speed=4, color=(0.018, 0.028, 0.034))

RESULT = p.finish()

# The actors with the glow of the lamps and with the lines of the lake only exist now. Drawn before the lake, see the top of this file
for a in p.actors.get_all_level_actors():
    if a.actor_has_tag(p.tag) and a.get_actor_label().startswith(('Glow_SM_LightStrip_Glow', 'Hall_Tide_')):
        a.modify(True)
        shown(a, BELOW_IT, 'instances')
p.levels.save_current_level()
place_lib.lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
