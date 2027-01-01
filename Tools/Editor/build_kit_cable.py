"""Builds the ropeway of loop L7 in /Game/Stratum/Greybox: from the roof of `stacks` over the shoulder of the mountain and the mist down to the last roof of `dawn`. Safe to run again.
Needs build_kit.py, build_kit_things.py and build_kit_stacks.py. Units are cm.

Three places build a part of it, so where it goes and what both ends have in common is in here as well: place_stacks.py makes the upper station, place_dawn.py the lower one with
its hut, place_mist.py everything in between and the cars. The frame of the line: u along it from the roof of `stacks`, v to its right, heights above the origin of `stacks` and `mist`.

Two people lived at its ends. One sent plants down, the other one filled baskets and sent them up. They met in the middle, on the mast. Then the power went, with a load in both cars.

SM_Cable_Line         both ropes the cars hang on, and between them two slack ones that sink through. In the frame of the line, origin at u = 0, height 0
SM_Cable_Head         top of a mast with an arm and a shoe to each side. Origin where the ropes lie on it, +X along the line
SM_Cable_Saddle       the same for the mast on the mountain: the ropes bend over rollers, slowly enough for whoever hangs on them. Origin at u = MAST, height of the floor of the cars there
SM_Cable_Car          open car with its arm and the wheel on the rope. Origin in the middle of the floor, +X along the line, open in the middle of +Y. The arm keeps to -Y, so that it passes the rollers
SM_Cable_Floor_A/B    its planks, with what is in the two cars: a full basket, a box with earth
SM_Cable_Cloth        lies over that basket, SM_Cable_Plant grows in that box. Origin as the car
SM_Cable_Car_Glow     lamp below its frame
SM_Cable_Basket       an empty one, 42 high
SM_Cable_Box          a box with earth, 34 high, and SM_Cable_Dry what is left of a plant in it. Origin on the floor
SM_Cable_Signal       lamp on a post with a lens towards +X, and SM_Cable_Signal_Glow its light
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
import strata
importlib.reload(kit_lib)       # an open editor would keep the old version
importlib.reload(strata)
from kit_lib import Shape, existing, material, report, static_mesh

# --- Where it goes ----------------------------------------------------------------------------------------------------------

UPPER = (18987.0, -159.0, 5400.0)       # in `stacks`: here the middle of the line leaves the roof. It just passes a wall 480 to the right of it, 130 m further on
LOWER = (11881.0, 3007.0, 3500.0)       # and in `dawn`: here it comes to the roof
ROOFS = {'stacks': ((-1, 0, -18900.0), (0, 1, -150.0)), 'dawn': ((1, 0, 12000.0), (0, 1, 2900.0))}     # the two edges there: x * a + y * b <= c
FLOOR = 30.0                            # of the platforms above their roofs, and of the cars at the stops
STOP = 260.0                            # middle of a car at its stop, from the edge
MAST = 13350.0                          # u of the mast on the shoulder of the mountain, beside its last cells. They end at 4801, it stands on the ones in front of them
MAST_FOOT = 4202.0
MAST_Z = 5215.0                         # the cars pass it at this height
SAG = (90.0, 620.0)                     # of the ropes before and behind it
SOFT = 760.0                            # so far before and behind the mast the way bends, in 2.5 s
SADDLE, ROLLERS = 620.0, 18             # half as long as what bends the ropes there, and between how many parts of it lie the rollers

SIDE = 300.0                            # the cars go at v = -SIDE and SIDE
CAR = (360, 250)                        # along the way and across
HANG = 430.0                            # from the floor of a car up to its rope
ROPE = 4.5                              # half as thick
OPEN = 65.0                             # half of its opening
PIER = 167.0                            # half of the platform between the cars. 8 to the cars
PIER_FROM, PIER_TO = -390.0, 440.0
HEAD = -190.0                           # the mast of a station

SPEED = 600.0
RAMP = 8.0                              # s to get to that speed and to stop again: 75 cm/s2
# u from, to, speed. Over the shoulder the cells come close: nothing big beside a rider may move more than about 25 degrees of the view per second. Everywhere else it is 12 m away or more
SLOW = ((300.0, 700.0, 140.0), (700.0, 1000.0, 230.0), (10700.0, 12000.0, 380.0), (12000.0, 12700.0, 200.0), (12700.0, 13400.0, 90.0), (12900.0, 13180.0, 45.0),
        (13400.0, 14500.0, 180.0), (14500.0, 17000.0, 300.0))      # so that nothing near passes faster than 25 degrees per second, and the cars pass each other slowly
LEAVES = 8.5                            # s from the control until the cars go, so there is time to step in

# Two cars, one hangs at each end. Car 1 begins at the upper one. Every part of them is a line of its own, because they have different materials
LINES = tuple(f'Cable_{part}_{n}' for n in (1, 2) for part in ('Car', 'Floor', 'Load'))

A, B = strata.to_map('stacks', *UPPER), strata.to_map('dawn', *LOWER)
LENGTH = math.hypot(B[0] - A[0], B[1] - A[1])
ALONG = ((B[0] - A[0]) / LENGTH, (B[1] - A[1]) / LENGTH)
BASE = 100.0 * strata.PLACES['stacks']['at'][2]


def to_own(place, x, y, z):
    """A point of the map in the coordinates of a place."""
    q = strata.PLACES[place]
    a = math.radians(-q['yaw'])
    c, s = round(math.cos(a), 12), round(math.sin(a), 12)
    x, y = x - 100.0 * q['at'][0], y - 100.0 * q['at'][1]
    return x * c - y * s, x * s + y * c, z - 100.0 * q['at'][2]


def on_line(place, u, v=0.0, z=0.0):
    """A point of the line in the coordinates of a place."""
    return to_own(place, A[0] + ALONG[0] * u - ALONG[1] * v, A[1] + ALONG[1] * u + ALONG[0] * v, BASE + z)


def yaw_in(place):
    """Direction of the line, away from `stacks`."""
    return math.degrees(math.atan2(ALONG[1], ALONG[0])) - strata.PLACES[place]['yaw']


TOP_Z, LOW_Z = UPPER[2] + FLOOR, LOWER[2] + FLOOR + 100.0 * (strata.PLACES['dawn']['at'][2] - strata.PLACES['stacks']['at'][2])


def bent(u):
    """The two bows of the rope, with a corner at the mast. Straight on behind the stops."""
    for a, b, za, zb, sag in ((STOP, MAST, TOP_Z, MAST_Z, SAG[0]), (MAST, LENGTH - STOP, MAST_Z, LOW_Z, SAG[1])):
        if u <= b or b > MAST:
            t = (u - a) / (b - a)
            out = min(t, 0.0) + max(t - 1.0, 0.0)
            t = min(max(t, 0.0), 1.0)
            slope = zb - za - 4 * sag * (1 - 2 * t)
            return za + (zb - za) * t - 4 * sag * t * (1 - t) + slope * out


def floor(u):
    """Height of the floor of a car. The corner is spread over a longer way, so that nobody feels it."""
    n = 40
    if abs(u - MAST) > 2 * SOFT:
        return bent(u)
    wide = SOFT * min(1.0, 2.0 - abs(u - MAST) / SOFT)
    return sum(bent(u + wide * ((q + 0.5) * 2 / n - 1)) for q in range(n)) / n


def way():
    """Points (u, height) a car goes through, from the upper stop to the lower one."""
    a, b = STOP, LENGTH - STOP
    us = {a, b}
    n = round((b - a) / 1000)
    us.update(a + (b - a) * i / n for i in range(n + 1) if abs(a + (b - a) * i / n - MAST) > 2 * SOFT + 300)
    us.update(MAST + 2 * SOFT * i / 14 for i in range(-14, 15))
    return [(u, floor(u)) for u in sorted(us)]


def way_long():
    q = way()
    return sum(math.dist(a, b) for a, b in zip(q, q[1:]))


def along_way(u):
    """How far a car has come at u."""
    q = way()
    last = max(i for i, point in enumerate(q) if point[0] <= u)
    return sum(math.dist(c, d) for c, d in zip(q[:last + 1], q[1:last + 1])) + math.dist(q[last], (u, floor(u)))


def rollers(turned=False):
    """Where the wheel of a car runs over a roller at the mast, as distances along its closed way. `turned` as in slow_parts()."""
    far, there = way_long(), [along_way(MAST - SADDLE + 2 * SADDLE * i / ROLLERS) for i in range(1, ROLLERS)]
    there = sorted(far - x for x in there) if turned else there
    return there + [2 * far - x for x in reversed(there)]


def slow_parts(turned=False):
    """SLOW as distances along the closed way of a car, there and back again. `turned`: it begins at the lower stop."""
    q, far, parts = way(), way_long(), []
    for a, b, speed in SLOW:
        ends = []
        for u in (a, b):
            last = max(i for i, point in enumerate(q) if point[0] <= u)
            ends.append(sum(math.dist(c, d) for c, d in zip(q[:last + 1], q[1:last + 1])) + math.dist(q[last], (u, floor(u))))
        a, b = (far - ends[1], far - ends[0]) if turned else ends
        parts += [(a, b, speed), (2 * far - b, 2 * far - a, speed)]
    return parts


def slack(u):
    """The ropes in the middle: from mast to mast, they sink much deeper."""
    a, b, sag = (HEAD, MAST, 460.0) if u < MAST else (MAST, LENGTH - HEAD, 1500.0)
    t = (u - a) / (b - a)
    return floor(a) + HANG + (floor(b) - floor(a)) * t - 4 * sag * t * (1 - t)


# --- What both stations have in common ------------------------------------------------------------------------------------------


class Station:
    """`o`: out of the roof along the line, `w`: to the right of whoever looks out, `h`: above the roof."""

    def __init__(self, p):
        self.p, self.upper = p, p.place == 'stacks'
        self.yaw = yaw_in(p.place) + (0 if self.upper else 180)
        self.roof = (UPPER if self.upper else LOWER)[2]

    def at(self, o, w=0.0, h=0.0):
        x, y, _ = on_line(self.p.place, o if self.upper else LENGTH - o, w if self.upper else -w)
        return x, y, self.roof + h

    def edge(self, w):
        """How far the roof reaches there."""
        (x0, y0, _), (x1, y1, _) = self.at(0, w), self.at(1, w)
        return min((c - a * x0 - b * y0) / (a * (x1 - x0) + b * (y1 - y0)) for a, b, c in ROOFS[self.p.place])

    def block(self, group, o0, o1, w0, w1, h0, h1, collide=True):
        x, y, z = self.at((o0 + o1) / 2, (w0 + w1) / 2, h1)
        self.p.turned(group, x, y, z, o1 - o0, w1 - w0, h1 - h0, self.yaw, collide=collide)

    def bar(self, group, a, b, wide, high=None):
        """Between two points (o, w, h)."""
        beam(self.p, group, self.at(*a), self.at(*b), wide, high)

    def rope(self, a, b, thick=ROPE / 6):
        rope(self.p, 'Cable/Ropes', self.at(*a), self.at(*b), thick)

    def rail(self, a, b):
        self.p.rail('Cable/Rail', *self.at(*a)[:2], *self.at(*b)[:2], self.roof + FLOOR, post=130)

    def build(self, stone):
        """`stone`: group of the massive parts. Returns where the control sits on the mast, and its direction."""
        p = self.p
        for i, (a, b) in enumerate(((PIER_FROM, -140), (-140, 50), (50, 245), (245, PIER_TO))):
            self.block(stone, a, b - 1.5, -PIER, PIER, FLOOR - 20, FLOOR - 0.6 * (i % 2))
        self.block(stone, PIER_FROM - 38, PIER_FROM - 1, -PIER + 14, PIER - 14, -1, FLOOR / 2)
        for w in (-1, 1):
            low = self.edge(w * 112)
            self.block('Cable/Beams', low - 90, PIER_TO - 4, w * 112 - 14, w * 112 + 14, FLOOR - 58, FLOOR - 19.5, False)
            self.bar('Cable/Beams', (low - 12, w * 112, -330), (335, w * 112, FLOOR - 50), 22, 26)
            self.block('Cable/Beams', low - 26, low + 14, w * 112 - 24, w * 112 + 24, -380, -290, False)
            start = self.edge(w * (PIER - 7)) - 30
            self.rail((start, w * (PIER - 7)), (STOP - OPEN - 4, w * (PIER - 7)))
            self.rail((STOP + OPEN + 4, w * (PIER - 7)), (PIER_TO - 6, w * (PIER - 7)))
        self.rail((PIER_TO - 6, -PIER + 8), (PIER_TO - 6, PIER - 8))
        for o in (105, 215, 325, 425):
            self.block('Cable/Beams', o - 7, o + 7, -PIER + 4, PIER - 4, FLOOR - 38, FLOOR - 19, False)
        # The mast. Behind it the ropes go down to two blocks on the roof, one on each side of whoever comes
        x, y, z = self.at(HEAD, 0, self.high)
        p.add('Cable/Mast', 'SM_Cable_Head', x, y, z, yaw=self.yaw)
        self.block('Cable/Mast', HEAD - 24, HEAD + 24, -24, 24, FLOOR - 1, self.high - 118)
        self.block('Cable/Mast', HEAD - 36, HEAD + 36, -36, 36, FLOOR - 2, FLOOR + 12)
        for side in (-1, 1):
            o, w = ANCHOR[0], side * ANCHOR[1]
            assert max(o + 35 - self.edge(w - 35), o + 35 - self.edge(w + 35)) < 0, 'an anchor hangs in the air'
            self.rope((HEAD, side * SIDE, self.high), (o, w, 52))
            self.block(stone, o - 35, o + 35, w - 35, w + 35, -1, 56)
            self.block('Cable/Mast', o - 12, o + 12, w - 20, w + 20, 54, 66, False)
        # Somebody sat here and looked out for the lamp at the other end
        x, y, z = self.at(PIER_TO - 78, -34, FLOOR)
        p.add('Cable/Things', 'SM_Chair_Wood', x, y, z, yaw=self.yaw + (9 if self.upper else -14), collide=True)
        self.signal(*SIGNAL)
        return (*self.at(HEAD - 24, 0, FLOOR + 125), self.yaw + 180)

    def signal(self, o, w, h):
        x, y, z = self.at(o, w, h)
        self.p.add('Cable/Things', 'SM_Cable_Signal', x, y, z, yaw=self.yaw, collide=True)

    @property
    def high(self):
        """Of the ropes at the mast, above the roof"""
        return floor(HEAD if self.upper else LENGTH - HEAD) + HANG - (TOP_Z if self.upper else LOW_Z) + FLOOR

    def lens(self):
        """The lamp of the signal, for light_row(fix=None, length=396, high=0.94), which puts it 8 cm further out"""
        return (*self.at(SIGNAL[0] + SIGNAL_LENS[0] - 8, SIGNAL[1], SIGNAL[2] + SIGNAL_LENS[1]), self.yaw)

    def strip(self):
        """Where a strip of light hangs below the arm of the mast, over the way to a car"""
        return (*self.at(HEAD, 243, self.high - 46 - 11), self.yaw)


ANCHOR = (-432.0, 212.0)                # o and w of the blocks that hold the ropes
SIGNAL = (PIER_TO - 34, 66, FLOOR)      # where its lamp stands


def beam(p, group, a, b, wide, high=None, collide=False):
    """A bar between two points, in pieces, because the mist is worked out per vertex."""
    far = math.dist(a, b)
    n = max(1, math.ceil(far / 900))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        m = [a[k] + (b[k] - a[k]) * (q + 0.5) / n for k in range(3)]
        p.add(group, 'SM_Block', *m, yaw=yaw, pitch=pitch, scale=(far / n / 100, wide / 100, (high or wide) / 100), collide=collide)


def rope(p, group, a, b, thick):
    far = math.dist(a, b)
    n = max(1, math.ceil(far / 1200))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for q in range(n):
        p.add(group, 'SM_Cable', *(a[k] + (b[k] - a[k]) * q / n for k in range(3)), yaw=yaw, pitch=pitch, scale=(far / n / 1000, thick, thick))


# --- Ropes and masts --------------------------------------------------------------------------------------------------------------


def line():
    s = Shape()
    us = sorted({HEAD, *(u for u, _ in way()), *(HEAD + (MAST - HEAD) * i / 16 for i in range(17)), LENGTH - HEAD})
    for v in (-SIDE, SIDE):
        s.path([(u, v, floor(u) + HANG) for u in us], ROPE, 8, size=60)
    us = [HEAD + (MAST - HEAD) * i / 18 for i in range(18)] + [MAST + (LENGTH - HEAD - MAST) * i / 34 for i in range(35)]
    for v in (-24, 24):
        s.path([(u, v, slack(u)) for u in us], 3.4, 6, size=30)
    return s


def head():
    """The arm lies below the rope and comes from the inside, the arm of the car passes outside of it."""
    s = Shape()
    s.box(0, 0, -34, 30, 2 * SIDE + 8, 24, bevel=2)
    s.box(0, 0, -62, 44, 44, 116, bevel=3)
    for y in (-1, 1):
        s.box(0, y * 96, -82, 18, 190, 16, roll=y * -29, size=18)
        for i in range(5):                                              # the shoe
            x = -32 + 16 * i
            s.box(x, y * (SIDE - 1), -ROPE - 9.5 - (x / 15) ** 2, 16.6, 15, 15, pitch=-x * 0.45, size=14)
        s.box(0, y * (SIDE - 13), -8, 56, 5, 26, size=10)
        s.tube(0, y * 24, 3, 10, 7, 12, roll=90, size=12)               # wheels for the two in the middle
    s.box(0, 0, 0, 22, 62, 9, size=12)
    return s


def saddle():
    s = Shape()
    rope_at = lambda x: floor(MAST + x) + HANG - MAST_Z
    n = ROLLERS
    xs = [-SADDLE + 2 * SADDLE * i / n for i in range(n + 1)]
    for y in (-1, 1):
        for a, b in zip(xs, xs[1:]):
            m, up = (a + b) / 2, math.degrees(math.atan2(rope_at(b) - rope_at(a), b - a))
            long = math.hypot(b - a, rope_at(b) - rope_at(a)) + 1.5
            s.box(m, y * (SIDE - 1), (rope_at(a) + rope_at(b)) / 2 - ROPE - 20, long, 9, 16, pitch=up, size=16)
        for x in xs[1:-1]:
            s.tube(x, y * SIDE, rope_at(x) - ROPE - 5.5, 5.5, 7, 10, roll=90, size=9)
        for x in (-520, 0, 520):                                        # arms to the mast, and what they lean on
            z = rope_at(x) - ROPE - 36
            s.box(x, y * SIDE / 2, z, 15, SIDE + 6, 16, bevel=1.5)
            if x:
                s.box(x, y * 70, z - 42, 9, 160, 9, roll=y * -30, size=9)
    for x0, x1 in ((-520, 0), (0, 520)):                                # the back that carries them
        a, b = rope_at(x0) - ROPE - 54, rope_at(x1) - ROPE - 54
        s.box((x0 + x1) / 2, 0, (a + b) / 2, math.hypot(x1 - x0, b - a) + 8, 26, 24, pitch=math.degrees(math.atan2(b - a, x1 - x0)), size=24)
        foot = rope_at(0) - 330
        end = x0 or x1
        top = rope_at(end) - ROPE - 66
        s.box(end / 2, 0, (foot + top) / 2, math.hypot(end, top - foot), 14, 14, pitch=math.degrees(math.atan2(top - foot, end)) if end > 0 else -math.degrees(math.atan2(top - foot, -end)), size=16)
    for y in (-1, 1):
        s.tube(0, y * 24, rope_at(0) + 3, 12, 7, 12, roll=90, size=12)
    s.box(0, 0, rope_at(0) - 26, 30, 62, 46, size=24)
    return s


# --- The cars -----------------------------------------------------------------------------------------------------------------------


LOAD = (122.0, -84.0)                   # where something stands in them
ROOF = 250.0


def car():
    s, c = Shape(), Shape()
    hx, hy = CAR[0] / 2, CAR[1] / 2
    s.box(0, 0, -15, CAR[0], CAR[1], 18, bevel=2)
    for x in (-hx + 4, hx - 4):
        for y in (-hy + 4, hy - 4):
            s.box(x, y, ROOF / 2 - 6, 7, 7, ROOF, bevel=1)
        s.box(x, 0, ROOF, 8, CAR[1], 10, bevel=1)
        for z, t in ((110, 6), (62, 4), (34, 4)):
            s.box(x, 0, z, t, CAR[1] - 10, t, size=t + 2, bevel=0.8 if z > 100 else 0)
        s.box(x, 0, 8, 4, CAR[1] - 10, 18, size=14)
        for y in (-42, 42):
            s.box(x, y, 56, 4.5, 4.5, 112, size=6)
        c.box(x, 0, 60, 9, CAR[1], 132)
    for y in (-hy + 4, hy - 4):
        s.box(0, y, ROOF, CAR[0], 8, 10, bevel=1)
    for x0, x1, y in ((-hx + 4, hx - 4, -hy + 4), (-hx + 4, -OPEN, hy - 4), (OPEN, hx - 4, hy - 4)):
        for z, t in ((110, 6), (62, 4), (34, 4)):
            s.box((x0 + x1) / 2, y, z, x1 - x0, t, t, size=t + 2, bevel=0.8 if z > 100 else 0)
        s.box((x0 + x1) / 2, y, 8, x1 - x0, 4, 18, size=14)
        for x in ((-60, 60) if y < 0 else (x0, x1)):
            if abs(x) < hx - 10:
                s.box(x, y, 56, 5.5, 5.5, 114, size=7)
        c.box((x0 + x1) / 2, y, 60, x1 - x0, 9, 132)
    c.box(0, 0, -13, CAR[0], CAR[1], 26)
    # Four rods from its corners to one point, and from there past the rope to the wheel on it
    out, top = -17.0, 352.0
    for x in (-1, 1):
        for y in (-1, 1):
            s.path([(x * (hx - 4), y * (hy - 4), ROOF + 3), (x * 11, y * 5 - 8, top - 6)], 2.4, 8, size=6)
    s.box(0, -8, top - 4, 34, 24, 16, bevel=2, size=16)
    s.box(0, out - 2, (top + HANG + 40) / 2, 20, 5, HANG + 40 - top + 12, bevel=1, size=20)
    s.box(0, out - 5, (top + HANG) / 2 + 6, 8, 6, HANG - top + 30, size=8)
    s.tube(0, 0, HANG + ROPE + 19, 18, 6, 20, roll=90, size=30)
    for y in (-4.5, 4.5):
        s.tube(0, y, HANG + ROPE + 19, 22, 2, 20, roll=90, size=30)
    s.tube(0, out / 2, HANG + ROPE + 19, 4.5, 34, 10, roll=90, size=9)
    # The lamp hangs from two beams
    for x in (-30, 30):
        s.box(x, 0, ROOF + 2, 5, CAR[1] - 8, 5, size=6)
    s.box(0, 0, ROOF - 3, 74, 15, 4, size=14)
    return s, c


def car_glow():
    return Shape().box(0, 0, ROOF - 9, 64, 9, 7.5, bevel=1.5, size=30)


def basket(s, x, y, z, yaw=0.0, r=25.0, high=36.0, low=0.0):
    """Woven, wider at its top, two handles."""
    n = 14
    wide = lambda h: r * (0.80 + 0.20 * (h / high) ** 0.7)
    s.lathe(x, y, z, [(0.1, 2.0), (wide(0) - 1.5, 2.0), (wide(0) - 1.0, 0.4), (wide(0), 0.4), (wide(high * 0.5), high * 0.5), (wide(high), high - 1), (wide(high) - 1.6, high - 1), (wide(high * 0.5) - 1.8, high * 0.5), (wide(0) - 1.9, 3.2), (0.1, 3.2)], n, size=30)
    for i in range(7):
        h = 2.5 + (high - 3) * i / 6
        w = wide(h) + 0.4
        s.path([(x + w * math.cos(math.tau * j / n), y + w * math.sin(math.tau * j / n), z + h + 0.5 * (j % 2)) for j in range(n + 1)], 1.35 if i < 6 else 2.1, 5, size=2.6 if i < 6 else 4)
    for j in range(n):
        t = math.tau * (j + 0.5) / n
        s.path([(x + (wide(h) + 1.2) * math.cos(t), y + (wide(h) + 1.2) * math.sin(t), z + h) for h in (1.5, high * 0.5, high)], 0.9, 4, size=1.8)
    a = math.radians(yaw)
    for side in (-1, 1):
        s.path([(x + side * (wide(high) + 0.5 + 2.5 * k) * math.cos(a) - q * math.sin(a), y + side * (wide(high) + 0.5 + 2.5 * k) * math.sin(a) + q * math.cos(a), z + high - 1 + 7 * k)
                for q, k in ((-9, 0), (-7, 0.8), (0, 1.0), (7, 0.8), (9, 0))], 1.3, 6, size=3)
    return s


def box(s, x, y, z, yaw=0.0):
    """Of boards, with earth in it. 62 x 40 x 34"""
    a = math.radians(yaw)
    at = lambda dx, dy: (x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))
    for side in (-1, 1):
        for i in range(3):
            s.box(*at(0, side * 18.6), z + 7.2 + 10.8 * i, 62 - 0.8 * (i % 2), 2.2, 10.2, yaw=yaw, size=12)
            s.box(*at(side * 29.6, 0), z + 7.2 + 10.8 * i, 2.2, 34.8, 10.0, yaw=yaw, size=12)
        for t in (-1, 1):
            s.box(*at(side * 27, t * 16), z + 17, 3.4, 3.4, 32, yaw=yaw, size=5)
        s.box(*at(side * 22, 0), z + 1.2, 6, 38, 2.4, yaw=yaw, size=6)
    s.box(*at(0, 0), z + 14, 57, 34.6, 26, yaw=yaw, size=26)
    return s


def planks():
    s, c = Shape(), Shape()
    hx, hy = CAR[0] / 2, CAR[1] / 2
    n = 18
    w = CAR[0] / n
    for i in range(n):
        s.box(-hx + w * (i + 0.5), 0, -3, w - 2.0, CAR[1] - 18, 6, bevel=0.6)
    c.box(LOAD[0], LOAD[1], 20, 62, 46, 40)
    return s, c


def floor_a():
    s, c = planks()
    return basket(s, *LOAD, 0, 30), c


def floor_b():
    s, c = planks()
    return box(s, *LOAD, 0, 4), c


def cloth():
    """Somebody covered it, and pushed the ends in under the handles."""
    def point(u, v):
        x, y = 66 * (u - 0.5), 62 * (v - 0.5)
        r = math.hypot(x, y)
        z = 38.5 + 4.5 * math.cos(min(r / 24, 1.5)) + 0.9 * math.sin(x * 0.31 + 1) * math.sin(y * 0.27) - 1.5 * max(0.0, r - 25.5)
        pull = 1.0 if r < 26 else (26 + 0.30 * (r - 26)) / r
        return LOAD[0] + x * pull, LOAD[1] + y * pull, z
    return Shape().sheet(18, 18, point, size=40)


def blade(s, points, wide, size=6.0):
    """A leaf with two faces along some points."""
    def build(m, error):
        q = points if error < 1.5 else [points[0], points[len(points) // 2], points[-1]]
        for face in (1, -1):
            vertices, normals, triangles = [], [], []
            for i, c in enumerate(q):
                t = i / (len(q) - 1)
                d = kit_lib.unit(kit_lib.sub(q[min(i + 1, len(q) - 1)], q[max(i - 1, 0)]))
                side = kit_lib.unit((-d[1], d[0], 0.0)) if abs(d[2]) < 0.99 else (0.0, 1.0, 0.0)
                n = kit_lib.cross(d, side)
                w = wide * (0.12 + 0.88 * math.sin(math.pi * min(0.12 + 0.88 * t, 1.0)))
                for e in (-1, 1):
                    vertices.append(tuple(c[k] + side[k] * e * w / 2 for k in range(3)))
                    normals.append(tuple(face * v for v in n))
                if i:
                    a = 2 * i - 2
                    triangles += [(a, a + 1, a + 3), (a, a + 3, a + 2)] if face > 0 else [(a, a + 3, a + 1), (a, a + 2, a + 3)]
            kit_lib.append_buffers(m, vertices, normals, triangles)
    s.parts.append((size, build))
    return s


def plant():
    """What was meant for somebody. In the box of the car, it grew on without anybody."""
    s, r = Shape(), random.Random(11)
    x0, y0, z0 = LOAD[0], LOAD[1], 27.0
    for i in range(30):
        a, long = r.uniform(0, math.tau), r.uniform(26, 64)
        x, y = x0 + r.uniform(-24, 24), y0 + r.uniform(-12, 12)
        out = r.uniform(0.18, 0.62)
        q = []
        for k in range(6):
            t = k / 5
            q.append((x + math.cos(a) * long * out * t ** 1.3, y + math.sin(a) * long * out * t ** 1.3, z0 + long * (1.12 * t - 0.62 * out * t * t)))
        blade(s, q, r.uniform(3.6, 6.8), size=5)
    for i in range(3):                                      # two or three that flower
        a = r.uniform(0, math.tau)
        x, y, top = x0 + r.uniform(-16, 16), y0 + r.uniform(-8, 8), z0 + r.uniform(60, 82)
        s.path([(x, y, z0), (x + 3 * math.cos(a), y + 3 * math.sin(a), (z0 + top) / 2), (x + 8 * math.cos(a), y + 8 * math.sin(a), top)], 0.45, 4, size=3)
        for k in range(6):
            t = math.tau * k / 6
            c = (x + 8 * math.cos(a), y + 8 * math.sin(a), top)
            blade(s, [c, (c[0] + 3.4 * math.cos(t), c[1] + 3.4 * math.sin(t), c[2] + 1.8), (c[0] + 6.2 * math.cos(t), c[1] + 6.2 * math.sin(t), c[2] + 0.6)], 3.4, size=5)
    return s


def dry():
    """Bent stalks and a few leaves that are left"""
    s, r = Shape(), random.Random(5)
    for i in range(13):
        x, y, a, tall = r.uniform(-24, 24), r.uniform(-12, 12), r.uniform(0, math.tau), r.uniform(9, 30)
        out = r.uniform(3, 15)
        end = (x + out * math.cos(a), y + out * math.sin(a), 27 + tall * r.uniform(0.35, 0.9))
        s.path([(x, y, 26), (x + 0.35 * out * math.cos(a), y + 0.35 * out * math.sin(a), 27 + tall), end], 0.5, 4, size=2.4)
        if i % 3 == 0:
            blade(s, [end, (end[0] + 3 * math.cos(a), end[1] + 3 * math.sin(a), end[2] - 3), (end[0] + 3.5 * math.cos(a + 1), end[1] + 3.5 * math.sin(a + 1), end[2] - 8)], 3.0, size=4)
    return s


def signal():
    s, c = Shape(), Shape()
    s.box(0, 0, 2, 34, 34, 4, bevel=1).box(0, 0, 58, 6, 6, 112, bevel=0.8)
    s.box(-3, 0, 131, 24, 27, 34, bevel=1.5).box(-3, 0, 151, 16, 16, 7, size=12).box(-3, 0, 157, 24, 24, 3, size=16)
    s.tube(11, 0, 131, 11.5, 7, 16, pitch=90, size=14)
    s.path([(-3, -9, 158), (-3, -8, 168), (-3, 0, 171), (-3, 8, 168), (-3, 9, 158)], 0.8, 6, size=4)
    s.box(12, 15.5, 131, 2, 2, 26, size=4).box(18.6, 23.5, 131, 1.6, 18, 22, yaw=-38, size=16)               # its shutter, open
    for z in (122, 140):                                                                                # and its hinges
        s.box(11, 14.5, z, 5, 5, 4, size=4).box(14.8, 18.6, z, 2.6, 10, 3, yaw=-38, size=4)
    c.box(0, 0, 78, 26, 26, 156)
    return s, c


def signal_glow():
    """Its middle is the lens. A row of lights stretches it by 1.12 along X."""
    return Shape().tube(0, 0, 0, 9.6, 3, 16, pitch=90, size=40)


SIGNAL_LENS = (15.5, 131.0)             # out and up from the foot of its post


# --- Build ------------------------------------------------------------------------------------------------------------------------------

if __name__ != 'build_kit_cable':       # the places only want the sizes
    metal, wood, cables = (existing(n) for n in ('M_Metal', 'M_Wood', 'M_Cable'))
    meshes = {}

    def add(name, shape, mat=metal, **more):
        shape, hull = shape if isinstance(shape, tuple) else (shape, None)
        meshes[name] = static_mesh(name, shape, mat, hull, **more)

    add('SM_Cable_Line', line(), cables, lod_scale=0.35)
    add('SM_Cable_Head', head(), lod_scale=1.4)
    add('SM_Cable_Saddle', saddle(), lod_scale=1.0)
    add('SM_Cable_Car', car(), lod_scale=1.4, thin=4.0)
    add('SM_Cable_Floor_A', floor_a(), wood, lod_scale=1.2)
    add('SM_Cable_Floor_B', floor_b(), wood, lod_scale=1.2)
    add('SM_Cable_Car_Glow', car_glow(), existing('M_Light_Warm'), lods=False)
    add('SM_Cable_Cloth', cloth(), material('M_Cable_Cloth', (0.245, 0.063, 0.040), 0.95, texture='Weave', tile=40.0), lod_scale=1.2)
    add('SM_Cable_Plant', plant(), existing('M_Stacks_Leaves'), lod_scale=1.2)
    add('SM_Cable_Basket', (basket(Shape(), 0, 0, 0), Shape().box(0, 0, 18, 46, 46, 36)), wood, lod_scale=1.2)
    add('SM_Cable_Box', (box(Shape(), 0, 0, 0), Shape().box(0, 0, 17, 62, 40, 34)), wood, lod_scale=1.2)
    add('SM_Cable_Dry', dry(), material('M_Cable_Dry', (0.150, 0.110, 0.055), 0.95), lod_scale=1.2)
    add('SM_Cable_Signal', signal(), lod_scale=1.2)
    add('SM_Cable_Signal_Glow', signal_glow(), existing('M_Light_Warm'), lods=False)
    RESULT = {**report(meshes), 'length': round(LENGTH), 'way': round(way_long())}
