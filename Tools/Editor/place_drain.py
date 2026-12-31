"""Stratum 3, the drain: inside a pipe of 4 m, out of the warm vault of the line down to the first echo of the lake. Units are cm, own coordinates.
Needs build_kit_pipes.py, build_kit_drain.py (the puddles) and build_kit_deep.py (what one sees below the crack).

       0  x 100     round inlet behind the door of the line. High in its wall the open end of a small pipe: the way back, once `fans` has opened Flap_Drain
          x 1300    the pipe winds towards +Y. A small side pipe ends at a grate high in the wall of the well (5500, -900)
          x 9400    the silo: Sphere_Drain, Chain_Lid. The lid lies on the stairs down. Behind it the pipe breaks off, 12 m above black water
   -1000            back below the first pipe, into a round room without any light where five small pipes begin. Only the paint that answers the own lamp tells which one goes on, the
                    others end after a few meters. Then on to a mouth 2 m above the floor of the well. Nobody gets up there again, that is what the flap is for
   -1200  (5500, -900)   the well with Flap_Drain. On to the crack, where the pipe is torn apart, and into the hall with the black water that one saw from above
          x 16300   the last bends, a round room with a pool, the exit at (23000, 4000)

The way back (loop L5 of docs/spoilers/WORLD_LOOPS.md): well -1165, small pipe up to a silo (floor -565), ladder, small pipe up to 240 in the wall of the inlet. One drops 2.4 m there.
Row_Drain_Back shows it once the wind has opened the flap. A button at its end pushes iron steps out of the wall of the inlet, from then on it works in both directions.

View V4: below the pipes the crack gets wider and wider, and 9 m further down this layer ends. Under it bridges, a tower that machines still build and light from 500 m deeper.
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
import build_kit_pipes as kit
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
from place_lib import ACT, CLIP, COLD, L

p = place_lib.Place('drain')
r = p.rng
r_own = random.Random(3051)                 # for what came later, so that the rest stays as it was

# --- Numbers to tune ------------------------------------------------------------------------------------------------------

LOW, WELL = -1000, -1200                    # floors: the pipe below, and everything after the well
BASE = -1                                   # floors of the rooms lie a little below those of the pipes, so nothing flickers
R, END = 600, 594                           # radius of all round rooms, and where the pipes end, flush with their collars
INLET = 700, 0
WELL_AT = 5500, -900
SILO_X = 9400                               # its y follows from the bends
LAST_AT = 21800, 4000                       # the room with the pool

BACK, BACK_Z = 305, 240                     # where the small pipe ends in the wall of the inlet
FLAP_AT, SILL = 195, 35                     # direction of the flap in the well, and how high the small pipe lies above the floor
NEST_Z, LADDER = -565, 540                  # floor of the silo behind the flap

LID_LIFT, LID_SPEED = 560, 45.0
CHAIN_AT, CHAIN_OUT, SPHERE_AT, STAIR_AT = 250, 505, 214, 300          # directions in the silo, and how far the chain hangs from its middle

HX0, HX1, HY0, HY1 = 11700, 16300, 400, 4600            # the hall inside
BASIN, WATER, ROOF = -1700, WELL - 60, 460
COLUMNS_X, COLUMNS_Y = (12850, 14000, 15150), (1450, 2500, 3550)
COLUMN_R = 85                               # of SM_Drain_Column
EDGE, HALF = 230, 210                       # gaps to jump over, and half a side of the blocks around the columns
IN_Y, OUT_Y = 800, 1700                     # entrance and exit of the hall
DROPS = ((13425, 3025), (15700, 2900))      # where drops make rings on the water

COLD_AIR = (176, 208, 235)                  # behind the grate of the pipe below
GREEN = (152, 238, 196)                     # what comes through the gratings. The fans have the teal
PALE = (178, 236, 212)                      # the large light in the hall


def d(at, angle, reach):
    return at[0] + reach * math.cos(math.radians(angle)), at[1] + reach * math.sin(math.radians(angle))


def towards(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


# --- Water ------------------------------------------------------------------------------------------------------------------

# Water is a mirror, and in Forward each thing mirrors one reflection capture: the one nearest to its middle. So every piece of water is an actor of its own, many
# instances together would all show the hall. The engine also only looks that capture up again when a thing moves. Without that the water showed the lamps of the
# train cabin, as two white lines. So all of it hangs on something that moves by half a millimeter now and then.
breath = p.mover('Drain_Water', 'SM_Water_Disc', HX0 + 1000, 2500, WATER, (0, 0, 0.05), 10, sounds=None, cycle_pause=1.0, cycle_ramp=0.05, loop_sound='None', start_sound='None', stop_sound='None')
breath.get_editor_property('moving_mesh').set_static_mesh(None)
WET = []


def water(x, y, z, wide, long=None, yaw=0.0, puddle=True):
    """A round piece of water. `wide` and `long`: half its size in cm. Its middle has to be inside of a reflection capture. A puddle has a torn border and a wet rim outside of it."""
    WET.append((x, y, z))
    long = long or wide
    if puddle:
        long, wide = long + 34, wide + 26
        a = p.single(f'Drain_Water_{len(WET)}', 'SM_Drain_Puddle', x, y, z, yaw, scale=(long / 100, wide / 100, 1), data=(long, wide, 0.37 * len(WET)), folder='Water')
    else:
        a = p.single(f'Drain_Water_{len(WET)}', 'SM_Water_Disc', x, y, z, yaw, scale=(long / 1000, wide / 1000, 1), folder='Water')
    p.attach(a, breath)


# --- Pipes ------------------------------------------------------------------------------------------------------------------


class Pipe:
    """The big pipe along the corners of rp.way(). `special`: pieces that are different, as (leg, cm from its first corner to the middle of the piece, mesh, left).
    Without a mesh a gap of EDGE stays open there."""

    def __init__(self, group, points, special=()):
        self.points, self.z = points, points[0][2]
        self.heading = [towards(a, b) for a, b in zip(points, points[1:])]
        parts, _ = rp.layout(points, 'pipe')
        legs = [part for part in parts if part[0] == 'go']
        assert len(legs) == len(points) - 1
        gone = {i: [] for i in range(len(legs))}
        for leg, s, mesh, left in special:
            half = 200 if mesh else EDGE / 2
            gone[leg].append((s - half, s + half))
            if mesh:
                for part in (mesh, f'{mesh}_Lining'):
                    p.add(group, part, *self.at(leg, s + (200 if left else -200)), self.z, yaw=self.heading[leg] + (180 if left else 0), collide=part == mesh)
        for i, (_, a, b, heading) in enumerate(legs):
            low, high = (math.dist(points[i][:2], q[:2]) for q in (a, b))
            assert all(s0 >= low - 1 and s1 <= high + 1 for s0, s1 in gone[i]), (group, i, low, high)
            for s0, s1 in rp.free_parts(low, high, gone[i]):
                p.rows(group, rp.pieces_on_leg('SM_BigPipe_Straight', 1000, (*self.at(i, s0), self.z), (*self.at(i, s1), self.z), heading))
        for part in parts:
            if part[0] == 'turn':
                _, a, heading, angle, b = part
                p.rows(group, [rp.piece_on_turn(f'SM_BigPipe_Bend_{abs(angle):.0f}', a, heading, angle, b)])

    def at(self, leg, s, side=0.0):
        """A place on a leg, `s` cm from its first corner, `side` cm to the right."""
        c, q = rp.direction(self.heading[leg])
        x, y = self.points[leg][:2]
        return x + c * s - q * side, y + q * s + c * side

    def walk(self):
        return rp.curve_points(self.points, 'pipe')

    def conduit(self, side, gaps=(), up=247.0, off=166.0):
        """A line of iron pipe along the wall, above the lamps, held by clamps. `side`: 1 right, -1 left. `gaps`: (leg, from, to) where it is torn off."""
        runs = []
        parts, _ = rp.layout(self.points, 'pipe')
        leg = -1
        for part in parts:
            if part[0] == 'go':
                leg += 1
                low, high = (math.dist(self.points[leg][:2], q[:2]) for q in part[1:3])
                runs += [(self.at(leg, s0, side * off), self.at(leg, s1, side * off)) for s0, s1 in rp.free_parts(low, high, [(a, b) for i, a, b in gaps if i == leg])]
            else:                                       # three straight pieces through a bend
                _, a, heading, angle, b = part
                turn = math.copysign(1, angle)
                c, q = rp.direction(heading + 90 * turn)
                mid, reach = (a[0] + c * rp.PIPE_TURN, a[1] + q * rp.PIPE_TURN), rp.PIPE_TURN - side * turn * off
                bend = [d(mid, heading - 90 * turn + angle * i / 3, reach) for i in range(4)]
                runs += list(zip(bend, bend[1:]))
        for a, b in runs:
            long, yaw = math.dist(a, b), towards(a, b)
            n = max(1, round(long / 900))
            for i in range(n):
                x, y = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
                p.add('Pipe/Conduit', 'SM_Pipe', x, y, self.z + up, yaw=yaw, pitch=-90, scale=(0.09, 0.09, (long / n + 1) / 1000))
            for i in range(round(long / 260)):
                t = (i + 0.5) * 260 / long
                if t < 0.97:
                    c, q = rp.direction(yaw + 90 * side)
                    x, y = (a[k] + (b[k] - a[k]) * t + (c, q)[k] * 6 for k in (0, 1))
                    p.turned('Pipe/Conduit', x, y, self.z + up + 9, 7, 26, 18, yaw, collide=False)

    def lamp(self, label, leg, s, side, up=205, intensity=10, radius=1200, length=130, **more):
        """On the wall of the pipe, which leans over it up there. `side`: 1 right, -1 left."""
        lean = -math.degrees(math.asin((up - rp.PIPE_AXIS) / rp.PIPE_RADIUS))
        p.wall_lamp(label, *self.at(leg, s), self.z + up, self.heading[leg] - 90 * side, intensity, radius, length, lean=lean, **more)

    def puddle(self, leg, s, long=300, wide=88, side=0.0):
        water(*self.at(leg, s, side), self.z + r.uniform(1.4, 1.9), wide, long, self.heading[leg])

    def skylight(self, name, leg, s, intensity=95, haze=1.0):
        """What shines through the grate of SM_Drain_Skylight. Without shadows of the bars, those would cost too much here."""
        x, y = self.at(leg, s)
        p.add('Light/Skylights', 'SM_LightStrip', x, y, self.z + kit.SHAFT_LID - 9, yaw=self.heading[leg], scale=(4, 0.40, 0.6))
        p.spot(p.name_of(f'Light_{name}'), x, y, self.z + 505, (x, y, self.z), intensity, 1300, 44, 6, False, GREEN)
        p.haze(p.name_of(f'Shaft_{name}'), x, y, self.z + 330, 78, 78, 330, tuple(haze * v for v in (0.017, 0.052, 0.038)), top=0.8)
        self.puddle(leg, s, r.uniform(150, 210), 95)


def collar(at, angle, z, small=False):
    """In a round wall, around a pipe with its floor at z."""
    p.add('Collars', 'SM_Drain_Collar_Small' if small else 'SM_Drain_Collar', *d(at, angle, R), z, yaw=angle + 180, collide=True)


def big_hole(angle, z, base):
    return angle - 20, angle + 20, max(z - 58 - base, 0), z + 357 - base


def small_hole(angle, z, base):
    return angle - 15, angle + 15, max(z - 42 - base, 0), z + 236 - base


def duct(group, a, b):
    """The small pipe between two points on its floor."""
    long = math.dist(a, b)
    n = max(1, round(long / 500))
    yaw, pitch = towards(a, b), math.degrees(math.asin((b[2] - a[2]) / long))
    for i in range(n):
        p.add(group, 'SM_Drain_Duct', *(a[k] + (b[k] - a[k]) * i / n for k in range(3)), yaw=yaw, pitch=pitch, scale=(long / n / 500, 1, 1), collide=True)
    assert abs(pitch) < 20


def round_rail(group, at, radius, first, last, z):
    """A railing along a circle: chords of 15 degrees, posts and an invisible wall."""
    n = round((last - first) / 15)
    for i in range(n):
        a, b = d(at, first + (last - first) * i / n, radius), d(at, first + (last - first) * (i + 1) / n, radius)
        for h in (38, 74, 110):
            p.turned(group, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + h, math.dist(a, b) + 1.2, 5, 5, towards(a, b), collide=False)
    p.rows(group, rp.posts(radius, first, last, *at, z))
    p.rows(CLIP, rp.clip_arc(radius, z, first, last, *at))


def cable(group, a, b, thick=0.35):
    """A straight piece of cable between two points."""
    p.add(group, 'SM_Cable', *a, yaw=towards(a, b), pitch=math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2]))), scale=(math.dist(a, b) / 1000, thick, thick))


def hanging(group, pipe, leg, s, long, side, sag=0.10):
    """Cables below the roof of the big pipe, from clamp to clamp."""
    up = 150 + math.sqrt(200 ** 2 - side ** 2) - 14
    x, y = pipe.at(leg, s, side)
    p.add(group, 'SM_Garland_A', x, y, pipe.z + up - 125 * sag, yaw=pipe.heading[leg] - 90, scale=(0.22, long / 2003, sag))
    for t in (0, long):
        p.turned(group, *pipe.at(leg, s + t, side), pipe.z + up + 16, 9, 46, 24, pipe.heading[leg], collide=False)


def portal(at, angle, z):
    p.rows('Portals', [rp.on_wall('SM_Portal', 6, angle, *at, z, out=26)])


# --- 1. The inlet -------------------------------------------------------------------------------------------------------------

p.rows('Inlet/Walls', rp.round_room(6, 1000, [(165, 195, 0, 300), big_hole(0, 0, BASE), small_hole(BACK, BACK_Z, BASE)], *INLET, BASE, floor=True, roof='dome', seed=3, style='water'))
portal(INLET, 180, BASE)
for s in (-1, 1):                           # between the wall of the line and this one
    p.block('Inlet/Entry', 0, 64, *sorted((s * 123, s * 262)), BASE - 20, 402)
p.block('Inlet/Entry', 0, 64, -262, 262, 291, 401)
collar(INLET, 0, 0)
collar(INLET, BACK, BACK_Z, small=True)
p.ring_of_blocks('Inlet/Hoops', *INLET, 700, 572, 64, 46, 24, collide=True)
p.ring_of_blocks('Inlet/Hoops', *INLET, 60, 578, 60, 62, 24, lambda a: not 24 < a % 360 < 160 and not 200 < a % 360 < 336 or 270 < a % 360 < 316)         # not where the steps come out
for a, size in ((63, 0.42), (70, 0.26), (117.5, 0.34)):         # pipes down the wall that end above the floor
    p.add('Inlet/Pipes', 'SM_Pipe', *d(INLET, a, 536 - 60 * size), 130, yaw=a, scale=(size, size, 0.95))
    for z in (300, 640, 930):
        p.turned('Inlet/Pipes', *d(INLET, a, 560), z, 100, 150 * size, 26, a, collide=False)
water(820, 70, BASE + 1.6, 150, 240, 20)

# --- 2. The first pipe ---------------------------------------------------------------------------------------------------------

w = rp.way((INLET[0] + END, 0, 0), 0, (1456, 30), (2300, 30), (2200, -30), (1900, -30), 500)
w[-1] = (SILO_X - END, w[-1][1], 0)
c, s = rp.direction(30)
SIDE = (WELL_AT[0] - w[1][0]) * c + (WELL_AT[1] - w[1][1]) * s         # the side pipe leaves at a right angle and points at the middle of the well
top = Pipe('Pipe/Top', w, [(0, 760, 'SM_Drain_Skylight', False), (1, SIDE, 'SM_Drain_Side', True), (3, 950, 'SM_Drain_Skylight', False)])
SILO = SILO_X, w[-1][1]

SIDE_YAW = top.heading[1] - 90
duct('Pipe/Side', (*top.at(1, SIDE, -kit.SIDE_OUT - 10), 0), (*d(WELL_AT, SIDE_YAW + 180, END), 0))
collar(WELL_AT, SIDE_YAW + 180, 0, small=True)
p.add('Pipe/Side', 'SM_Drain_Grate', *d(WELL_AT, SIDE_YAW + 180, R + 34), 0, yaw=SIDE_YAW + 180, collide=True)


def in_side(before, side):
    """A place in the side pipe, `before` its grate."""
    x, y = d(WELL_AT, SIDE_YAW + 180, R + 34 + before)
    c, s = rp.direction(SIDE_YAW + 90)
    return x + c * side, y + s * side


p.rows('Things', rp.thing('SM_Bucket_Tall', *in_side(100, 58), 0.4, 20))        # somebody sat here above the well and ate
p.rows('Things', rp.thing('SM_Plate', *in_side(88, -56), 0.4, 75))
for leg, s, long, wide, side in ((0, 420, 260, 80, 20), (1, 700, 420, 90, -10), (1, 1250, 260, 70, 34), (2, 620, 380, 84, 0), (2, 1500, 330, 92, 14), (3, 420, 200, 66, -30), (3, 1450, 260, 84, 10),
                                 (4, 500, 420, 90, 0)):
    top.puddle(leg, s, long, wide, side)

top.conduit(1)
for leg, s, long, side in ((0, 950, 460, -92), (1, 260, 640, -96), (1, 900, 610, -88), (2, 380, 690, -96), (2, 1070, 720, -90), (3, 1340, 420, -94)):
    hanging('Pipe/Cables', top, leg, s, long, side)
# The torn cable of the dead lamp, out of both of its ends
cable('Pipe/Cables', (*top.at(1, 409, -185), 197), (*top.at(1, 372, -152), 276), 0.25)
cable('Pipe/Cables', (*top.at(1, 372, -152), 276), (*top.at(1, 262, -96), 322), 0.25)
cable('Pipe/Cables', (*top.at(1, 551, -185), 196), (*top.at(1, 556, -190), 118), 0.25)

# --- 3. The silo: a lid on the stairs, and the pipe that breaks off ----------------------------------------------------------------

p.rows('Silo/Walls', rp.round_room(6, 1000, [big_hole(180, 0, BASE), big_hole(0, 0, BASE)], *SILO, BASE, roof='dome', seed=5, style='water'))
p.rows('Silo/Walls', rp.round_room(6, 940, [big_hole(240, LOW, LOW + BASE)], *SILO, LOW + BASE, floor=True, seed=6, style='water'))
collar(SILO, 180, 0)
collar(SILO, 0, 0)
collar(SILO, 240, LOW)
p.ring_of_blocks('Silo/Floor', *SILO, -1.0, 525, 390, 60, 24, collide=True)            # its hole is a little smaller than the lid
p.ring_of_blocks('Silo/Floor', *SILO, -61, 353, 44, 38, 24, first=7.5)
for i in range(12):
    p.turned('Silo/Beams', *d(SILO, 30 * i + 7.5, 486), -60.6, 232, 26, 46, 30 * i + 7.5, collide=False)
    p.turned('Silo/Beams', *d(SILO, 30 * i + 7.5, 560), -104, 70, 22, 90, 30 * i + 7.5, pitch=-38, collide=False)
p.ring_of_blocks('Silo/Hoops', *SILO, 640, 572, 64, 46, 24)
p.ring_of_blocks('Silo/Hoops', *SILO, LOW + 520, 574, 60, 40, 24)
p.rows('Silo/Stairs', rp.spiral(*SILO, LOW, STAIR_AT - 210, 1000, [(1000, True)])[0])
for i in range(4):                          # over the gap between the stairs and the floor
    p.turned('Silo/Bridge', *d(SILO, STAIR_AT - 22.5 + 15 * i, 322), -0.2 - 0.7 * (i % 2), 70, 90, 6, STAIR_AT - 22.5 + 15 * i)
round_rail('Silo/Rail', SILO, 364, STAIR_AT + 32, STAIR_AT + 328, 0)
for i in range(30):                         # worn iron edges on the upper treads, so that one sees from above that this is a stair
    p.turned('Silo/Edges', *d(SILO, STAIR_AT - 29.3 - 15 * i, 179), 1.6 - rp.SPIRAL_TURN / 24 * max(i - 0.5, 0), 222, 6, 5, STAIR_AT - 29.3 - 15 * i, collide=False)
for a in (-14, 0, 14):
    p.turned('Silo/Edges', *d(SILO, STAIR_AT + a, 195), 1.2, 246, 5, 4, STAIR_AT + a, collide=False)
p.add('Silo/Edges', 'SM_Drain_Cap', *SILO, 0, collide=False)                # on the end of the column, over the edge of the landing

lid = p.mover('Drain_Lid', 'SM_Drain_Lid', *SILO, 0, (0, 0, LID_LIFT), LID_SPEED, sounds='weight', acceleration=40.0, start_sound='Chain_Tighten', sound_radius=4500.0)
p.attach(p.single('Drain_Lid_Cable', 'SM_Cable', *SILO, kit.LID_HUB + 18, pitch=90, scale=(0.75, 2.4, 2.4)), lid)            # its upper end stays in the drum, also when the lid is up
DRUM = 900
p.block('Silo/Drum', SILO[0] - 58, SILO[0] + 58, SILO[1] - 58, SILO[1] + 58, DRUM, 1232, False)
p.turned('Silo/Drum', *SILO, 1000, 1196, 50, 66, CHAIN_AT, collide=False)              # from wall to wall, through the drum and over the chain
p.turned('Silo/Drum', *SILO, 1008, 1196, 22, 82, CHAIN_AT, collide=False)
p.turned('Silo/Drum', *d(SILO, CHAIN_AT, CHAIN_OUT), 936, 66, 74, 40, CHAIN_AT, collide=False)
HANDLE = d(SILO, CHAIN_AT, CHAIN_OUT)
p.chain('Chain_Lid', *HANDLE, 150, CHAIN_AT - 90, [(L('Drain_Lid'), ACT.MOVE_TO_END, 0.5), (L('Row_Drain_Stairs'), ACT.POWER_ON, 1.4)], travel=35, up=750)

p.turned('Silo/Plate', *d(SILO, SPHERE_AT, 590), 218, 60, 152, 220, SPHERE_AT)
STAND = d(SILO, SPHERE_AT, 560 - 130)
p.sphere('Sphere_Drain', *d(SILO, SPHERE_AT, 560), BASE, SPHERE_AT + 180, view=towards(STAND, HANDLE), later=[(L('Chain_Lid'), towards(STAND, d(SILO, STAIR_AT, 400)))], stand=130)

BREAK = HX0 + 60                            # here the pipe ends, inside of the hall
p.rows('Pipe/Broken', rp.pieces_on_leg('SM_BigPipe_Straight', 1000, (SILO[0] + END, SILO[1], 0), (BREAK - 150, SILO[1], 0), 0))
p.add('Pipe/Broken', 'SM_BigPipe_End', BREAK - 150, SILO[1], 0, collide=True)
p.add('Collars', 'SM_Drain_Collar', HX0, SILO[1], 0, collide=True)
for x, long in ((10500, 350), (11350, 330)):
    water(x, SILO[1] + 8, 1.6, 90, long)

# --- 4. The pipe below ------------------------------------------------------------------------------------------------------------

# Two parallel lines of 240 degrees, one from the silo and one into the well. Between them the dark room: one comes in from the first line and has to find the small pipe to the second one.
# The own lamp is needed here, and nowhere else. Who has none finds the way as well, by trying: nothing in here is deep
LIP = 560                                   # the last pipe sticks a little out of the wall of the well
LEAD = 1100, 500                            # from the silo to a bend, and on to the dark room
lead = Pipe('Pipe/Below', rp.way((*d(SILO, 240, END), LOW), 240, (LEAD[0], 30), LEAD[1]))
DARK = d(lead.points[-1][:2], 270, END)
RIGHT_ONE = 150                             # at a right angle to the second line, and behind the back of whoever comes in
apart = -(DARK[0] - WELL_AT[0]) * rp.direction(RIGHT_ONE)[0] - (DARK[1] - WELL_AT[1]) * rp.direction(RIGHT_ONE)[1]         # from the room to that line
JOIN = d(DARK, RIGHT_ONE, apart)
BEHIND, TO_WELL = 700, math.dist(JOIN, WELL_AT) - LIP       # the second line also goes on in the wrong direction, and ends there
INFLOW = BEHIND + 950                       # something came in here once, behind a grate. Far enough ahead to be seen from where the small pipe ends
LIGHT_AT = BEHIND + 1500                    # the first light again, one sees it from where the small pipe ends
below = Pipe('Pipe/Below', rp.way((*d(JOIN, 60, BEHIND), LOW), 240, BEHIND + TO_WELL), [(0, BEHIND, 'SM_Drain_Side', False), (0, INFLOW, 'SM_Drain_Side', False), (0, LIGHT_AT, 'SM_Drain_Skylight', False)])
assert math.dist(below.points[-1][:2], d(WELL_AT, 60, LIP)) < 1
for leg, s, long, wide, side in ((0, 420, 300, 84, 0), (1, 330, 190, 74, -18)):
    lead.puddle(leg, s, long, wide, side)
for s, long, wide, side in ((BEHIND + 420, 260, 90, 22), (LIGHT_AT + 560, 300, 90, 10), (BEHIND + TO_WELL - 330, 330, 100, 0)):
    below.puddle(0, s, long, wide, side)
lead.conduit(1)
below.conduit(-1)
mouth, back = (below.at(0, INFLOW, kit.SIDE_OUT + v) for v in (10, 420))
duct('Dark/Inflow', (*mouth, LOW), (*back, LOW))
p.turned('Dark/Inflow', *below.at(0, INFLOW, kit.SIDE_OUT + 452), LOW + 262, 60, 330, 330, 330)
p.add('Dark/Inflow', 'SM_Drain_Grate', *below.at(0, INFLOW, kit.SIDE_OUT + 70), LOW, yaw=150, collide=True)
p.lamp('Drain_Inflow', *below.at(0, INFLOW, kit.SIDE_OUT + 300), LOW + 190, 9, 800, strip=0, color=COLD_AIR)
p.spot('Drain_Inflow_Across', *below.at(0, INFLOW, kit.SIDE_OUT + 330), LOW + 150, (*below.at(0, INFLOW, -120), LOW + 60), 70, 1000, 24, 5, False, COLD_AIR)        # it falls through the grate onto the other wall
p.haze('Drain_Inflow', *below.at(0, INFLOW, kit.SIDE_OUT + 40), LOW + 105, 130, 130, 105, (0.010, 0.016, 0.022), noise=-0.8)      # pale air in its mouth: from the side one sees that it goes on
water(*below.at(0, INFLOW, 96), LOW + 1.6, 62, 150, below.heading[0] + 8)
for q, out, high in ((JOIN, 60, 1.0),):     # the end of the second line: a plate, and a flap that has not moved for a long time
    x, y = d(q, out, BEHIND - 4)
    p.turned('Dark/End', *d((x, y), out, 30), LOW + 372, 60, 440, 440, out)
    p.add('Dark/End', 'SM_Drain_Flap', *d((x, y), out, -10), LOW, yaw=out + 180, collide=True)

p.rows('Dark/Walls', rp.round_room(6, 620, [big_hole(90, 0, BASE), *(small_hole(a, 0, BASE) for a in (RIGHT_ONE, 195, 240, 330, 15))], *DARK, LOW + BASE, floor=True, roof='flat', seed=12, style='water'))
collar(DARK, 90, LOW)
p.ring_of_blocks('Dark/Hoops', *DARK, LOW + 430, 574, 60, 40, 24)
p.add('Dark/Column', 'SM_Drain_Column', *DARK, LOW + BASE - 1, scale=(1.25, 1.25, 0.63), collide=True)               # so that nobody sees all of them at once
p.ring_of_blocks('Dark/Column', *DARK, LOW + 26, 118, 40, 40, 12, collide=True)
p.ring_of_blocks('Dark/Column', *DARK, LOW + 620, 126, 60, 60, 12)
DEAD = 440                                  # the first one ends before it meets the pipe with the grate, which comes from the other line
for a, long in ((195, DEAD), (240, 260), (330, 380), (15, 700)):        # these end at a wall. The third one at a grate, the last one was somebody's
    collar(DARK, a, LOW, small=True)
    duct('Dark/Pipes', (*d(DARK, a, END), LOW), (*d(DARK, a, END + long), LOW))
    p.turned('Dark/Pipes', *d(DARK, a, END + long + 32), LOW + 262, 60, 330, 330, a)
collar(DARK, RIGHT_ONE, LOW, small=True)
duct('Dark/Pipes', (*d(DARK, RIGHT_ONE, END), LOW), (*d(DARK, RIGHT_ONE, apart - kit.SIDE_OUT - 10), LOW))
p.add('Dark/Pipes', 'SM_Drain_Grate', *d(DARK, 330, END + 318), LOW, yaw=150, collide=True)
p.add('Dark/Pipes', 'SM_Pipe', *d(DARK, 195, END + DEAD - 8), LOW + 96, yaw=195, pitch=90, scale=(0.5, 0.5, 0.03))
water(*d(DARK, 262, 330), LOW + BASE + 1.7, 150, 210, 40)
water(*d(DARK, 20, 380), LOW + BASE + 1.4, 90, 170, -30)
NICHE = d(DARK, 15, END + 560)              # somebody waited here
c, s = rp.direction(15)
beside = lambda u, v: (NICHE[0] + c * u - s * v, NICHE[1] + s * u + c * v)
p.rows('Things', rp.thing('SM_Blankets', *beside(60, 18), LOW + 2, 28, scale=(0.9, 0.9, 0.6)))
p.rows('Things', rp.thing('SM_Candle', *beside(-20, 52), LOW + 0.4, 0))
p.add('Things', 'SM_Cup', *beside(-34, 38), LOW + 0.4, yaw=130)

# Old paint, only seen in the own lamp. It points to the right for whoever looks at it. Lying on the floor its top points away from who reads it
def on_floor(sign, angle, reach, way, size=1.0):
    x, y = d(DARK, angle, reach)
    p.add('Dark/Marks', f'SM_Mark_{sign}', x, y, LOW + BASE + 0.4, yaw=way + 90, pitch=90, scale=(size, size, size), collide=False)


on_floor('Arrow', 90, 440, towards(d(DARK, 90, 440), d(DARK, RIGHT_ONE, 440)))
on_floor('Arrow', 122, 420, towards(d(DARK, 122, 420), d(DARK, RIGHT_ONE, 520)))
on_floor('Dots', RIGHT_ONE, 470, RIGHT_ONE, 0.9)
for a in (195, 240, 330, 15):
    on_floor('Bands', a, 480, a, 0.8)

# --- 5. The well -------------------------------------------------------------------------------------------------------------------

p.rows('Well/Walls', rp.round_room(6, 1700, [big_hole(60, LOW, WELL + BASE), small_hole(FLAP_AT, WELL + SILL, WELL + BASE), small_hole(SIDE_YAW + 180, 0, WELL + BASE), big_hole(0, WELL, WELL + BASE)],
                                   *WELL_AT, WELL + BASE, floor=True, roof='dome', seed=8, style='water'))
collar(WELL_AT, 60, LOW)
collar(WELL_AT, 0, WELL)
collar(WELL_AT, FLAP_AT, WELL + SILL, small=True)
p.ring_of_blocks('Well/Hoops', *WELL_AT, -420, 572, 64, 46, 24)
p.ring_of_blocks('Well/Hoops', *WELL_AT, 330, 572, 64, 46, 24)
MOUTH = 566                                 # the small pipe comes out of its collar up to the flap
flap_at = *d(WELL_AT, FLAP_AT, MOUTH), WELL + SILL
p.add('Well/Flap', 'SM_Drain_Flap_Frame', *flap_at, yaw=FLAP_AT + 180, collide=True)
p.mover('Flap_Drain', 'SM_Drain_Flap', *flap_at, (0, 0, kit.FLAP_UP), 150, FLAP_AT + 180, 'door', acceleration=260.0, start_sound='Structure_Groan_4', sound_radius=3500.0)
water(*d(WELL_AT, 62, 330), WELL + BASE + 1.8, 170, 200, 60)          # what runs out of the mouth
water(*d(WELL_AT, 20, 230), WELL + BASE + 1.3, 110, 300, -20)
p.add('Water/Rings', 'SM_Drain_Rings', *d(WELL_AT, 60, 420), WELL + BASE + 2.8, scale=(0.32, 0.32, 1))
p.add('Water/Drops', 'SM_Drops', *d(WELL_AT, 60, 430), LOW - 40, yaw=60, scale=(0.25, 0.8, 1))
for a in (300, 307):
    p.add('Well/Pipes', 'SM_Pipe', *d(WELL_AT, a, 545), WELL + 560, yaw=a, scale=(0.3, 0.3, 1.1))
    for z in (WELL + 600, WELL + 1100, WELL + 1600):
        p.turned('Well/Pipes', *d(WELL_AT, a, 575), z, 74, 40, 24, a, collide=False)

# --- 6. Behind the flap ---------------------------------------------------------------------------------------------------------------

# The lines from the flap and from the inlet meet in the middle of another silo
(ax, ay), (bx, by) = rp.direction(FLAP_AT), rp.direction(BACK)
gx, gy = INLET[0] - WELL_AT[0], INLET[1] - WELL_AT[1]
t = (gx * by - gy * bx) / (ax * by - ay * bx)
NEST = d(WELL_AT, FLAP_AT, t)
UP = NEST_Z + LADDER
a, b = (*d(WELL_AT, FLAP_AT, MOUTH), WELL + SILL), (*d(WELL_AT, FLAP_AT, MOUTH + 200), WELL + SILL)
duct('Pipe/Back', a, b)
duct('Pipe/Back', b, (*d(NEST, FLAP_AT + 180, END), NEST_Z))
OUT = BACK - 180                            # direction in which one leaves it
a, b = (*d(NEST, OUT, END), UP), (*d(NEST, OUT, END + 200), UP)
duct('Pipe/Back', a, b)
duct('Pipe/Back', b, (*d(INLET, BACK, END), BACK_Z))
p.rows('Nest/Walls', rp.round_room(6, 900, [small_hole(FLAP_AT - 180, NEST_Z, NEST_Z + BASE), small_hole(OUT, UP, NEST_Z + BASE)], *NEST, NEST_Z + BASE, floor=True, roof='dome', seed=9, style='water'))
collar(NEST, FLAP_AT - 180, NEST_Z, small=True)
collar(NEST, OUT, UP, small=True)
RUNG = 90                                   # direction of the ladder in it
gap = [(RUNG - 5, RUNG + 5)]
p.rows('Nest/Ledge', rp.ring_ledge(6, UP - 0.6, 75, 165, gap, *NEST))
p.rows(CLIP, rp.ring_ledge_clip(6, UP - 0.6, 75, 165, gap, *NEST))
for a, q in ((75, 1), (165, -1)):
    p.rail('Nest/Rail', *d(NEST, a + 0.6 * q, 312), *d(NEST, a + 0.6 * q, 574), UP)
p.ladder('Ladder_Drain', *d(NEST, RUNG, 288), NEST_Z + BASE, RUNG + 180, LADDER - BASE)
p.ring_of_blocks('Nest/Hoops', *NEST, NEST_Z + 860, 572, 64, 46, 24)

# Iron steps in the wall of the inlet. Before, one only sees their ends in a rising line below the hole. A button in the small pipe pushes them out, one after another
STEPS, FACE_AT, TURN = 11, 594, 3.1           # each 20 cm high, that is comfortable in the headset
for i in range(STEPS):
    a = BACK - TURN * (STEPS - 1 - i)
    wide = 48 if i < STEPS - 1 else 96
    top_z = BACK_Z / (STEPS + 1) * (i + 1)
    p.mover(f'Drain_Step_{i}', 'SM_Drain_Tread', *d(INLET, a, FACE_AT - 5), top_z, (*(-96 * v for v in rp.direction(a)), 0), 190, a, sounds=None, scale=(1, wide / 48, 1), acceleration=700.0,
            start_sound='Crank_Latch' if i == 0 else 'None', loop_sound='None', stop_sound='Bolt_Stop', sound_radius=3500.0)
    for low, high in ((-14, -8.6), (0.6, 6)):                   # the frame of its slot
        p.turned('Inlet/Slots', *d(INLET, a, FACE_AT + 6), top_z + high, 22, wide + 10, high - low, a, collide=False)
t = 760
low_end = d(NEST, OUT, END + 200)


def slope_up(t):
    """Height of the floor of the small pipe, `t` cm from the middle of the inlet."""
    far_end = math.dist(low_end, INLET)
    return UP + (BACK_Z - UP) * (far_end - t) / (far_end - END)


floor = slope_up(t)
p.turned('Inlet/Plate', *d(d(INLET, BACK, t), BACK - 90, 122), floor + 160, 46, 16, 84, BACK, collide=False)
p.button('Button_Drain_Steps', *d(d(INLET, BACK, t), BACK - 90, 112), floor + 118, BACK + 90, [(L(f'Drain_Step_{i}'), ACT.MOVE_TO_END, 0.3 + 0.2 * i) for i in range(STEPS)])
# Dead until the wind has opened the flap
p.light_row('Row_Drain_Back', [(*d(WELL_AT, 232.5, 575), WELL + 300, 52.5), (*d(WELL_AT, FLAP_AT, 575), WELL + 700, FLAP_AT + 180), (*d(NEST, RUNG, 575), UP + 250, RUNG + 180), (*d(INLET, BACK, 575), BACK_Z + 330, BACK + 180)],
            length=88, high=0.8, interval=1.1, thud=False)

# --- 7. To the hall, across the crack ------------------------------------------------------------------------------------------------------

w = rp.way((WELL_AT[0] + END, WELL_AT[1], WELL), 0, (1160, 30), (2 * (IN_Y - WELL_AT[1]), -30), 500)
w[-1] = (HX0 + 4, IN_Y, WELL)
CRACK = 1700                                # its middle on the second leg
deep = Pipe('Pipe/Deep', w, [(0, 620, 'SM_Drain_Skylight', False), (1, CRACK, None, False)])
for leg, s, long, wide, side in ((0, 250, 200, 80, 0), (1, 600, 420, 92, 12), (1, 2500, 420, 90, -14), (2, 700, 380, 88, 0)):
    deep.puddle(leg, s, long, wide, side)

deep.conduit(1, [(1, CRACK - EDGE / 2 - 30, CRACK + EDGE / 2 + 70)])

FACE = EDGE / 2 + 40                        # from the middle of the crack to its walls. The pipes stick out by 40
UNDER, SLAB_LOW = WELL - 108, -2100         # the bottom of the pipes, and where this layer ends
CRACK_TOP, CRACK_WIDE = -450, 640
yaw = deep.heading[1]
for side in (-1, 1):
    p.add('Collars', 'SM_Drain_Collar', *deep.at(1, CRACK + side * FACE), WELL, yaw=yaw + (180 if side > 0 else 0), collide=True)
    z = UNDER
    while z < CRACK_TOP - 1:                # broken layers, none of them ends in the same plane as the next one
        stop = next(q for q in (WELL + 408, CRACK_TOP) if q > z + 1)
        high = min(r.choice((70, 110, 150, 210)), stop - z)
        high = stop - z if stop - z - high < 40 else high
        t = -CRACK_WIDE
        while t < CRACK_WIDE - 1:
            hole = WELL - 109 < z < WELL + 407
            wide = r.uniform(130, 380)
            end = -250 if hole and t < -251 else CRACK_WIDE
            wide = end - t if end - t - wide < 70 else wide
            back = r.uniform(-16, 9) if hole and abs(t + wide / 2) < 420 else r.uniform(-34, 26)            # how far it stands back
            p.turned('Crack/Layers', *deep.at(1, CRACK + side * (FACE + back + 70), t + wide / 2), z + high, 140, wide - 0.4, high - 0.4, yaw)
            t += wide
            if hole and abs(t + 250) < 1:
                t = 250
        z += high
for side in (-1, 1):
    p.turned('Crack', *deep.at(1, CRACK, side * (CRACK_WIDE + 50)), CRACK_TOP + 60, 700, 100, CRACK_TOP - UNDER + 90, yaw)
p.turned('Crack', *deep.at(1, CRACK), CRACK_TOP + 100, 700, 2 * CRACK_WIDE + 150, 100, yaw)
z = UNDER
while z > SLAB_LOW + 1:                     # Below the pipes it opens almost as fast as one sees past the other edge (45 degrees), so what is down there fills the view
    high = r_own.choice((70, 90, 120, 150))
    high = z - SLAB_LOW if z - high < SLAB_LOW + 60 else high
    out = 0.8 * (UNDER - z)
    long = CRACK_WIDE + out
    for side in (-1, 1):
        t = -long
        while t < long - 1:
            wide = r_own.uniform(150, 420)
            wide = long - t if long - t - wide < 80 else wide
            p.turned('Crack/Layers', *deep.at(1, CRACK + side * (FACE + out + 130 + r_own.uniform(-34, 22)), t + wide / 2), z - 0.2, 260, wide - 0.4, high - 0.4, yaw, collide=False)
            if r_own.random() < 0.3:        # iron that still sticks out
                tilt = r_own.uniform(4, 34)
                p.turned('Crack/Iron', *deep.at(1, CRACK + side * (FACE + out - 40), t + wide / 2), z - high / 2, 190, 4, 4, yaw + r_own.uniform(-14, 14), pitch=side * tilt, collide=False)
            t += wide
        p.turned('Crack/Layers', *deep.at(1, CRACK, side * (long + 130 + r_own.uniform(-34, 22))), z - 1.4, 2 * (FACE + out) + 500, 260, high - 1.6, yaw, collide=False)
    z -= high
for t, z, tilt, long in ((-420, -900, 14, 420), (330, -640, -9, 420), (-560, -1560, 12, 900)):               # iron that still holds both sides
    p.turned('Crack/Iron', *deep.at(1, CRACK, t), z, long, 14, 14, yaw + 0.5 * tilt, pitch=tilt, collide=False)
p.add('Water/Drops', 'SM_Drops', *deep.at(1, CRACK, 300), CRACK_TOP - 5, yaw=yaw, scale=(0.6, 1.2, 1))
p.add('Water/Drops', 'SM_Drops', *deep.at(1, CRACK, -60), CRACK_TOP - 5, yaw=yaw, scale=(0.4, 0.5, 1))

# View V4. Meters from here on. From the edge one sees straight down and 45 degrees to the other side. Nobody can stand down there, whoever falls comes back (Fall_Drain_Crack).
# Nothing may come above -142 beyond x = 230: there is the lake
M = 100.0


def below_crack(s, t, z):
    """`s` meters to the other side of the crack, `t` along it, to the right."""
    return (*(v / M for v in deep.at(1, CRACK + s * M, t * M)), z)


def far(group, name, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1)):
    p.add(f'Far/{group}', f'SM_Fans_Far_{name}', x * M, y * M, z * M, yaw=yaw, pitch=pitch, roll=roll, scale=scale)


def far_line(name, a, b, size):
    """A mesh of 1000 m from one point to another."""
    far('Lines', name, *a, yaw=towards(a, b), pitch=math.degrees(math.asin((b[2] - a[2]) / math.dist(a, b))), scale=(math.dist(a, b) / 1000, size, size))


TOWER, TOWER_SIZE = below_crack(52, 60, -318), 0.1
TRAM = below_crack(-34, 92, -118), below_crack(96, -6, -116)            # the nearest bridge, one still sees single girders of it
far_line('Bridge', *TRAM, 0.10)
far_line('Bridge', below_crack(150, 190, -212), below_crack(-60, -96, -204), 0.26)
far_line('Bridge', below_crack(170, 20, -316), below_crack(-90, 130, -322), 0.30)
far_line('Hoses', below_crack(-40, 20, -250), below_crack(190, 90, -268), 0.3)
far_line('Hoses', below_crack(80, -120, -352), below_crack(20, 200, -340), 0.3)
for s, t, size, top_z in ((52, 60, 0.18, TOWER[2]), (116, 44, 0.13, -286), (34, 138, 0.13, -300), (74, -42, 0.12, -330), (150, 128, 0.17, -350), (-24, 84, 0.12, -372), (14, -76, 0.14, -346), (190, -30, 0.2, -390),
                          (60, 12, 0.045, -96), (27, 78, 0.055, -132), (98, 74, 0.065, -150), (66, -48, 0.05, -112), (-12, 104, 0.06, -124), (136, 6, 0.075, -168), (-54, -24, 0.05, -118), (-36, -88, 0.06, -152)):
    x, y, z = below_crack(s, t, -620)       # Their feet are in the light. The slim ones reach far up, along them one sees how deep it is
    while z < top_z - 1:
        high = min(400 * size * (1.5 if size > 0.1 else 3.2), top_z - z)
        high = top_z - z if top_z - z - high < 20 else high
        far('Towers', f'Trunk_{r_own.choice("ABC")}', x + 6 * size * r_own.uniform(-1, 1), y + 6 * size * r_own.uniform(-1, 1), z, yaw=90 * r_own.randrange(4) + r_own.uniform(-4, 4), scale=(size, size, high / 400))
        z += high
for s, t, z, size in ((12, 22, -330, 0.13), (112, 50, -372, 0.18), (40, 132, -402, 0.2), (78, -48, -420, 0.18), (30, 60, -440, 0.24)):
    far('Towers', f'Mass_{r_own.choice("AB")}', *below_crack(s, t, z), yaw=r_own.uniform(0, 360), scale=(size, size, size))


def far_town():
    """What was there before the pipes: pieces of two layers, and towers with spires all around, so that there is something in every direction one can look down. None comes near the lake"""
    TOWN = place_lib.lib.does_asset_exist(f'{place_lib.KIT}/SM_Fans_Far_Spires_A')           # build_kit_deep.py has to run before
    for i, (s, t, z, size) in enumerate(((172, -84, -372, 0.10), (-84, 60, -404, 0.11), (110, 190, -430, 0.13), (30, -160, -436, 0.12))):              # what is left of two layers
        turn = r_own.uniform(0, 360)
        far('Layer', f'Ground_{"AB"[i % 2]}', *below_crack(s, t, z), yaw=turn, roll=180, scale=(size, size, 0.13))
        if TOWN:
            far('Town', 'Minster', *below_crack(s + (7, -6, 4, -8)[i], t + (-5, 6, 8, -3)[i], z), yaw=turn + 90 * (i % 2), scale=(3.4 * size, 3.4 * size, 3.0 * size))
    # What was there before the pipes: towers with spires all around, some with arches between them, so that there is something in every direction one can look down. None comes near the lake
    town, spots = random.Random('drain town'), []
    while TOWN and len(spots) < 34:
        a, out = town.uniform(0, math.tau), town.uniform(95, 430)
        s, t = 45 + out * math.cos(a), 45 + out * math.sin(a)
        if all(math.dist((s, t), q[:2]) > 48 + 0.12 * out for q in spots):
            spots.append((s, t, town.uniform(-0.50, -0.22) * (out - 95) - town.uniform(215, 275) if out < 250 else town.uniform(-345, -235)))
    for i, (s, t, peak) in enumerate(spots):
        kind, size, turn = ('Keep_A', 'Spires_A', 'Keep_B', 'Spires_B', 'Crown_A', 'Crown_B')[i % 6], town.uniform(0.30, 0.52), town.uniform(0, 360)
        tall = {'K': 190, 'S': 150, 'C': 90}[kind[0]] * size
        x, y, foot = below_crack(s, t, peak - tall)
        far('Town', kind, x, y, foot, yaw=turn, scale=(size, size, size))
        z = foot
        while z > -620:
            high = min(400 * size * 1.1, z + 640)
            z -= high
            far('Town', f'Trunk_{town.choice("ABC")}', x, y, z, yaw=90 * town.randrange(4) + town.uniform(-5, 5), scale=(0.34 * size + 0.02, 0.34 * size + 0.02, high / 400))
    near = [q for q in spots if math.dist(q[:2], (45, 45)) < 330]
    for q in near[::3]:                         # a viaduct to the closest one behind it
        others = [o for o in spots if 90 < math.dist(o[:2], q[:2]) < 210]
        if others:
            o = min(others, key=lambda v: math.dist(v[:2], q[:2]))
            level = min(q[2], o[2]) - 74
            far_line('Viaduct', below_crack(*q[:2], level), below_crack(*o[:2], level - town.uniform(0, 12)), 0.20)


far_town()
order, u = [], r_own.uniform


def grown(x, y, z, sx, sy, sz):
    k = TOWER_SIZE
    return unreal.Transform(location=[x * k, y * k, z * k], rotation=unreal.Rotator(), scale=[sx * k / 8000, sy * k / 8000, sz * k / 5000])


for i in range(12):                         # as the far tower of `builders`: posts, a core and a layer, twelve times
    up, wide, deep_ = i * 10000, u(7000, 12500), u(7000, 11500)
    order += [grown(*at, up, u(2200, 4200), 2600, 10050) for at in ((-wide, -deep_), (wide, -deep_), (wide, deep_), (-wide, deep_), (u(-3000, 3000), u(-3000, 3000)))]
    order += [grown(u(-6000, 6000), u(-6000, 6000), up + 50, *r_own.choice(((9500, 7000, 7600), (15000, 2000, 9000), (2200, 13500, 9300))))]
    order += [grown(u(-6500, 6500), u(-5000, 5000), up + 10000, u(16000, 33000), u(16000, 28000), u(1500, 3400))]
posts = [(29000 * TOWER_SIZE * math.cos(math.radians(t)), 29000 * TOWER_SIZE * math.sin(math.radians(t))) for t in (38, 130, 222, 310)]
b = p.spawn(unreal.StratumBuilder, 'Drain_Far_Tower', f'{p.tag}/Far', *(v * M for v in TOWER))
p.put(b, block_mesh=p.mesh('SM_Fans_Far_Brick'), climber_mesh=p.mesh('SM_Fans_Far_Climber'), arm_mesh=p.mesh('SM_Fans_Far_Arm'), lamp_mesh=p.mesh('SM_LightStrip'),
      lamp=unreal.Transform(location=[-6700 * 1.2, 300, 12700 * 1.2], rotation=unreal.Rotator(), scale=[40, 5, 40]), blocks=order, posts=[unreal.Vector(*q, -30000 * TOWER_SIZE) for q in posts],
      cycle=44.0, placed_at_start=33, clearance=9000 * TOWER_SIZE, rest_reach=23000 * TOWER_SIZE, machine_scale=1.2 * TOWER_SIZE)
for x, y in posts:
    far('Posts', 'Block', TOWER[0] + x / M, TOWER[1] + y / M, -400, scale=(1.4, 1.4, 390))
for s, t, z, long in ((14, 52, -112, 1.0), (62, 18, -111, 1.0), (30, 32, -199, 1.6), (100, 122, -206, 1.8), (13, 30, -256, 2.2), (17, 21, -292, 2.2), (113, 40, -300, 2.2), (120, 50, -340, 2.6), (72, -38, -338, 2.4),
                      (36, 131, -312, 2.4), (28, 141, -352, 2.6), (150, 120, -362, 3.0)):          # small lamps show how large it is
    x, y, z = below_crack(s, t, z)
    p.add('Far/Lights', 'SM_LightStrip', x * M, y * M, z * M, yaw=u(0, 180), pitch=90, scale=(5, long, 5))
# Two lamps are on their way: a warm one on the nearest bridge, a cold one down to where the light is and up again
x, y, z = TRAM[0]
p.drifter('Drain_Far_Tram', 'SM_LightStrip_Warm', x * M, y * M, (z + 6.5) * M, towards(*TRAM) - 90, travel=(0, math.dist(*TRAM) * M, 0), speed=900.0, phase=0.35, scale=(12, 1.6, 7))
x, y, z = below_crack(33, 44, -150)
p.drifter('Drain_Far_Lift', 'SM_LightStrip', x * M, y * M, z * M, yaw + 40, travel=(0, 0, -250 * M), speed=1500.0, phase=0.1, scale=(14, 1.3, 14))
p.haze('Drain_Far_Mist', *(v * M for v in below_crack(50, 50, -478)), 380 * M, 360 * M, 80 * M, (0.052, 0.160, 0.119), noise=0.4, size=3.0)
p.haze('Drain_Far_Light', *(v * M for v in below_crack(64, 78, -540)), 150 * M, 150 * M, 110 * M, (0.090, 0.250, 0.190), noise=0.2, size=3.0)
p.haze('Drain_Far_Veil', *(v * M for v in below_crack(40, 40, -290)), 210 * M, 210 * M, 60 * M, (0.010, 0.032, 0.024), noise=0.3, size=3.0)

# --- 8. The hall with the black water ---------------------------------------------------------------------------------------------------------

MID = (BASIN + ROOF) / 2
NY, NX = 4, 4
STEP_Y, STEP_X = (HY1 - HY0) / NY, (HX1 - HX0) / NX
TORN = 0, 1, 2                              # these fields of the wall at HY1 are gone, only the pillars are left. Behind them is the next hall, and all the light of this one comes from there


def holed(x0, x1, y0, y1, z0, z1, y, floor):
    """A plain field of wall with a hole for a big pipe."""
    a, b, low, high = y - 205, y + 205, floor - 56, floor + 356
    for box in ((y0, a, z0, z1), (b, y1, z0, z1), (a, b, z0, low), (a, b, high, z1)):
        p.block('Hall/Plain', x0, x1, *box)


for row, (z0, z1) in enumerate(((BASIN, MID), (MID, ROOF))):
    for i in range(NY):
        y0, y1 = HY0 + STEP_Y * i, HY0 + STEP_Y * (i + 1)
        for x, out, holes in ((HX0, 1, {(0, 0): (IN_Y, WELL), (1, 3): (SILO[1], 0)}), (HX1, -1, {(0, 1): (OUT_Y, WELL)})):
            if (row, i) in holes:
                holed(*sorted((x, x - 100 * out)), y0, y1, z0, z1, *holes[row, i])
            else:
                r.choice('ABC')                     # so that everything after it stays as it was
                p.add('Hall/Walls', rp.wall_name('water', i + (1 if out > 0 else 5), row), x, (y0 + y1) / 2, z0, yaw=0 if out > 0 else 180, scale=(1, STEP_Y / 1000, (z1 - z0) / 1000), collide=True)
    for i in range(NX):
        for y, turn in ((HY0, 90), (HY1, -90)):
            r.choice('ABC')
            mesh = rp.wall_name('water', i + (2 if y == HY0 else 7), row)
            if y == HY1 and i in TORN:
                continue
            p.add('Hall/Walls', mesh, HX0 + STEP_X * (i + 0.5), y, z0, yaw=turn, scale=(1, STEP_X / 1000, (z1 - z0) / 1000), collide=True)
p.block('Hall/Shell', HX0 - 100, HX1 + 100, HY0 - 100, HY1 + 100, BASIN - 100, BASIN)
p.block('Hall/Shell', HX0 - 100, HX1 + 100, HY0 - 100, HY1 + 100, ROOF, ROOF + 100)
for x in (HX0, HX1):                        # the corners, and pillars where the beams end
    for y in (HY0, HY1):
        p.block('Hall/Pillars', x - 105, x + 105, y - 105, y + 105, BASIN, ROOF - 1, False)
    for y in COLUMNS_Y:
        if abs(y - OUT_Y) > 400 or x == HX0:
            p.block('Hall/Pillars', x - 70, x + 70, y - 62, y + 62, BASIN, ROOF - 1)
for x in COLUMNS_X:
    for y in (HY0, HY1):
        p.block('Hall/Pillars', x - 62, x + 62, y - 70, y + 70, BASIN, ROOF - 1)
for y in COLUMNS_Y:
    p.block('Hall/Beams', HX0 - 10, HX1 + 10, y - 58, y + 58, ROOF - 84, ROOF + 10, False)
for x in COLUMNS_X:
    p.block('Hall/Beams', x - 54, x + 54, HY0 - 10, HY1 + 10, ROOF - 76, ROOF + 10, False)
SHAFT = (ROOF - 260 - BASIN) / 2000
for x in COLUMNS_X:
    for y in COLUMNS_Y:
        turn = r.choice((0, 90, 180, 270))
        for i in range(2):
            p.add('Hall/Columns', 'SM_Drain_Column', x, y, BASIN + 1000 * SHAFT * i, yaw=turn + 90 * i, scale=(1, 1, SHAFT), collide=True)
        p.add('Hall/Columns', 'SM_Drain_Capital', x, y, ROOF - 260, yaw=turn, collide=True)
water(14100, 2800, WATER, 6200, 5200, puddle=False)       # one for this hall and the next: it takes the picture it mirrors from around its middle, and two of them had a hard edge between them
def foot(x, y):
    """Where a column goes into the water: a broken collar of lime, paler than the rest, with some stones on it. Without it the columns seem to hang above the dark water"""
    p.ring_of_blocks('Hall/Lime', x, y, WATER + 7, COLUMN_R + 17, 40, 26, 16, skip=lambda a: r_foot.random() < 0.12, first=r_foot.uniform(0, 20))
    p.ring_of_blocks('Hall/Lime', x, y, WATER + 24, COLUMN_R + 5, 16, 30, 12, skip=lambda a: r_foot.random() < 0.3, first=r_foot.uniform(0, 20))
    for i in range(5):
        a, size = r_foot.uniform(0, 360), r_foot.uniform(14, 46)
        p.turned('Hall/Lime', *d((x, y), a, COLUMN_R + r_foot.uniform(30, 75)), WATER + r_foot.uniform(4, 15), size, size * r_foot.uniform(0.5, 0.9), 40, r_foot.uniform(0, 180), pitch=r_foot.uniform(-20, 20), collide=False)


r_foot = random.Random('foot of the columns')
for x in COLUMNS_X:
    for y in COLUMNS_Y:
        foot(x, y)
for x, y in DROPS:
    p.add('Water/Rings', 'SM_Drain_Rings', x, y, WATER + 1.2)
    p.add('Water/Drops', 'SM_Drops', x, y, ROOF - 90, scale=(0.35, 0.35, 1))

# The torn wall. Its iron still sticks out, what fell down lies below it in the water. At the end of the ledge it is still as high as a railing
T0, T1 = HX0 + STEP_X * TORN[0] + 62, HX0 + STEP_X * (TORN[-1] + 1) - 62
for x, out in ((T0, 1), (T1, -1)):
    z = BASIN
    while z < ROOF - 1:
        high = min(r_own.uniform(90, 260), ROOF - z)
        high = ROOF - z if ROOF - z - high < 60 else high
        high = WELL + 112 - z if out > 0 and z < WELL + 112 < z + high + 40 else high
        reach = r_own.uniform(20, 150) + 190 * max(0.0, (z - 0) / ROOF) ** 2 + (120 if z < WATER else 0) + (300 if out > 0 and z < WELL + 100 else 0)
        p.block('Hall/Torn', *sorted((x - out * 40, x + out * reach)), HY1 + r_own.uniform(-7, 9), HY1 + 104, z, z + high - 0.4)
        if r_own.random() < 0.6:
            p.turned('Hall/Torn', x + out * (reach + 45), HY1 + r_own.uniform(20, 80), z + high / 2, 110, 3, 3, 0, pitch=out * r_own.uniform(-35, 10), collide=False)
        z += high
x = T0
while x < T1 - 1:
    wide = min(r_own.uniform(90, 240), T1 - x)
    wide = T1 - x if T1 - x - wide < 60 else wide
    p.block('Hall/Torn', x, x + wide - 0.4, HY1 + r_own.uniform(-5, 9), HY1 + 103, ROOF - r_own.uniform(110, 330), ROOF, False)
    x += wide
for i in range(36):
    size = r_own.uniform(60, 260)
    p.turned('Hall/Rubble', r_own.uniform(HX0 + 540, T1 - 60), r_own.uniform(HY1 - 420, HY1 + 700), WATER + r_own.uniform(-105, 48), size, size * r_own.uniform(0.4, 0.9), r_own.uniform(90, 240), r_own.uniform(0, 180),
             pitch=r_own.uniform(-34, 34), collide=False)
p.block(CLIP, T0 - 60, T1 + 60, HY1, HY1 + 100, BASIN, ROOF)

BX0, BX1, BY1 = 11300, 16900, 7850          # the next hall. Nobody gets there, and one does not see where it ends either
for i in range(4):
    for z0 in (BASIN, MID):
        r_own.choice('ABC')
        p.add('Hall/Behind', rp.wall_name('water', i, int(z0 == MID)), BX0 + (BX1 - BX0) * (i + 0.5) / 4, BY1, z0, yaw=-90, scale=(1, (BX1 - BX0) / 4000, (MID - BASIN) / 1000))
for x, out in ((BX0, 0), (BX1, 180)):
    for i in range(2):
        for z0 in (BASIN, MID):
            r_own.choice('ABC')
            p.add('Hall/Behind', rp.wall_name('water', i + (1 if out else 3), int(z0 == MID)), x, HY1 + 100 + (BY1 - HY1 - 100) * (i + 0.5) / 2, z0, yaw=out, scale=(1, (BY1 - HY1 - 100) / 2000, (MID - BASIN) / 1000))
for x in (12050, 13250, 14450, 15650):
    for y in (5650, 6800):
        if (x, y) == (15650, 5650):         # one of its columns has gone, its head still hangs there
            p.add('Hall/Behind', 'SM_Drain_Column', x, y, BASIN, scale=(1, 1, 0.33))
            p.add('Hall/Behind', 'SM_Drain_Column', x + 330, y - 420, WATER - 60, yaw=128, pitch=84, scale=(1, 1, 0.75))
        else:
            for i in range(2):
                p.add('Hall/Behind', 'SM_Drain_Column', x, y, BASIN + 1000 * SHAFT * i, yaw=90 * i, scale=(1, 1, SHAFT))
        p.add('Hall/Behind', 'SM_Drain_Capital', x, y, ROOF - 260)
        foot(x, y)
for x0, x1 in ((BX0 - 100, HX0 - 99), (HX1 + 99, BX1 + 100)):         # it is wider than this one
    p.block('Hall/Behind', x0, x1, HY1 + 2, HY1 + 103, BASIN, ROOF, False)
for y in (5650, 6800):
    p.block('Hall/Behind', BX0 - 10, BX1 + 10, y - 58, y + 58, ROOF - 84, ROOF + 10, False)
for x in (12050, 13250, 14450, 15650):
    p.block('Hall/Behind', x - 54, x + 54, HY1 + 90, BY1 + 10, ROOF - 76, ROOF + 10, False)
for x0, x1, y0, y1 in ((BX0, 14450, HY1 + 100, 6800), (14450, BX1, HY1 + 100, 5650), (BX0, 13250, 6800, BY1), (15650, BX1, 5650, BY1)):         # where its roof is still there
    p.block('Hall/Behind', x0, x1, y0, y1, ROOF + r_own.uniform(2, 12), ROOF + 100, False)
for x, y, size in ((14900, 6350, 0.30), (14100, 7350, 0.26)):
    p.add('Hall/Behind', 'SM_Hanging_C', x, y, ROOF + 720, yaw=r_own.uniform(0, 360), scale=(size, size, 0.24))
p.add('Hall/Behind', 'SM_LightStrip', 13250 + 96, 6800, WELL + 420, scale=(1, 0.2, 0.9))
p.add('Hall/Behind', 'SM_LightStrip', 14450 + 60, 6800 - 85, WELL + 300, yaw=-55, scale=(1, 0.2, 0.9))
for x, y, z, size in ((12650, 7480, 250, 0.10), (15050, 7560, 330, 0.12), (13850, 7700, 215, 0.07), (11900, 7300, 380, 0.09), (16250, 7420, 160, 0.09)):      # smaller and smaller, so that it looks larger than it is
    p.add('Hall/Behind', 'SM_LightStrip', x, y, WELL + z, yaw=-90, scale=(1, size, 0.55))
for x in (11450, 12650, 13850, 15050, 16250):                              # between the others, thinner
    p.add('Hall/Behind', 'SM_Drain_Column', x, 7560, BASIN, scale=(0.8, 0.8, 2 * SHAFT))

# Newer walls over the old ones
for mesh, x, y, z, out, size in (('B', HX0, 1950, WELL + 640, 0, 0.17), ('D', HX1, 3700, WELL + 250, 180, 0.19), ('A', 12600, HY0, WELL + 300, 90, 0.18), ('C', 15500, HY0, WELL - 200, 90, 0.17), ('B', 15720, HY1, WELL + 120, -90, 0.16)):
    p.add('Hall/Layers', f'SM_Layer_{mesh}', x, y, z, yaw=out, scale=(size * 0.8, size, size))
for x, y, size, long in ((12420, 2000, 0.13, 0.10), (14570, 950, 0.15, 0.12), (13430, 4100, 0.12, 0.10)):
    p.add('Hall/Masses', 'SM_Hanging_C', x, y, ROOF + 4, yaw=r_own.uniform(0, 360), scale=(size, size, long))
for x, y, turn in ((13425, 2050, 20), (14600, 3020, 100)):
    p.add('Hall/Cables', 'SM_Drape_B', x, y, ROOF + 6, yaw=turn, scale=(0.34, 0.34, 0.13))

Z = WELL - 0.6
p.ledge('Hall/Ledge_West', '+x', HX0, 480, HY1 - 60, Z, wide=360, rails=((1120, 2640),))
p.ledge('Hall/Ledge_East', '-x', HX1, 1010, 2380, Z, wide=360, rails=((1010, 1300), (1930, 2380)))

# The part of the pipe that fell down. It lies on what is left of its piers, one walks through it
FALLEN, LONG, YAW, DIP = (HX0 + 368, SILO[1] - 30, WELL + 5), 2050, 2.0, -0.8


def in_pipe(s):
    c, q = rp.direction(YAW)
    e, f = rp.direction(DIP)
    return FALLEN[0] + s * e * c, FALLEN[1] + s * e * q, FALLEN[2] + s * f


p.add('Hall/Fallen', 'SM_BigPipe_End', *in_pipe(150), yaw=YAW + 180, pitch=-DIP, collide=True)
SEAM = 110                                  # it broke open in the middle. The large light falls in there and draws a line across the inside, plates lie over the gap
for i in range(2):
    p.add('Hall/Fallen', 'SM_BigPipe_Straight', *in_pipe(150 + (875 + SEAM / 2) * i), yaw=YAW, pitch=DIP, scale=((875 - SEAM / 2) / 1000, 1, 1), collide=True)
for side, turn in ((-52, 3), (50, -2)):
    x, y, z = in_pipe(LONG / 2)
    c, s = rp.direction(YAW + 90)
    p.turned('Hall/Fallen', x + side * c, y + side * s, z - 0.6 - 0.5 * (side > 0), SEAM + 64, 116, 5, YAW + turn, pitch=DIP)
p.add('Hall/Fallen', 'SM_BigPipe_End', *in_pipe(LONG - 150), yaw=YAW, pitch=DIP, collide=True)
for s in (420, 1500):
    x, y, z = in_pipe(s)
    p.turned('Hall/Fallen', x, y, z - 58, 120, 330, z - 58 - BASIN, YAW + r.uniform(-9, 9), collide=False)


# From the broken end above, water still runs over torn plates and drops into the part that fell down
for side, long, dip in ((-62, 210, 19), (-14, 372, 14), (37, 330, 17), (84, 160, 24)):
    e, f = rp.direction(-dip)
    p.turned('Hall/Tongue', BREAK - 40 + long / 2 * e, SILO[1] + side, -7 + long / 2 * f, long, 44, 3, 0, pitch=-dip)         # solid: whoever dares may stand on them, see 'Fall_Drain_Break'
TIP = BREAK - 40 + 372 * math.cos(math.radians(14)), SILO[1] - 14, -10 - 372 * math.sin(math.radians(14))
p.add('Water/Drops', 'SM_Drops', *TIP, scale=(0.12, 0.12, 1))
p.add('Water/Drops', 'SM_Drops', TIP[0] - 55, TIP[1] + 48, TIP[2] - 10, yaw=70, scale=(0.10, 0.10, 1))
x, y, z = in_pipe(330)
water(x, y, z + 6, 86, 250, YAW)


def slab(x0, x1, y0, y1, broken, thick=44):
    """What is left of a floor above the water. `broken`: '+y', '-y', '-x' for the end where it is torn off, or ''. Two or three strips, each of them ends somewhere else."""
    along = broken[1:] or 'x'
    lo, hi = (y0, y1) if along == 'x' else (x0, x1)
    n = max(2, round((hi - lo) / 100))
    for i in range(n):
        a, b = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
        cut, e = r.uniform(0, 12), 0.7 * (i % 2)
        for k, (more, t0, t1) in enumerate(((0, 0, thick / 2), (r.uniform(8, 30), thick / 2, thick))):
            u = [x0, x1] if along == 'x' else [y0, y1]
            if broken:
                j = 0 if broken[0] == '-' else 1
                u[j] += (cut + more) * (1 if j == 0 else -1)
            box = (*u, a, b) if along == 'x' else (a, b, *u)
            p.block('Hall/Causeway', *box, Z - t1 + e, Z - t0 - e, k == 0)


CX = COLUMNS_X[-1]
END_X, END_Y = in_pipe(LONG)[:2]
S0, SY = END_X + EDGE, END_Y
slab(S0, CX + 90, SY - 170, SY + 170, '-x')
slab(CX - 90, CX + 90, COLUMNS_Y[2] + HALF - 1, SY - 169, '')
for x in (S0 + 160, CX - 60):
    p.block('Hall/Causeway', x - 45, x + 45, SY - 120, SY + 120, BASIN, Z - 40)
for y in COLUMNS_Y:                         # blocks around the columns
    p.block('Hall/Blocks', CX - HALF, CX + HALF, y - HALF, y + HALF, BASIN, Z)
    p.block('Hall/Blocks', CX - HALF - 14, CX + HALF + 14, y - HALF - 14, y + HALF + 14, BASIN, Z - 26, False)
STUB = (COLUMNS_Y[1] - COLUMNS_Y[0] - 2 * HALF - EDGE) / 2
for y in COLUMNS_Y[1:]:
    slab(CX - 92, CX + 92, y - HALF - STUB, y - HALF + 1, '-y')
    slab(CX - 92, CX + 92, y - 2 * HALF - EDGE - 2 * STUB + HALF - 1, y - HALF - EDGE - STUB, '+y')
slab(CX + HALF - 1, HX1 - 359, COLUMNS_Y[0] - 85, COLUMNS_Y[0] + 85, '')
p.block('Hall/Causeway', CX + 470, CX + 540, COLUMNS_Y[0] - 60, COLUMNS_Y[0] + 60, BASIN, Z - 40)

# --- 9. The last bends, the room with the pool, the exit ----------------------------------------------------------------------------------------

rest = 2 * (LAST_AT[1] - OUT_Y - 1000 * math.sin(math.radians(30)) - 1700 * math.sin(math.radians(60)))
w = rp.way((HX1 - 4, OUT_Y, WELL), 0, (900, 30), (1000, 30), (1700, -30), (rest, -30), 500)
w[-1] = (LAST_AT[0] - END, LAST_AT[1], WELL)
last = Pipe('Pipe/Last', w, [(2, 850, 'SM_Drain_Skylight', False), (4, 1050, 'SM_Drain_Skylight', False)])
for leg, s, long, wide, side in ((0, 450, 300, 90, 0), (1, 500, 260, 84, 10), (2, 350, 200, 80, -20), (3, 330, 200, 90, 0), (4, 500, 300, 94, 0), (4, 1560, 180, 96, 0)):
    last.puddle(leg, s, long, wide, side)

last.conduit(-1)

p.rows('Last/Walls', rp.round_room(6, 800, [big_hole(180, WELL, WELL + BASE), (-15, 15, 0, 300)], *LAST_AT, WELL + BASE, floor=True, roof='dome', seed=12, style='water'))
collar(LAST_AT, 180, WELL)
portal(LAST_AT, 0, WELL + BASE)
p.ring_of_blocks('Last/Hoops', *LAST_AT, WELL + 560, 572, 64, 46, 24)
p.ring_of_blocks('Last/Pool', *LAST_AT, WELL + 32, 222, 38, 52, 18, collide=True)      # drops from the dome made it
p.ring_of_blocks('Last/Pool', *LAST_AT, WELL + 7, 254, 32, 26, 18, collide=True)
water(*LAST_AT, WELL + 19, 206, puddle=False)
p.add('Water/Rings', 'SM_Drain_Rings', *LAST_AT, WELL + 20.2, scale=(0.57, 0.57, 1))
p.add('Water/Drops', 'SM_Drops', *LAST_AT, WELL + 960, scale=(0.35, 0.35, 1))

XE, YE = 23000, LAST_AT[1]
p.block('Exit', 22400, XE, YE - 230, YE + 230, WELL - 60, WELL - 0.6)
p.block('Exit', 22402, XE - 75, YE - 230, YE + 230, WELL + 291, WELL + 390)
for s in (-1, 1):
    p.block('Exit', 22401, XE, *sorted((YE + s * 140, YE + s * 230)), WELL - 0.6, WELL + 560)
for x0, x1 in ((XE - 75, XE - 55), (XE - 13, XE)):      # the leaf slides up between these two
    for s in (-1, 1):
        p.block('Exit/Slot', x0, x1, *sorted((YE + s * 120, YE + s * 142)), WELL, WELL + 262)
    p.block('Exit/Slot', x0, x1, YE - 142, YE + 142, WELL + 260, WELL + 560)
p.block('Exit/Slot', XE - 75, XE, YE - 230, YE + 230, WELL + 558, WELL + 600)
for x in (22560, 22760):
    for s in (-1, 1):
        p.block('Exit/Ribs', x - 14, x + 14, *sorted((YE + s * 115, YE + s * 141)), WELL - 0.6, WELL + 268, False)
    p.block('Exit/Ribs', x - 14.5, x + 14.5, YE - 141, YE + 141, WELL + 262, WELL + 292, False)
p.door('Drain_Door', XE - 34, YE, WELL, 0, areas=['drain', 'cistern'], stays=True)

# --- Light ------------------------------------------------------------------------------------------------------------------------------------------

p.wall_lamp('Inlet', *d(INLET, 217.5, 575), 300, 37.5, 18, 1500, 88, glow=130, trail=True, reach=1100)            # on the side of the hole and the steps
p.wall_lamp('Inlet_2', *d(INLET, 142.5, 575), 300, -37.5, light=False, length=88, trail=True, reach=1000)
top.skylight('Top_0', 0, 760)
top.lamp('Side', 1, SIDE - 620, 1, intensity=9, radius=1100, trail=True, reach=800)             # only some of the lamps in the pipes really give light, there is a limit for a place
top.lamp('', 1, 480, -1, up=196, light=False, dead=True)
p.wall_lamp('Grate', *in_side(300, 0), 165, SIDE_YAW + 90, 6, 750, 80, trail=True, reach=600)
top.lamp('Middle', 2, 1050, -1, intensity=9, radius=1300, trail=True, reach=800)
top.skylight('Top_1', 3, 950)
p.wall_lamp('Silo', *d(SILO, 247.5, 575), 300, 67.5, 7.2, 1400, 88, glow=130, color=COLD)              # behind the chain, so that it hangs black in front of the light
p.wall_lamp('', *d(SILO, 112.5, 575), 300, 292.5, light=False, dead=True, length=88)
p.wall_lamp('Silo_2', *d(SILO, 67.5, 575), 300, 247.5, light=False, length=88, trail=True, reach=1000)
p.wall_lamp('Break', 11250, SILO[1], 205, -90, 15, 1500, 110, color=COLD)                 # from the hall one sees by it where the pipe was torn off
p.light_row('Row_Drain_Stairs', [(*d(SILO, a, 575), z, a + 180) for a, z in ((67.5, LOW + 760), (337.5, LOW + 560), (292.5, LOW + 330), (202.5, LOW + 270), (112.5, LOW + 330))], length=88, high=0.8, interval=0.7,
            thud=False, max_lights=2, light_intensity=20, light_radius=1500.0)
below.skylight('Below', 0, LIGHT_AT)
p.wall_lamp('Well', *d(WELL_AT, 322.5, 575), WELL + 300, 142.5, 15, 1500, 88, glow=130, trail=True, reach=1000)
p.wall_lamp('', *d(WELL_AT, FLAP_AT, MOUTH + 130), WELL + SILL + 165, FLAP_AT + 90, light=False, length=80, color=COLD)       # one sees it through the eye of the flap. Cold: not a way yet
p.wall_lamp('Nest', *d(NEST, 37.5, 575), NEST_Z + 300, 217.5, 13, 1300, 88, glow=130, trail=True, reach=900)
p.wall_lamp('', *d(INLET, BACK, 850), slope_up(850) + 122, BACK + 90, light=False, length=80, color=COLD)     # beside the button. It makes the open end in the wall of the inlet visible
deep.skylight('Deep', 0, 620)
x, y = deep.at(1, CRACK, 420)
p.lamp(p.name_of('Light_Crack_Top'), x, y, CRACK_TOP - 70, 10, 1400, False, yaw, GREEN, strip=0)
# What comes up from below: the broken layers get light from there, and a bright line runs across the roof of the crack
p.spot(p.name_of('Light_Crack'), *deep.at(1, CRACK), -5200, (*deep.at(1, CRACK), WELL), 3000, 5200, 17, 9, True, PALE)
p.add('Light/Skylights', 'SM_LightStrip', x, y, CRACK_TOP - 6, yaw=yaw, scale=(2.5, 0.45, 0.6))
deep.lamp('Deep', 1, 2700, -1, intensity=9, radius=1200, trail=True, reach=1300)
p.wall_lamp('Hall_In', HX0, 1450 + 260, WELL + 290, 0, 8, 1300, 110, trail=True)
p.wall_lamp('Hall_Pipe', HX0, 3240, WELL + 290, 0, 16, 1700, 110, glow=130, trail=True, reach=1000)
p.wall_lamp('Hall_Way', CX, COLUMNS_Y[2] + 90, WELL + 300, 90, 14, 1500, 60, trail=True, reach=1100)
p.wall_lamp('Hall_Out', HX1, 2160, WELL + 290, 180, 11.7, 1900, 160, glow=210, color=COLD)              # where the way goes on. One sees it from the entrance, on the other side of the water
p.spot('Drain_Light_Drops', DROPS[0][0] - 300, DROPS[0][1] + 200, ROOF - 100, (*DROPS[0], WATER), 500, 2600, 24, 6, False, GREEN)
# The one large light, and the only one here with shadows. It stands low in the next hall and shines through the torn wall: every column gets an edge, the walls behind them are lit
p.spot('Drain_Light_Torn', 12650, 7300, -150, (14100, 2300, -560), 5500, 10000, 42, 14, True, PALE)
for x, y, out in ((CX - 90, COLUMNS_Y[1], 180), (COLUMNS_X[0] + 90, COLUMNS_Y[0], 0), (COLUMNS_X[1] - 90, COLUMNS_Y[1], 180), (COLUMNS_X[1], COLUMNS_Y[0] + 90, 90), (COLUMNS_X[0], COLUMNS_Y[2] - 90, -90)):
    p.wall_lamp('', x, y, WELL + 480, out, light=False, length=60, color=COLD, high=0.8)              # only their images in the water matter
last.lamp('Last', 1, 500, 1, light=False, trail=True, reach=800)
last.skylight('Last_1', 2, 850)
last.skylight('Last_2', 4, 1050, 110)
p.spot('Drain_Light_Pool', *LAST_AT, WELL + 930, (*LAST_AT, WELL), 170, 1500, 34, 5, False, GREEN)
p.add('Light/Skylights', 'SM_LightStrip', *LAST_AT, WELL + 1010, scale=(5, 0.25, 0.6))
p.wall_lamp('Last_2', *d(LAST_AT, 322.5, 575), WELL + 300, 142.5, light=False, length=88, trail=True, reach=1000)
p.ceiling_lamp('Exit', 22660, YE, WELL + 200, 0, 7, 900, 120, trail=True, reach=800)
# A grate high in the well and what falls through it, beside the way. So one sees from above how deep it is
x, y = d(WELL_AT, 292, 350)
GRATE_Z = WELL + 1290
for side in (-1, 1):                        # it hangs on two beams from the wall
    p.turned('Well/Grate', *d(d(WELL_AT, 292, 440), 22, 84 * side), GRATE_Z + 52, 330, 16, 26, 292, collide=False)
    p.turned('Well/Grate', *d((x, y), 292, 92 * side), GRATE_Z + 40, 8, 168, 58, 292, collide=False)
    p.turned('Well/Grate', *d((x, y), 22, 80 * side), GRATE_Z + 40, 184, 8, 58, 292, collide=False)
p.turned('Well/Grate', x, y, GRATE_Z + 48, 192, 172, 8, 292, collide=False)
p.add('Light/Skylights', 'SM_LightStrip', x, y, GRATE_Z + 26, yaw=292, scale=(13, 0.38, 0.5))
for i in range(8):
    p.turned('Well/Grate', *d((x, y), 292, 22 * i - 77), GRATE_Z, 4, 164, 9, 292, collide=False)
p.haze('Drain_Well_Air', x, y, WELL + 520, 150, 150, 830, (0.013, 0.040, 0.029), top=0.45, noise=-0.7)
p.haze('Drain_Hall_Far', 14700, 900, WELL + 420, 1500, 420, 440, (0.005, 0.018, 0.013), noise=0.3)                      # all of these end above the water, or it cuts them off
p.haze('Drain_Hall_West', HX0 + 150, 3000, -330, 300, 1300, 740, (0.008, 0.026, 0.019), noise=0.3)
p.haze('Drain_Hall_East', HX1 - 180, 2900, -560, 300, 1500, 560, (0.010, 0.031, 0.023), noise=0.3)
p.haze('Drain_Hall_Behind', 14100, 7000, -230, 3500, 760, 1010, (0.025, 0.080, 0.060), top=0.3, noise=0.45, size=3.0)
p.haze('Drain_Hall_Low', 14100, 7000, -800, 3400, 700, 440, (0.026, 0.084, 0.062), noise=0.3)
p.haze('Drain_Hall_Above', 14700, 7000, ROOF + 700, 1500, 800, 420, (0.050, 0.155, 0.116), noise=0.3)
p.haze('Drain_Hall_Middle', 13500, 1600, -640, 1150, 950, 500, (0.007, 0.023, 0.017), noise=0.35)          # between the columns, where nobody can walk

# --- Sound ------------------------------------------------------------------------------------------------------------------------------------------------

# Quiet on purpose: the first guest found all of this far too loud in the headset
p.sound('Drain_Hall', 'Cistern_Loop', 14000, 2600, WELL + 200, 0.25, 5200, 0.85)
p.sound('Drain_Well', 'Water_Rain_Loop', *d(WELL_AT, 60, 380), WELL + 60, 0.4, 1900, 0.9)
p.link(p.sound('Drain_Flap', 'Wind_Loop', *d(WELL_AT, FLAP_AT, 680), WELL + 130, 0.9, 2300, 1.15, closed_volume=0.42), door=L('Flap_Drain'))
p.sound('Drain_Crack', 'Cavern_Loop', *deep.at(1, CRACK), -1700, 0.55, 2400, 0.75)
p.sound('Drain_Drips', 'Drips_Loop', *deep.at(1, CRACK, 300), -1700, 0.25, 2600)
p.link(p.sound('Drain_Lake', 'Cistern_Loop', XE + 500, YE, WELL + 200, 0.28, 4200, 0.65, closed_volume=0.12), door=L('Drain_Door'))        # the first echo of the lake

# --- Zones ------------------------------------------------------------------------------------------------------------------------------------------------------

p.here(-30, HX0 - 40, -2700, 4760, -130, 1400, 'drain pipe')
p.here(-30, HX0 - 40, -2700, 4760, -2850, -131, 'drain below')
p.here(HX0 - 60, HX1 + 60, HY0 - 110, HY1 + 110, BASIN - 110, ROOF + 110, 'drain hall')
p.here(HX1 + 40, 23400, 1400, 4760, WELL - 200, WELL + 1250, 'drain end')
p.mood('Pipe', -20, 23000, -2700, 4760, -2850, 1400, exposure=2.5)          # little light in here, also since the whole game is darker
p.mood('Dark', JOIN[0] + 60, DARK[0] + 1400, DARK[1] - 1000, DARK[1] + 1050, LOW - 60, LOW + 640, priority=1, blend=2.0, ambient_intensity=0.006, fog_density=0.0)
p.mood('Hall', HX0 - 60, HX1, HY0, HY1, BASIN, ROOF, priority=1, blend=2.5, fog_density=0.0075, fog_z=WATER)
p.fall_zone('Fall_Drain_Break', HX0 - 20, HX0 + 1200, SILO[1] - 700, HY1, WELL + 215, -240, (HX0 - 500, SILO[1], 0), 0)
p.fall_zone('Fall_Drain_West', HX0, S0 - 60, HY0, HY1, BASIN, WELL - 70, (HX0 + 190, SILO[1] - 420, Z), 60)
p.fall_zone('Fall_Drain_North', S0 - 59, HX1, COLUMNS_Y[1] + 500, HY1, BASIN, WELL - 70, (CX - 60, SY, Z), -90)
p.fall_zone('Fall_Drain_East', S0 - 59, HX1, HY0, COLUMNS_Y[1] + 499, BASIN, WELL - 70, (CX + 148, COLUMNS_Y[1], Z), -90)
x, y = deep.at(1, CRACK)
p.fall_zone('Fall_Drain_Crack', x - 1400, x + 1400, y - 1400, y + 1400, -2940, WELL - 160, (*deep.at(1, CRACK - 420), WELL), yaw)

# --- Route --------------------------------------------------------------------------------------------------------------------------------------------------------


def go(points, z):
    for q in points:
        p.go('walk', q[0], q[1], z)


p.go('walk', 330, 0, 0)
p.go('walk', 600, 40, 0)
p.go('shot', '01_Inlet', -40, 16)
path = top.walk()
near = min(range(len(path)), key=lambda i: math.dist(path[i][:2], top.at(1, SIDE)))
at = [q for q in path if math.dist(q[:2], top.points[1][:2]) < 200][-1]
first = [q for q in path[:path.index(at) + 1]]
go(first, 0)
p.go('shot', '02_Pipe', 30, 4)
p.go('walk', *top.at(1, SIDE), 0)
p.go('walk', *top.at(1, SIDE, -350), 0)
p.go('walk', *in_side(110, 0), 0)
p.go('walk', *in_side(50, 0), 0)
p.go('shot', '03_AboveTheWell', SIDE_YAW, -34)
p.go('walk', *top.at(1, SIDE, -350), 0)
p.go('walk', *top.at(1, SIDE), 0)
go(path[path.index(at) + 1:], 0)
RING = 468
p.go('walk', *d(SILO, 180, RING), 0)
p.go('shot', '04_Silo', 0, 6)
p.go('walk', *d(SILO, 205, RING), 0)
p.go('expect', 'Sphere_Drain')
p.go('walk', *d(SILO, 180, RING), 0)
for a in (150, 125, 100, 75, 50, 25, 0):
    p.go('walk', *d(SILO, a, RING), 0)
p.go('walk', 10300, SILO[1], 0)
p.go('walk', BREAK - 90, SILO[1], 0)
p.go('shot', '05_BlackWater', -34, -22)
p.go('walk', 10300, SILO[1], 0)
for a in (0, -22, -45, -68, -90):
    p.go('walk', *d(SILO, a, RING), 0)
stop = d(SILO, CHAIN_AT, CHAIN_OUT)
c, s = rp.direction(CHAIN_AT + 90)
p.go('walk', stop[0] + 100 * c, stop[1] + 100 * s, 0)
c, s = rp.direction(CHAIN_AT - 90)
p.go('walk', *d(SILO, CHAIN_AT, 422), 0)
p.go('walk', stop[0] + 85 * c, stop[1] + 85 * s, 0)
p.go('use', 'Chain_Lid')
p.go('sleep', 6)
p.go('shot', '06_Lid', 62, 6)
p.go('wait', 'Drain_Lid', 1)
p.go('walk', *d(SILO, CHAIN_AT, 422), 0)
p.go('walk', *d(SILO, STAIR_AT - 18, RING - 20), 0)
p.go('walk', *d(SILO, STAIR_AT, 420), 0)
p.go('shot', '07_Down', 120, -38)
steps = rp.spiral_points(*SILO, LOW, STAIR_AT - 210, 1000, [(1000, True)])
p.go('walk', *d(SILO, STAIR_AT, 200), 0)
for q in steps[::-1]:
    if q[2] < -1 or abs((towards(SILO, q) - STAIR_AT + 180) % 360 - 180) > 31 or towards(SILO, q) % 360 < STAIR_AT:
        p.go('walk', *q)
for a in (75, 40, 0, -40, -80, -110):
    p.go('walk', *d(SILO, a, 440), LOW)
go(lead.walk(), LOW)
p.go('walk', *d(DARK, 90, 440), LOW)
p.go('shot', '07_Dark', 268, -6)
p.go('lamp', 1)
p.go('shot', '07_OwnLamp', 268, -6)
p.go('shot', '07_Paint', 235, -32)
p.go('walk', *d(DARK, 120, 430), LOW)
p.go('shot', '07_TheRightOne', 172, -14)
p.go('walk', *d(DARK, RIGHT_ONE, 430), LOW)
p.go('walk', *d(DARK, RIGHT_ONE, END + 200), LOW)
p.go('walk', *JOIN, LOW)
p.go('shot', '07_LightAgain', 240, 2)
p.go('lamp', 0)
for s in (BEHIND + 700, LIGHT_AT, BEHIND + TO_WELL - 300):
    p.go('walk', *below.at(0, s), LOW)
x, y = d(WELL_AT, 60, LIP + 60)
p.go('walk', x, y, LOW)
p.go('shot', '08_TheMouth', 240, -14)
p.go('jump', *d(WELL_AT, 60, LIP + 25), *d(WELL_AT, 60, 350), WELL)
p.go('walk', *WELL_AT, WELL)
p.go('shot', '09_Flap', FLAP_AT, 2)
p.go('shot', '10_TheWell', 60, 32)
path = deep.walk()
near = [q for q in path if math.dist(q[:2], deep.points[1][:2]) < 200]
go(path[:path.index(near[-1]) + 1], WELL)
a, b = deep.at(1, CRACK - 330), deep.at(1, CRACK - EDGE / 2 - 25)
p.go('walk', *a, WELL)
p.go('shot', '11_Crack', yaw, 0)
p.go('walk', *deep.at(1, CRACK - EDGE / 2 + 8), WELL)            # it stops up to 25 cm before. Only from the edge one sees the bottom
p.go('shot', '11_NoBottom', yaw + 60, -70)
p.go('jump', *b, *deep.at(1, CRACK + EDGE / 2 + 80), WELL)
go(path[path.index(near[-1]) + 1:], WELL)
p.go('walk', HX0 + 180, IN_Y + 60, Z)
p.go('shot', '12_Hall', 48, 8)
p.go('walk', HX0 + 180, 2500, Z)
p.go('walk', HX0 + 180, SILO[1] - 60, Z)
p.go('shot', '13_FallenPipe', 0, 12)
p.go('walk', *in_pipe(60))
p.go('walk', *in_pipe(LONG - 160))
p.go('jump', *in_pipe(LONG - 25)[:2], S0 + 90, SY, Z)
p.go('shot', '14_NextHall', 86, 4)
p.go('walk', CX, SY - 60, Z)
p.go('shot', '14_BrokenOffAbove', 176, 24)
OFF = 148                                   # around the columns, on the side of the exit
for i, y in enumerate(COLUMNS_Y[::-1]):
    p.go('walk', CX, y + HALF - 30, Z)
    p.go('walk', CX + OFF, y + 110, Z)
    if i == 2:
        break
    p.go('walk', CX + OFF, y - 110, Z)
    p.go('walk', CX, y - HALF + 10, Z)
    p.go('jump', CX, y - HALF - STUB + 25, CX, y - HALF - STUB - EDGE - 90, Z)
    if i == 0:
        p.go('shot', '15_Rings', 20, -14)
p.go('walk', CX + 300, COLUMNS_Y[0], Z)
p.go('walk', HX1 - 180, COLUMNS_Y[0] + 20, Z)
p.go('walk', HX1 - 180, OUT_Y, Z)
p.go('shot', '16_LookingBack', 150, 14)
go(last.walk(), WELL)
p.go('shot', '17_Pool', 0, 2)
for a in (180, 150, 120, 90, 60, 30, 0):
    p.go('walk', *d(LAST_AT, a, 400), WELL)
p.go('walk', 22600, YE, WELL)
p.go('wait', 'Drain_Door', 1)
p.go('walk', XE - 40, YE, WELL)

# --- The test of the loop. It is beside the way, so it has a file of its own ----------------------------------------------------------------------------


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


# Loop L5 from the lake to the train, as if the wind had opened the flap. The way from the lever to the lake is in place_fans.py and place_spiral.py
main_route, p.route = p.route, []
p.go('part', 22600, YE, WELL)
p.go('send', 'Flap_Drain')
p.go('power', 'Row_Drain_Back')
for a in (0, 30, 60, 90, 120, 150, 180):
    p.go('walk', *d(LAST_AT, a, 400), WELL)
go(last.walk()[::-1], WELL)
p.go('walk', HX1 - 180, OUT_Y, Z)
p.go('walk', HX1 - 180, COLUMNS_Y[0] + 20, Z)
p.go('walk', CX + 300, COLUMNS_Y[0], Z)
for i, y in enumerate(COLUMNS_Y):
    if i:
        p.go('jump', CX, y - HALF - STUB - EDGE - 25, CX, y - HALF - STUB + 90, Z)
        p.go('walk', CX, y - HALF + 10, Z)
        p.go('walk', CX + OFF, y - 110, Z)
    p.go('walk', CX + OFF, y + 110, Z)
    p.go('walk', CX, y + HALF - 30, Z)
p.go('walk', CX, SY - 60, Z)
p.go('shot', 'L5_4_NextHall', 128, 4)
p.go('jump', S0 + 20, SY, *in_pipe(LONG - 90)[:2], in_pipe(LONG - 90)[2])
p.go('walk', *in_pipe(60))
p.go('walk', HX0 + 180, SILO[1] - 60, Z)
p.go('walk', HX0 + 180, 2500, Z)
p.go('walk', HX0 + 180, IN_Y + 60, Z)
path = deep.walk()[::-1]
near = [q for q in path if math.dist(q[:2], deep.points[1][:2]) < 200]
go(path[:path.index(near[0])], WELL)
p.go('jump', *deep.at(1, CRACK + EDGE / 2 + 25), *deep.at(1, CRACK - EDGE / 2 - 80), WELL)
go(path[path.index(near[0]):], WELL)
p.go('walk', *WELL_AT, WELL)
p.go('wait', 'Flap_Drain', 1)
p.go('shot', 'L5_5_FlapOpen', FLAP_AT, 6)
p.go('walk', *d(WELL_AT, FLAP_AT, 450), WELL)
p.go('walk', *d(WELL_AT, FLAP_AT, MOUTH + 60), WELL + SILL)
p.go('walk', *d(WELL_AT, FLAP_AT, MOUTH + 190), WELL + SILL)
p.go('walk', *d(NEST, FLAP_AT + 180, 480), NEST_Z)
p.go('walk', *NEST, NEST_Z)
p.go('shot', 'L5_6_Nest', RUNG, 24)
p.go('climb', *d(NEST, RUNG, 288), NEST_Z, UP, RUNG + 180)
for a in (RUNG, 108, OUT):
    p.go('walk', *d(NEST, a, 445), UP)
p.go('walk', *d(NEST, OUT, END + 190), UP)
p.go('walk', *d(INLET, BACK, 790), slope_up(790))
p.go('use', 'Button_Drain_Steps')
p.go('wait', f'Drain_Step_{STEPS - 1}', 1)
p.go('shot', 'L5_7_Steps', BACK + 180, -16)
# The treads without a height: the player stands on the edge of the one above for as long as the round foot of the body touches it. Top and floor are checked
down = [(*d(INLET, BACK, 640), BACK_Z), *(d(INLET, BACK - TURN * i, 543) for i in range(STEPS)), (*d(INLET, BACK - TURN * STEPS - 7, 500), 0)]
go_on = [(*d(INLET, 240, 400), 0), (500, 30, 0)]
for q in (*down, *go_on, (640, -120, 0)):
    p.go('walk', *q)
p.go('shot', 'L5_8_FromBelow', towards((640, -120), d(INLET, BACK - 9, 594)), 6)
for q in (*go_on[:1], *down[::-1], *down, *go_on):                                 # and once more up from below
    p.go('walk', *q)
p.go('walk', 300, 0, 0)
p.go('wait', 'Line_Door', 1)
p.route += """walk 941350 22000 -45200
walk 941110 22040 -45200
walk 940990 22000 -45200
walk 940450 22130 -45200
shot L5_9_TheTrainWaits 160 8
walk 940100 22760 -45200
walk 938970 23000 -45200
walk 938970 23710 -44900
walk 938970 24450 -44900
walk 939260 24550 -44900
use Lever_Train_B
walk 938970 24516 -44900
train Line_Train 0.8493
shot L5_10_RidingBack 90 4
train Line_Train 0.72
shot L5_11_TheBridgeAgain 90 3
train Line_Train 0
walk -3420 25700 -45800
walk -3420 25380 -45800
shot L5_12_StationAgain 142 4
done""".split('\n')
write_loop('L5_Drain', 'Sphere_Drain', p.route)
p.route = main_route

p.reflection('Drain_Inlet', *INLET, 240, 900)
p.reflection('Drain_Pipe_0', *top.at(0, 1100), 170, 1500)
p.reflection('Drain_Pipe_1', *top.at(1, 1100), 170, 1700)
p.reflection('Drain_Pipe_2', *top.at(2, 1100), 170, 1700)
p.reflection('Drain_Pipe_3', *top.at(3, 1100), 170, 1900)
p.reflection('Drain_Silo', SILO[0] + 430, SILO[1], 260, 900)
p.reflection('Drain_Break', 10850, SILO[1], 170, 900)
p.reflection('Drain_Below_0', *lead.at(0, 700), LOW + 170, 1300)
p.reflection('Drain_Dark', *d(DARK, 330, 330), LOW + 230, 900)
p.reflection('Drain_Below_1', *below.at(0, BEHIND + 400), LOW + 170, 1100)
p.reflection('Drain_Below_2', *below.at(0, LIGHT_AT + 700), LOW + 170, 1400)
p.reflection('Drain_Well', *WELL_AT, WELL + 260, 900)
p.reflection('Drain_Deep_0', *deep.at(0, 700), WELL + 170, 1000)
p.reflection('Drain_Deep_1', *deep.at(1, 900), WELL + 170, 1200)
p.reflection('Drain_Deep_2', *deep.at(1, 2700), WELL + 170, 1900)
p.reflection('Drain_Hall', 13425, 2000, WELL + 260, 3600, 1.5)          # brighter, the black water lives from it
p.reflection('Drain_Hall_Behind', 14100, 6200, WELL + 260, 3300)
p.reflection('Drain_Last_0', *last.at(1, 400), WELL + 170, 1200)
p.reflection('Drain_Last_1', *last.at(2, 700), WELL + 170, 1200)
p.reflection('Drain_Last_2', *last.at(4, 600), WELL + 170, 1500)
p.reflection('Drain_Last', LAST_AT[0] - 400, LAST_AT[1], WELL + 220, 1100)
p.bench('450_DrainPipe', *first[-1][:2], 165, 30, 2)
p.bench('451_DrainSilo', *d(SILO, 180, 470), 165, 0, 6)
p.bench('452_DrainBreak', BREAK - 90, SILO[1], 165, -34, -22)
p.bench('453_DrainWell', *d(WELL_AT, 20, 300), WELL + 165, 200, 12)
p.bench('454_DrainHall', HX0 + 180, IN_Y + 60, WELL + 165, 48, 6)
p.bench('458_DrainCrack', *deep.at(1, CRACK - 60), WELL + 165, yaw + 70, -66)
p.bench('459_DrainNextHall', HX0 + 180, 2500, WELL + 165, 38, 4)
RESULT = p.finish()
