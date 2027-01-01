"""Meshes that only the station in the pillar uses (place_power.py). Units are cm. Safe to run again. Run build_kit.py and build_kit_shaft_look.py first.

  SM_Power_Bundle       10 m of the thick bundle in the middle: cables wound around each other. Origin at its lower end, pieces fit on top of each other
  SM_Power_Rack         a frame with four big glass bulbs that turn the current, 300 wide and 262 high. Back at x = 0, +X to the room, origin on the floor.
  SM_Power_Bulbs        their glass, SM_Power_Arc the arc that burns in one of them. Origin of the arc: the foot of its bulb (see BULBS)
  SM_Power_Glow         a thin ring of light around an insulator, only there while it carries current. Origin at the foot of the insulator
  SM_Power_Clamp        what holds the three strands in the passage, and a small lamp. Origin on the floor below the strands, +X away from the wall, strands along Y at STRANDS
  SM_Power_Ledge_Plain  SM_Ledge_Out_12 without the bracket below, for above a door. The same origin
  SM_Power_Break        the wall of the well where somebody broke through, 30 degrees wide and BREAK_HIGH high, middle at +X. _Core: the stone in the break, _Iron: the bars that stood
                        in it. Origin: axis of the pillar, on the bottom of the well
  SM_Power_Chunk_A, _B, _C  pieces of that wall, 35 to 70 across, origin on the floor
  SM_Power_Rim          15 degrees of a raised rim of steel around the hole in the floor. Origin: middle of the circle, on the floor, middle at +X
  SM_Power_Hatch        a hatch of steel that is shut, 104 x 136, 38 above the floor. Origin on the wall and on the floor, faces +X
  SM_Power_Hatch_Frame  the reveal around it, cast with the wall: it stands 11 out, so the hatch lies in the wall and not on it. Same origin
  SM_Power_Strand_0..2  the three strands of cables from the bundle through the whole passage, see power_way.py. Origin: axis of the pillar, on the floor of the passage
  SM_Power_Insulator    glazed discs between two caps of iron, 95 high, origin at the foot. Two caps and five rims: M_Power_Glaze finds them by their height
  SM_Power_Tread        a walkway of 160 x 140 on top of the thick pipe in the third gap, SM_Power_Chest where that pipe turns down. Origin: middle of what one stands on, see tread() and chest()
  SM_Power_Pier_End     the end of the pier, cut to fit the ledge around the pillar, see pier_end(). Origin: where the last SM_Walkway ends, +X along the way
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
import round_place as rp
importlib.reload(rp)
import round_lib
importlib.reload(round_lib)
import rope_lib
importlib.reload(rope_lib)
import tube_lib
importlib.reload(tube_lib)
import power_way
importlib.reload(power_way)
import fine_lib
importlib.reload(fine_lib)
from fine_lib import ALWAYS, Fine
from kit_lib import Shape, append_buffers, cross, existing, report, static_mesh, sub, unit
from round_lib import ABOVE, LEFT, Hull, Line, Round, ngon, rect, wall

concrete, metal, deck = existing('M_Concrete'), existing('M_Metal'), existing('M_Deck')
WELL, FLOOR = 506, 1185         # radius of the hole in the floor of the station, and of the floor
meshes = {}


def station_floor():
    """A round floor with a hole. Origin: middle of the circle, on the walking surface."""
    s = Shape()
    s.lathe(0, 0, 0, [(FLOOR, 0), (1010, 0), (1008, -2), (992, -2), (990, 0), (760, 0), (758, -2), (742, -2), (740, 0), (560, 0), (556, 3), (WELL, 3), (WELL, -40), (FLOOR, -40)], 72, size=100)
    hull = Shape()
    wide = 2 * FLOOR * math.tan(math.radians(7.5)) + 2
    for i in range(24):
        a = math.radians(15 * i + 7.5)
        r = (WELL + FLOOR) / 2 + 2
        hull.box(r * math.cos(a), r * math.sin(a), -20, FLOOR - WELL - 4, wide, 40, yaw=15 * i + 7.5)
    return s, hull


def lid():
    """One half of the lid over the hole, x from 0 to its rim. It slides along +X below the floor. Origin: middle of the circle, on top of the floor."""
    s, hull = Shape(), Shape()
    n = 10
    for i in range(n):
        y0, y1 = -WELL + 2 * WELL * i / n, -WELL + 2 * WELL * (i + 1) / n
        near = 0.0 if y0 <= 0 <= y1 else min(abs(y0), abs(y1))
        reach = math.sqrt(WELL ** 2 - near ** 2)
        s.box(reach / 2 + 1, (y0 + y1) / 2, -48.5, reach, (y1 - y0) - 1.6, 9, bevel=1.0, size=60)
        hull.box(reach / 2 + 1, (y0 + y1) / 2, -49, reach, y1 - y0, 14)
    s.box(6, 0, -46, 9, 2 * WELL - 30, 9, bevel=1.0, size=30)          # the edge where the halves meet
    for x in (120, 270):
        s.box(x, 0, -56, 14, 2 * math.sqrt(WELL ** 2 - x ** 2) - 20, 7, size=14)
    return s, hull


def board(seed, alive):
    """A tall switch board of 240 x 330, back at x = 0, +X to the room. Origin on the floor. Nothing on it can be read."""
    r = random.Random(seed)
    s = Shape().box(22, 0, 165, 44, 240, 330, size=200)
    s.box(27, 0, 12, 56, 246, 24, bevel=1.5).box(27, 0, 324, 56, 246, 18, bevel=1.5)
    for y in (-120, -40, 40, 120):
        s.box(47, y, 168, 8, 7, 292, bevel=0.8)
    for i in range(3):
        y = -80 + 80 * i
        z = 40
        while z < 290:
            high = r.choice((34, 46, 62))
            high = min(high, 304 - z)
            if high < 20:
                break
            kind = r.random()
            s.box(45.5, y, z + high / 2, 5, 66, high - 5, bevel=0.8)
            if kind < 0.35:                     # a row of knife switches
                for k in range(3):
                    s.box(54, y - 20 + 20 * k, z + high / 2, 12, 3, min(high - 14, 26), pitch=r.choice((-24, 24)), bevel=0.4)
            elif kind < 0.65:                   # round windows of gauges without a scale
                for k in range(2):
                    s.tube(49, y - 16 + 32 * k, z + high / 2, min(11, high / 2 - 5), 5, 18, pitch=90)
                    s.tube(51.8, y - 16 + 32 * k, z + high / 2, 1.6, 1.4, 8, pitch=90)
            elif kind < 0.85:                   # slots for air
                for k in range(int((high - 12) // 6)):
                    s.box(48.6, y, z + 9 + 6 * k, 2.4, 52, 2.2, size=2.2)
            else:
                s.box(50, y + 20, z + high / 2, 6, 5, 14, bevel=0.6)
            z += high
    for y in (-70, -10, 55):                    # cables out of the top
        s.path([(20, y, 326), (18, y + 2, 370), (10, y + 5, 420), (4, y + 6, 520)], r.uniform(3.5, 6), 8)
    return s


def insulator():
    """Glazed discs with a rim that drips, between two caps of iron. Origin at its foot, 95 high. Closed below as well: some lie on the floor. Its material finds the caps by their height."""
    caps = [(0.3, 0), (13.2, 0), (14, 0.8), (14, 4.6), (12.6, 6), (8.4, 6.4), (7.6, 7.6)]
    profile = [(6.4, 7.6)]
    for i in range(5):
        z, reach = 12 + 14 * i, 15 - i
        profile += [(5.6, z - 1.4), (5.9, z + 1.2), (reach - 4.6, z + 1.5), (reach - 2.4, z + 0.2), (reach - 1.3, z - 1.5), (reach - 0.4, z - 1.2), (reach, z + 0.3), (reach - 0.5, z + 1.9), (reach - 2.6, z + 3.4), (7.6, z + 6.4), (5.8, z + 9.6)]
    profile += [(5.6, 85.0)]
    top = [(7.4, 85.0), (8, 86), (8, 93.8), (7, 95), (0.3, 95.1)]
    rims = [(15 - i, 12 + 14 * i) for i in range(5)]

    def thin(x, y, z):
        r = math.hypot(x, y)
        return max((1.0 - min((reach - r) / 1.7, 1.0) for reach, height in rims if abs(z - height) < 2.4), default=0.0)
    s = Fine(thin)
    s.lathe(0, 0, 0, caps, 20, size=30)
    s.lathe(0, 0, 0, profile, 28, smooth=True, size=40)
    return s.lathe(0, 0, 0, top, 20, size=20)


def bundle():
    """Cables that wind around each other. After 10 m each one is where another one began, so the pieces fit."""
    s = Shape()
    n, high = 9, 1000
    for i in range(n):
        line = []
        for k in range(25):
            t = math.tau * (i / n + 5 / n * k / 24)
            line.append((43 * math.cos(t), 43 * math.sin(t), high * k / 24))
        s.path(line, 14.5 if i % 3 else 11.5, 14, size=26)
    s.tube(0, 0, high / 2, 33, high, 12)
    for i, z in enumerate((120, 470, 830)):                                     # straps
        s.tube(0, 0, z, 60, 13, 32, size=30)
        s.box(61 * math.cos(2.1 * i), 61 * math.sin(2.1 * i), z, 12, 20, 19, yaw=math.degrees(2.1 * i), bevel=1.0, size=16)
    return s


BULBS = [(34, y, 92) for y in (-105, -35, 35, 105)]             # foot of the glass in the rack


def rack():
    s = Shape()
    for y in (-146, 146):
        for x in (6, 60):
            s.box(x, y, 131, 7, 7, 262, bevel=0.6, size=9)
    for z, thick in ((8, 9), (84, 7), (256, 7)):
        for x in (6, 60):
            s.box(x, 0, z, 6, 288, thick, bevel=0.6, size=9)
        for y in (-146, 146):
            s.box(33, y, z, 50, 6, thick, bevel=0.6, size=9)
    s.box(33, 0, 46, 46, 276, 60, bevel=1.5, size=60)                           # the transformers below
    for i in range(9):
        s.box(57.5, -120 + 30 * i, 46, 3, 4, 50, size=4)
    s.box(5, 0, 170, 3, 286, 160, size=100)
    for x, y, z in BULBS:
        s.tube(x, y, z - 1, 12, 8, 14, size=16)
        for t in (-1, 1):                                                       # its arms are fed from the back and from above
            s.path([(x, y + 15 * t, z + 74), (x - 5, y + 19 * t, z + 98), (x - 15, y + 19 * t, z + 128), (x - 25, y + 17 * t, z + 164)], 1.5, 6, size=6)
        s.tube(x, y, 246, 4, 20, 8, size=8)
        s.tube(x, y, 214, 1.6, 50, 6, size=6)
    return s


def bulb(s, x, y, z):
    """A glass like a pear that stands on its head, with two short arms."""
    s.lathe(x, y, z, [(8, 0), (9, 5), (17, 14), (25, 28), (29, 44), (27, 60), (20, 75), (11, 88), (6, 98), (0.3, 101)], 14, smooth=True, size=40)
    for t in (-1, 1):
        s.path([(x, y + 17 * t, z + 40), (x, y + 24 * t, z + 50), (x, y + 24 * t, z + 63), (x, y + 17 * t, z + 74)], 4.5, 7, size=9)


def arc():
    """What burns in a bulb: a bright pool below, and arms of light that run to the arms of the glass. It lies on the glass, because one can't look through that one."""
    s = Shape()
    s.lathe(0, 0, 0, [(17.6, 13.5), (25.8, 27.5), (26.6, 30), (18.4, 13.0)], 14, size=30)
    for i in range(7):
        t = math.tau * i / 7 + 0.3
        c, d = math.cos(t), math.sin(t)
        s.path([(26.2 * c, 26.2 * d, 27), (29.8 * math.cos(t + 0.12), 29.8 * math.sin(t + 0.12), 43), (27.8 * math.cos(t + 0.02), 27.8 * math.sin(t + 0.02), 59), (20.6 * math.cos(t + 0.16), 20.6 * math.sin(t + 0.16), 75)],
               0.9 if i % 2 else 1.4, 5, size=14)
    for z, r in ((87, 11.8), (43, 29.7)):
        s.lathe(0, 0, 0, [(r, z), (r + 0.5, z + 1.6), (r - 0.4, z + 3.2)], 14, size=20)
    return s


def glow():
    s = Shape()
    for k in range(3):
        z = 12 + 14 * (k + 1)
        s.lathe(0, 0, 0, [(15.4 - k - 1, z + 1.8), (16.4 - k - 1, z + 4), (15.4 - k - 1, z + 6.2)], 12, size=30)
    return s


def plain_ledge():
    """See ledge() in build_kit_round.py. A bracket would hang into the door below it."""
    way, half = wall(1200.0, False), rp.ARC / 2
    facets = rp.FACETS[12]
    s = Round()
    s.blocks(way, half, -half, 1, facets, rect(-12, rp.LEDGE, -24, 0), 1.5, {LEFT}, 5000.0)
    s.loft(way.stations(half, -half, facets), rect(-12, rp.LEDGE - 15, -rp.THICK, -23.4), 1.5, {LEFT, ABOVE}, size=60)
    s.loft(way.stations(half, -half, facets), ngon(255, -44.6, 5, 8), smooth=True)
    return s, Hull().loft(way.stations(half, -half, facets), rect(-12, rp.LEDGE, -rp.THICK, 0))


def pier_end():
    """The ledge around the pillar begins with a tip that points at the pier (165 degrees). Here the grating is cut along it, half a centimeter away, so that nothing lies on top of
    anything else. The numbers are those of place_power.py: the pier is 400 wide around x = -1500, and SM_Walkway ends at PIER_END. On the left it goes on to y = 330, with a railing."""
    reach, gap = 1500 * 1310 / 1200, 0.6
    c, d = math.cos(math.radians(165)), math.sin(math.radians(165))

    def local(x, y):
        return PIER_END - y, x + 1500

    def beside(y=None, x=None):
        """On the line along the end of the ledge"""
        t = (y - gap * -c) / d if x is None else (x - gap * d) / c
        return t * c + gap * d, t * d - gap * c

    tip = beside(x=(reach + gap) * c + gap * d)
    arc = [((reach + gap) * math.cos(math.radians(165 + v)), (reach + gap) * math.sin(math.radians(165 + v))) for v in (rp.ARC / rp.FACETS[12], 2 * rp.ARC / rp.FACETS[12])]
    low = 330.0
    a, b = next((p, q) for p, q in zip([tip, *arc], arc) if q[1] < low <= p[1])
    foot = (a[0] + (b[0] - a[0]) * (a[1] - low) / (a[1] - b[1]), low)
    between = [q for q in arc if q[1] > low]
    right = beside(x=-1300.0)
    outline = [local(*q) for q in ((-1700, PIER_END), (-1300, PIER_END), right, tip, *between, foot, (-1700, low))]
    s = Round()
    s.loft(Line((0, 0, -12), (0, 0, 0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(), outline, size=5000.0)
    left_end, right_end = PIER_END - low, PIER_END - right[1]
    s.span(0, left_end - 1, -195, -175, -58, -11, bevel=1.5)
    s.span(0, right_end - 14, 175, 195, -58, -11, bevel=1.5)
    s.span(40, 54, -176, local(*tip)[1] - 14, -38, -11.5)
    for y, end in ((-194, left_end - 4), (194, right_end - 4)):
        for z in (38, 74, 110):
            s.tube(end / 2, y, z, 2.6, end, 10, pitch=90)
        for x in (end / 2, end - 2.5):
            s.box(x, y, 55, 5, 5, 110)
    side = local(*foot)[1] - 8                      # and around the corner, up to the ledge
    for z in (38, 74, 110):
        s.tube(left_end - 6.5, (side - 194) / 2, z, 2.6, side + 194, 10, yaw=90, pitch=90)
    s.box(left_end - 6.5, side, 55, 5, 5, 110)
    c_ = Hull()
    c_.prism([local(*q) for q in ((-1700, PIER_END), (tip[0], PIER_END), tip, foot, (-1700, low))], -40, 0)
    c_.prism([local(*q) for q in ((tip[0], PIER_END), (-1300, PIER_END), right, tip)], -40, 0)
    c_.box(left_end / 2, -194, 55, left_end, 10, 110).box(right_end / 2, 194, 55, right_end, 10, 110).box(left_end - 5, (side - 194) / 2, 55, 10, side + 194, 110)
    return s, c_


PIER_END = 428.0


STRANDS = power_way.STRANDS                         # height and thickness


def clamp():
    """A plate at the wall, a strap around each strand, and the box of the small lamp above them"""
    s = Shape().box(-6.8, 0, 61, 1.6, 15, 58, bevel=0.4, size=40)
    for z in (35, 87):
        s.box(-11, 0, z, 9, 9, 4, size=9)               # it stands off the wall
        for y in (-4.5, 4.5):
            s.tube(-5.6, y, z, 1.3, 1.6, 6, pitch=90, size=3)
    for z, thick in STRANDS:
        k = 6.0 * thick + 0.7
        for side in (-1, 1):
            s.box((k - 6) / 2, 0, z + side * (k + 0.4), k + 7, 4.6, 0.9, bevel=0.2, size=12)
        s.box(k + 0.4, 0, z, 0.9, 4.6, 2 * k + 1.6, bevel=0.2, size=12)
        s.tube(k + 1.2, 0, z, 1.1, 1.6, 6, pitch=90, size=3)
    # As wide as the lamp in it, which is 20
    s.box(0.5, 0, 81.5, 15, 24, 1.4, bevel=0.3, size=14).box(0.5, 0, 88.5, 15, 24, 1.4, bevel=0.3, size=14)
    for y in (-11.4, 11.4):
        s.box(0.5, y, 85, 15, 1.2, 6.5, bevel=0.2, size=14)
    return s.box(-4, 0, 85, 5, 22.4, 6, size=8)


# --- The pipe one lands on ---------------------------------------------------------------------------------------------------------------

LAND_PIPE, LAND_AXIS = 84.0, 91.0           # as in place_power.py: radius of the pipe, and how far its middle lies below the tread


def studs(s, x0, x1, half, z, step=16.0):
    """Short raised bars on steel one walks on, in turned pairs"""
    n = max(1, round((x1 - x0) / step))
    m = max(1, round(2 * half / 17.0))
    for i in range(n):
        for k in range(m):
            s.box(x0 + (x1 - x0) * (i + 0.5) / n, -half + 2 * half * (k + 0.5) / m, z, 2.2, 11, 1.2, yaw=40 if (i + k) % 2 else -40, size=2.6)


def tread():
    """A walkway of steel plate that rides on a thick pipe. 160 along X, 140 wide, its top at 0."""
    s, c = Shape(), Shape().box(0, 0, -5, 160, 140, 10)
    s.box(0, 0, -1.6, 159, 130, 3.2, bevel=0.5, size=80)
    for y in (-67.5, 67.5):
        s.box(0, y, -3.4, 159.4, 5, 9.6, bevel=0.7, size=40)
    for x in (-54, 54):
        s.box(x, 0, -6.4, 9, 128, 6.6, bevel=0.6, size=30)
        for y in (-52, 52):                 # feet down to the round of the pipe
            low = -LAND_AXIS + math.sqrt(LAND_PIPE ** 2 - (abs(y) + 5) ** 2) - 2
            s.box(x, y, (low - 8) / 2, 8, 10, -8 - low, bevel=0.5, size=20)
        s.tube(x, 0, -LAND_AXIS, LAND_PIPE + 1.6, 10, 28, pitch=90, size=30)        # a band around the pipe, with an ear and a bolt on each side
        for side in (-1, 1):
            s.box(x, side * (LAND_PIPE + 5), -LAND_AXIS, 10, 10, 13, bevel=0.6, size=12)
            s.tube(x, side * (LAND_PIPE + 5), -LAND_AXIS, 2.0, 19, 6, size=5)
        for y in (-40, 40):
            s.tube(x, y, 0.6, 2.2, 1.6, 6, size=3)
    return s, c


def chest():
    """Where the thick pipe turns down: a cast box with a lid one can stand on, 150 along X, 190 wide, 200 high, its top at 0. The pipe comes in at +X."""
    s, c = Shape(), Shape().box(0, 0, -100, 150, 190, 200)
    s.box(0, 0, -103, 136, 172, 186, bevel=5, size=ALWAYS)
    s.box(0, 0, -4, 150, 190, 8, bevel=1.4, size=80).box(0, 0, -12.5, 146, 184, 7, bevel=1.2, size=60)
    studs(s, -60, 60, 70, 0.3, 17.0)
    spots = [(x, side * 89) for side in (-1, 1) for x in (-68, -34, 0, 34, 68)] + [(side * 69, y) for side in (-1, 1) for y in (-53, -18, 18, 53)]
    for x, y in spots:
        s.tube(x, y, 0.9, 3.0, 2.6, 6, size=4)
        s.tube(x, y, -17.4, 2.6, 3.0, 6, size=4)
    for y in (-1, 1):                       # ribs on both sides, and a foot all around
        for x in (-46, 0, 46):
            s.box(x, y * 89, -104, 7, 9, 172, bevel=0.8, size=30)
    s.box(0, 0, -194, 146, 184, 12, bevel=1.4, size=60)
    s.tube(71, 0, -LAND_AXIS - 13, LAND_PIPE + 10, 9, 32, pitch=90, size=60)            # the ring in which the pipe ends
    s.tube(78, 0, -LAND_AXIS - 13, LAND_PIPE + 3.5, 9, 32, pitch=90, size=40)
    for k in range(16):
        a = math.tau * (k + 0.5) / 16
        y, z = (LAND_PIPE + 6.6) * math.cos(a), -LAND_AXIS - 13 + (LAND_PIPE + 6.6) * math.sin(a)
        s.tube(76.4, y, z, 2.3, 2.6, 6, pitch=90, size=4)
    # The other side: a lid over a hand hole, with a bar across
    s.tube(-70, 0, -100, 58, 6, 28, pitch=90, size=40).tube(-74, 0, -100, 46, 4, 28, pitch=90, size=30)
    for k in range(10):
        a = math.tau * k / 10
        s.tube(-74, 52 * math.cos(a), -100 + 52 * math.sin(a), 2.6, 3.0, 6, pitch=90, size=4)
    s.box(-79, 0, -100, 8, 70, 9, bevel=1.0, size=20).tube(-85, 0, -100, 5.2, 8, 6, pitch=90, size=8)
    return s, c


def hatch_frame():
    s, c = Shape(), Shape()
    for x, y, z, a, b, h in ((5.5, -60.5, 106, 11, 16, 170), (5.5, 60.5, 106, 11, 16, 170), (5.5, 0, 183, 11, 105, 16), (6.5, 0, 28.5, 13, 105, 18)):        # the lowest one is a step
        s.box(x, y, z, a, b, h, bevel=1.4, size=60)
        c.box(x, y, z, a, b, h)
    return s, c


def hatch():
    """A way into what lies behind the wall of the passage, shut: a frame, a leaf with ribs, two hinges, two handles. Origin on the wall and on the floor, faces +X, 104 x 136."""
    s = Shape()
    low, high, half = 38.0, 174.0, 52.0
    middle = (low + high) / 2
    for y in (-half + 5, half - 5):
        s.box(2.4, y, middle, 5.8, 10, high - low, bevel=0.6, size=40)
    for z in (low + 5, high - 5):
        s.box(2.3, 0, z, 5.4, 2 * half - 20, 10, bevel=0.6, size=40)
    s.box(1.0, 0, middle, 3.0, 2 * half - 22, high - low - 22, bevel=0.5, size=60)          # the leaf, a finger wide gap all around
    for z in (middle - 34, middle, middle + 34):
        s.box(3.1, 0, z, 1.8, 2 * half - 34, 6, bevel=0.5, size=14)
    for y in (-half + 21, half - 21):
        s.box(3.0, y, middle, 1.5, 5, high - low - 32, bevel=0.4, size=14)
    for z in (low + 30, high - 30):                                                          # hinges
        s.tube(5.6, -half + 10.5, z, 1.9, 17, 10, size=8).box(4.0, -half + 17, z, 1.6, 13, 11, bevel=0.3, size=10)
        s.box(5.6, half - 13, z, 3.4, 6, 6, bevel=0.5, size=8)                                # a boss, and the handle that turns on it and lies over the frame
        s.box(8.0, half - 19, z + 8, 1.8, 3.6, 25, roll=32, bevel=0.5, size=12)
    for y in (-half + 5, half - 5):
        for k in range(5):
            s.tube(5.6, y, low + 14 + (high - low - 28) * k / 4, 1.4, 1.5, 6, pitch=90, size=4)
    return s


# --- The broken wall ------------------------------------------------------------------------------------------------------------------
# It used to be made of the plain pieces of the wall at different heights, which looked like stairs. Concrete breaks in facets, around the stones in it, and the bars stay

BREAK_R, BREAK_THICK, BREAK_HIGH, BREAK_WIDE = 512.0, 44.0, 330.0, 30.0


def faceted(m, triangles, towards):
    """Every triangle with its own normal, so that the edges of the facets stay hard. `towards(middle)`: roughly where it looks."""
    vertices, normals, index = [], [], []
    for corners in triangles:
        n = cross(sub(corners[1], corners[0]), sub(corners[2], corners[0]))
        if sum(v * v for v in n) < 1e-6:
            continue
        n = unit(n)
        way = towards(tuple(sum(c[k] for c in corners) / 3 for k in range(3)))
        if sum(a * b for a, b in zip(n, way)) < 0:
            n = tuple(-v for v in n)
        k = len(vertices)
        vertices += corners
        normals += [n] * 3
        index.append((k, k + 1, k + 2))
    append_buffers(m, vertices, normals, index)


def rock(s, at, size, r, squash=0.7, size_lod=None):
    """A piece of broken stone: a ball of few facets, pushed in and out."""
    rings, sides = 4, 7
    turn = r.uniform(0, 6.28)
    rows = []
    for i in range(rings + 1):
        up = math.pi * i / rings
        ring = []
        for k in range(sides):
            a = turn + math.tau * (k + 0.5 * (i % 2)) / sides
            q = size * (r.uniform(0.68, 1.05) if 0 < i < rings else 0.8)
            ring.append((at[0] + q * math.sin(up) * math.cos(a), at[1] + q * math.sin(up) * math.sin(a), at[2] + q * squash * math.cos(up)))
        rows.append(ring)
    triangles = []
    for lower, upper in zip(rows, rows[1:]):
        for k in range(sides):
            a, b, c, d = lower[k], lower[(k + 1) % sides], upper[k], upper[(k + 1) % sides]
            triangles += [(a, b, d), (a, d, c)]
    s.parts.append((size_lod or 2.2 * size, lambda m, error: faceted(m, triangles, lambda q: sub(q, at))))


def broken_wall():
    r = random.Random('power_break')
    half = math.radians(BREAK_WIDE / 2)
    middle = 158.0

    def place(u, z, out):
        """u: cm along the wall, out: cm behind its face"""
        a = u / BREAK_R
        return (BREAK_R + out) * math.cos(a), (BREAK_R + out) * math.sin(a), z

    # The edge: corners at random distances, straight in between, with small teeth on it
    corners = 19
    angles = [math.tau * (i + r.uniform(-0.32, 0.32)) / corners for i in range(corners)]
    reach = [r.uniform(0.80, 1.10) for _ in range(corners)]
    n = 114

    def edge(k):
        t = math.tau * k / n
        for i in range(corners):
            a, b = angles[i], angles[(i + 1) % corners] + (math.tau if i == corners - 1 else 0)
            for q in (t, t + math.tau, t - math.tau):
                if a <= q < b:
                    f = (q - a) / (b - a)
                    return t, reach[i] * (1 - f) + reach[(i + 1) % corners] * f
        return t, 1.0

    teeth = [r.uniform(-3.2, 3.2) for _ in range(n)]
    front = []
    for k in range(n):
        t, q = edge(k)
        front.append((112 * q * math.cos(t) + teeth[k] * math.cos(t), middle + 128 * q * math.sin(t) + teeth[k] * math.sin(t)))
    limit = half * BREAK_R

    def border(k):
        """Where the ray from the middle through this point of the edge meets the rectangle around."""
        u, z = front[k][0], front[k][1] - middle
        f = min(limit / abs(u) if abs(u) > 1e-6 else 1e9, ((BREAK_HIGH - middle) if z > 0 else middle) / abs(z) if abs(z) > 1e-6 else 1e9)
        return u * f, middle + z * f

    outer = [border(k) for k in range(n)]
    for u, z in ((-limit, 0), (limit, 0), (-limit, BREAK_HIGH), (limit, BREAK_HIGH)):          # the closest points move into the four corners
        k = min(range(n), key=lambda i: math.dist(outer[i], (u, z)))
        outer[k] = (u, z)
    face = Shape()

    def draw_face(m, error):
        vertices, normals, triangles = [], [], []
        rows = 4
        for j in range(rows + 1):
            for k in range(n):
                f = j / rows
                u, z = (outer[k][i] * (1 - f) + front[k][i] * f for i in (0, 1))
                vertices.append(place(u, z, 0.0))
                a = u / BREAK_R
                normals.append((-math.cos(a), -math.sin(a), 0.0))
        for j in range(rows):
            for k in range(n):
                a, b, c, d = j * n + k, j * n + (k + 1) % n, (j + 1) * n + k, (j + 1) * n + (k + 1) % n
                triangles += [(a, b, d), (a, d, c)]
        append_buffers(m, vertices, normals, triangles)

    face.parts.append((300, draw_face))
    core = Shape()
    rows, depth = [], 6
    slope = [r.uniform(-16, 12) for _ in range(corners)]          # the hole gets wider or narrower on its way through
    for j in range(depth + 1):
        f = j / depth
        row = []
        for k in range(n):
            u, z = front[k]
            long = math.hypot(u, z - middle)
            i = int(k * corners / n)
            push = 0.0 if j == 0 else slope[i] * f + r.uniform(-3.4, 3.4) - 5.0 * math.sin(math.pi * f)
            row.append(place(u * (1 - push / long), middle + (z - middle) * (1 - push / long), BREAK_THICK * f + (r.uniform(-2, 2) if 0 < j < depth else 0)))
        rows.append(row)
    triangles = []
    for a_, b_ in zip(rows, rows[1:]):
        for k in range(n):
            a, b, c, d = a_[k], a_[(k + 1) % n], b_[k], b_[(k + 1) % n]
            triangles += [(a, b, d), (a, d, c)] if (k + len(triangles)) % 4 else [(a, b, c), (b, d, c)]
    centre = place(0, middle, BREAK_THICK / 2)
    core.parts.append((300, lambda m, error: faceted(m, triangles, lambda q: sub(centre, q))))
    for _ in range(95):                                           # stones that stick out of the break
        k, j = r.randrange(n), r.randrange(1, depth)
        rock(core, rows[j][k], r.uniform(1.4, 3.6), r, 0.85, 6)

    # The bars stood in a grid, 14 cm behind the face. What is left of them is bent into the hole
    iron = Shape()
    for upright in (True, False):
        at = -88.0 if upright else 62.0
        while at < (90 if upright else 262):
            for way in (-1, 1):
                close = [q for q in front if abs((q[0] if upright else q[1]) - at) < 7 and ((q[1] - middle) if upright else q[0]) * way > 0]
                if not close or r.random() < 0.18:
                    continue
                stop = (min if way > 0 else max)((q[1] if upright else q[0]) for q in close)
                long, lean, out = r.uniform(14, 62), r.uniform(-0.5, 0.5), r.uniform(-0.9, 0.35)
                points = []
                for i in range(7):
                    f = i / 6
                    along = stop + way * 16 - way * (16 + long) * f
                    bent = max(f - 0.25, 0.0) ** 1.6 * long
                    u, z = (at + lean * bent, along) if upright else (along, at + (lean - 0.35) * bent)
                    points.append(place(u, z, 14 + out * bent))
                iron.path(points, 0.85, 6, size=8)
            at += r.uniform(17, 24)

    hull = Shape()
    for i in range(10):                                           # what one can't walk through
        u0, u1 = -limit + 2 * limit * i / 10, -limit + 2 * limit * (i + 1) / 10
        inside = [q[1] for q in front if u0 - 4 <= q[0] <= u1 + 4]
        for z0, z1 in ([(0, min(inside)), (max(inside), BREAK_HIGH)] if inside else [(0, BREAK_HIGH)]):
            x, y, _ = place((u0 + u1) / 2, 0, BREAK_THICK / 2)
            hull.box(x, y, (z0 + z1) / 2, BREAK_THICK, u1 - u0 + 4, z1 - z0, yaw=math.degrees((u0 + u1) / 2 / BREAK_R))
    return face, core, iron, hull


def chunk(size, seed):
    """A piece of the wall: one side is still smooth, the rest is broken."""
    r = random.Random(f'power_chunk_{seed}')
    s = Shape()
    rock(s, (0, 0, 0.36 * size), size, r, 0.5, 60)
    for _ in range(9):
        a, q = r.uniform(0, 6.28), r.uniform(0.55, 0.8) * size
        rock(s, (q * math.cos(a), q * math.sin(a), r.uniform(0.2, 0.5) * size), r.uniform(1.6, 3.4), r, 0.85, 6)
    return s


def rim_piece():
    """Steel around the hole, as high as a hand is long: nothing rolls into the well, and one sees where the floor ends."""
    s = Shape()
    profile = [(509, 0.2), (509, 15), (511.5, 18), (524, 18), (526.5, 15), (526.5, 1.6), (541, 1.6), (541, 0.2)]
    n, half = 6, 7.5

    def build(m, error):
        steps = n if error < 1.5 else 2
        triangles_v, normals, triangles = [], [], []
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            long = math.hypot(r1 - r0, z1 - z0)
            nr, nz = -(z1 - z0) / long, (r1 - r0) / long          # out of the metal
            base = len(triangles_v)
            for i in range(steps + 1):
                a = math.radians(-half + 2 * half * i / steps)
                for q, z in ((r0, z0), (r1, z1)):
                    triangles_v.append((q * math.cos(a), q * math.sin(a), z))
                    normals.append((nr * math.cos(a), nr * math.sin(a), nz))
            for i in range(steps):
                a = base + 2 * i
                triangles += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        append_buffers(m, triangles_v, normals, triangles)

    s.parts.append((200, build))
    a = math.radians(half)
    for side in (-1, 1):                                          # the plates that join two pieces
        s.box(527.6 * math.cos(a * side * 0.965), 527.6 * math.sin(a * side * 0.965), 9.5, 1.4, 7, 13, yaw=math.degrees(a * side * 0.965), bevel=0.3, size=13)
    for k in range(4):
        a = math.radians(-half + 2 * half * (k + 0.5) / 4)
        s.tube(534 * math.cos(a), 534 * math.sin(a), 2.6, 1.7, 2.2, 6, size=4)
    return s


def add(name, shape, material, collision=None, **more):
    meshes[name] = static_mesh(name, shape, material, collision, **more)


shape, hull = station_floor()
add('SM_Power_Floor', shape, concrete, hull, lods=False)
shape, hull = lid()
add('SM_Power_Lid', shape, metal, hull, thin=4.0)
add('SM_Power_Board_A', board(3, True), metal, Shape().box(25, 0, 165, 50, 244, 330), thin=2.0)
add('SM_Power_Board_B', board(8, False), metal, Shape().box(25, 0, 165, 50, 244, 330), thin=2.0)
add('SM_Power_Insulator', insulator(), tube_lib.glaze('M_Power_Glaze'), Shape().tube(0, 0, 47.5, 14, 95, 8), thin=3.0)
shape, hull = tread()
add('SM_Power_Tread', shape, deck, hull, thin=6.0, meters=True)
shape, hull = chest()
add('SM_Power_Chest', shape, metal, hull, thin=6.0)
laid = tube_lib.rubber('M_Power_Strand', 5.0, lobes=3, turn=16.0, step=0.55, groove=0.9, threads=12, weave=0.22)
for i, (_, thick) in enumerate(power_way.STRANDS):
    add(f'SM_Power_Strand_{i}', tube_lib.Tubes([tube_lib.laid(power_way.strand(i), 6.0 * thick)], 12), laid, lod_scale=1.0)
    tube_lib.exact(meshes[f'SM_Power_Strand_{i}'])
shape, hull = plain_ledge()
add('SM_Power_Ledge_Plain', shape, concrete, hull)
shape, hull = pier_end()
add('SM_Power_Pier_End', shape, deck, hull, thin=5.0, meters=True)
add('SM_Power_Bundle', bundle(), existing('M_Cable'), Shape().tube(0, 0, 500, 60, 1000, 8))
add('SM_Power_Rack', rack(), metal, Shape().box(33, 0, 131, 66, 300, 262), thin=5.0)
glass = Shape()
for spot in BULBS:
    bulb(glass, *spot)
add('SM_Power_Bulbs', glass, existing('M_Power_Glass'))
add('SM_Power_Arc', arc(), existing('M_Power_Arc'))
add('SM_Power_Clamp', clamp(), metal, thin=2.0)
add('SM_Power_Hatch', hatch(), existing('M_Door_Fine'), Shape().box(2.5, 0, 106, 5, 104, 136), thin=2.0)
frame, frame_hull = hatch_frame()
add('SM_Power_Hatch_Frame', frame, concrete, frame_hull, thin=8.0)
add('SM_Power_Glow', glow(), existing('M_Power_Arc'))
face, core, iron, hull = broken_wall()
add('SM_Power_Break', face, concrete, hull, lods=False)
add('SM_Power_Break_Core', core, existing('M_Stone'), lods=False)
add('SM_Power_Break_Iron', iron, existing('M_Rim_Iron'), lods=False)
for i, (kind, size) in enumerate((('A', 26), ('B', 19), ('C', 34))):
    add(f'SM_Power_Chunk_{kind}', chunk(size, i), existing('M_Stone'), Shape().box(0, 0, 0.36 * size, 1.5 * size, 1.5 * size, 0.7 * size), lod_scale=1.0)
add('SM_Power_Rim', rim_piece(), metal, thin=3.0)
RESULT = report(meshes)
