"""Meshes of the giant platform that crosses the mist at the upper station, and of the outpost at its other end. Units are cm. Safe to run again.
Run build_kit.py and build_kit_maglev.py first. build_ferry.py places them.

Close to the player normal materials, everything far away in the unlit material of the mist hall (M_Maglev_Far), so it fades like the towers.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_maglev as maglev
importlib.reload(maglev)        # an open editor would keep the old version
from kit_lib import existing, report, static_mesh

Boxes, Painted = maglev.Boxes, maglev.Painted

HALF_X, HALF_Y = 700, 1200      # of the platform. Its origin is in the middle, on the floor
OPEN = 200                      # half of the gap in the railings at both ends
GIRDER_X = 450                  # the two girders it runs on, from the middle
GIRDER_TOP = -330
OUT_X, OUT_Y = 900, 1700        # outpost: half its width and its depth. Its origin is in the middle of the edge where the platform arrives
HUT = (380, 880, 620, 1240, 285)        # x0, x1, y0, y1, height
FERRY_RAILS = [(-690, -1190, -OPEN, -1190), (OPEN, -1190, 690, -1190), (-690, 1190, -OPEN, 1190), (OPEN, 1190, 690, 1190), (-690, -1190, -690, 1190), (690, -1190, 690, 1190)]
OUT_RAILS = [(-890, 10, -OPEN, 10), (OPEN, 10, 890, 10), (-890, 10, -890, 1690), (890, 10, 890, 1690), (-890, 1690, 890, 1690)]


def stacks():
    """What it carries: plates and blocks for a building site somewhere in the mist. Too high to climb."""
    r = random.Random(21)
    found = []
    for x0, y0, wide, long, count, thick in ((-640, -900, 260, 420, 9, 17), (-640, -380, 230, 300, 4, 44), (-640, 40, 280, 520, 13, 12), (-630, 660, 200, 330, 3, 62),
                                             (420, -760, 210, 380, 7, 24), (440, 300, 190, 460, 5, 34)):
        z = 0.0
        for i in range(count):
            found.append((x0 + r.uniform(0, 26), y0 + r.uniform(0, 30), wide - r.uniform(0, 24), long - r.uniform(0, 50), z + 1.5, z + thick))
            z += thick + 1.5
    return found


def ferry():
    s, r = Boxes(), random.Random(5)
    for i in range(4):                                                                          # floor plates, not all of one height
        for j in range(6):
            x, y = -HALF_X + 350 * i, -HALF_Y + 400 * j
            s.span(x + 1.5, x + 348.5, y + 1.5, y + 398.5, -9, -r.choice((0.0, 0.0, 0.4, 0.9)))
    s.span(-HALF_X, HALF_X, -HALF_Y, HALF_Y, -34, -9.5)
    for x in (-GIRDER_X, GIRDER_X, 0):
        s.span(x - 30, x + 30, -HALF_Y + 20, HALF_Y - 20, -150, -33)
    for y in range(-1100, 1200, 440):
        s.span(-HALF_X + 25, HALF_X - 25, y - 16, y + 16, -112, -33.5)
    for x in (-GIRDER_X, GIRDER_X):                                                             # what runs on the girders
        for y in (-820, 820):
            s.span(x - 62, x + 62, y - 210, y + 210, -262, -149, bevel=4)
            s.span(x - 104, x - 84, y - 180, y + 180, -400, -170).span(x + 84, x + 104, y - 180, y + 180, -400, -170)
            for k in (-130, 0, 130):
                s.tube(x, y + k, GIRDER_TOP + 47, 46, 90, 16, pitch=90)
    for y in (-760, 760):                                                                       # two portals and the beams between them
        for x in (-655, 655):
            s.span(x - 22, x + 22, y - 22, y + 22, -1, 640, bevel=2)
            s.box(x - 90 * (1 if x > 0 else -1), y, 560, 14, 14, 250, roll=0, pitch=45 if x > 0 else -45)
        s.span(-680, 680, y - 26, y + 26, 640, 702)
    for x in (-655, 655):
        s.span(x - 18, x + 18, -1150, 1150, 702.5, 750)
    s.span(-640, 640, 236, 300, 750.5, 800)                                                     # hoist, with a load above the plates
    s.span(-540, -400, 200, 336, 800.5, 880)
    for x in (-520, -420):
        s.tube(x, 268, 610, 2.2, 290, 6)
    s.span(-590, -350, 160, 380, 380, 466, bevel=3)
    for x0, y0, wide, long, z0, z1 in stacks():
        s.span(x0, x0 + wide, y0, y0 + long, z0, z1)
    for a in FERRY_RAILS:
        s.rail(*a)
    for x, y in ((-OPEN, -1190), (OPEN, -1190), (-OPEN, 1190), (OPEN, 1190)):                    # posts that can be seen from the other side
        s.span(x - 7, x + 7, y - 7, y + 7, 0, 236)
    for y0, y1, x in ((-1240, -700, -735), (-300, 420, 742), (500, 1050, -748)):                 # added later: catwalks and boxes on its sides
        s.span(min(x, x * 1.12), max(x, x * 1.12), y0, y1, -190, -40)
        s.span(min(x, x * 1.2), max(x, x * 1.2), y0 + 60, y0 + 200, -330, -190.5)
    return s


def ferry_collision():
    s = Boxes().span(-HALF_X, HALF_X, -HALF_Y, HALF_Y, -34, 0)
    maglev.rail_collision(s, *FERRY_RAILS)
    for y in (-760, 760):
        for x in (-655, 655):
            s.span(x - 22, x + 22, y - 22, y + 22, 0, 640)
    piles = {}
    for x0, y0, wide, long, z0, z1 in stacks():
        piles.setdefault((round(x0 / 60), round(y0 / 60)), []).append((x0, y0, x0 + wide, y0 + long, z1))
    for x0, y0, wide, long, count, thick in ((-640, -900, 286, 450, 9, 17), (-640, -380, 256, 330, 4, 44), (-640, 40, 306, 550, 13, 12), (-630, 660, 226, 360, 3, 62),
                                             (420, -760, 236, 410, 7, 24), (440, 300, 216, 490, 5, 34)):
        s.span(x0, x0 + wide, y0, y0 + long, 0, 300)        # nobody has to find out whether one can stand up there
    return s


DOCK, WAY = 908.0, 24000.0              # edge of the balcony plus a small gap, and how far the platform goes
OUT = DOCK + 2 * HALF_Y + WAY + 8       # edge of the outpost
BEACONS = [(750.0 * (1 if i % 2 else -1), 2600 + 3000 * i, -120, 0.25 + 0.045 * i) for i in range(48)]      # x, y from the outpost, z, size: larger with the distance, or the last ones could not be seen


def track():
    """Two girders from below the station into the mist, 1.8 km long, on supports that vanish in the depth."""
    s, r = Painted().brush(0.45), random.Random(9)
    end = 180000
    for x in (-GIRDER_X, GIRDER_X):
        s.span(x - 80, x + 80, -790, end, -560, GIRDER_TOP)
        s.span(x - 125, x + 125, -790, end, -600, -560.5)
    for y in range(1200, end, 2400):
        s.span(-GIRDER_X + 80, GIRDER_X - 80, y - 30, y + 30, -540, -470)
    for i, y in enumerate(range(9000, end, 12000)):
        for x in (-GIRDER_X, GIRDER_X):
            s.span(x - 110, x + 110, y - 130, y + 130, -92000, -600)
        s.span(-820, 820, y - 190, y + 190, -900, -600.5)
        for z in (-2600, -5200, -9000):
            s.span(-GIRDER_X, GIRDER_X, y - 70, y + 70, z - 160, z)
        if r.random() < 0.6:
            side = r.choice((-1, 1))
            s.span(side * 560, side * r.uniform(900, 1700), y - 120, y + 120, -r.uniform(3000, 7000), -1200)
    s.brush(0.2)
    for x, y, z, size in BEACONS:                                                               # what holds the lamps: an arm from the girder, a post and a cap
        side, y, low, high, half = math.copysign(1, x), y + OUT, z - 210 * size, z + 210 * size, 45 * size
        s.span(side * 500, x, y - 14, y + 14, -468, -440)
        if low > -445:
            s.span(x - 9, x + 9, y - 9, y + 9, -441, low + 1)
        s.span(x - 0.6 * half, x + 0.6 * half, y - 0.6 * half, y + 0.6 * half, low, high)       # inside the lamp, all there is to see while it is dark
        s.span(x - half - 8, x + half + 8, y - half - 8, y + half + 8, high - 1, high + 10 + 14 * size)
        s.span(x - half - 8, x + half + 8, y - half - 8, y + half + 8, low - 8 - 8 * size, low + 1)
    s.brush(0.45)
    for i in range(3):                                                                          # hoses below it, all the way
        s.tube(-200 + 190 * i, end / 2, -640 - 30 * i, 26 - 5 * i, end, 8, roll=90)
    return s


def outpost():
    s, r = Boxes(), random.Random(15)
    s.span(-OUT_X, OUT_X, 0, OUT_Y, -60, 0)
    x0, x1, y0, y1, tall = HUT
    for x in (-GIRDER_X, GIRDER_X):                                                             # carried by the girders
        for y in (180, 900, 1500):
            s.span(x - 70, x + 70, y - 90, y + 90, GIRDER_TOP + 0.5, -60)
    # A hut for one person. Open towards the platform's way, a long window looks into the mist
    s.span(x0, x1, y0, y0 + 20, 0, tall).span(x1 - 20, x1, y0 + 20, y1 - 20, 0, tall)
    s.span(x0, x1, y1 - 20, y1, 0, 95).span(x0, x1, y1 - 20, y1, 205, tall).span(x0, x0 + 60, y1 - 20, y1, 95, 205).span(x1 - 60, x1, y1 - 20, y1, 95, 205)
    s.span(x0, x0 + 20, y0 + 20, y0 + 180, 0, tall).span(x0, x0 + 20, y0 + 330, y1 - 20, 0, tall).span(x0, x0 + 20, y0 + 180, y0 + 330, 225, tall)
    s.span(x0 - 30, x1 + 12, y0 - 25, y1 + 25, tall, tall + 28)
    # Desk of the lever. Low, so that the player looks over it at what the lever does
    s.span(-90, 90, 1575, 1640, 0, 72, bevel=3).span(-34, 34, 1602, 1640, 71, 131, bevel=3)
    for _ in range(9):                                                                          # patches on its floor and sides
        w, l = r.uniform(120, 340), r.uniform(120, 300)
        x, y = r.uniform(-OUT_X, OUT_X - w), r.uniform(0, OUT_Y - l)
        s.span(x, x + w, y, y + l, -r.uniform(70, 170), -59)
    return s


def outpost_collision():
    s = Boxes().span(-OUT_X, OUT_X, 0, OUT_Y, -60, 0)
    x0, x1, y0, y1, tall = HUT
    s.span(x0, x1, y0, y0 + 20, 0, tall).span(x1 - 20, x1, y0, y1, 0, tall).span(x0, x1, y1 - 20, y1, 0, tall)
    s.span(x0, x0 + 20, y0, y0 + 180, 0, tall).span(x0, x0 + 20, y0 + 330, y1, 0, tall).span(x0, x0 + 20, y0 + 180, y0 + 330, 225, tall)
    s.span(x0 - 30, x1 + 12, y0 - 25, y1 + 25, tall, tall + 28)
    return s.span(-90, 90, 1575, 1640, 0, 72).span(-34, 34, 1602, 1640, 71, 131)


def outpost_metal():
    s = Boxes()
    for a in OUT_RAILS:
        s.rail(*a)
    for x in (-OPEN, OPEN):
        s.span(x - 7, x + 7, 3, 17, 0, 236)
    # Mast on the hut, so that it can be found from the station
    x0, x1, y0, y1, tall = HUT
    cx, cy, z0, z1 = (x0 + x1) / 2, (y0 + y1) / 2, tall + 28, 2300
    for x in (-70, 70):
        for y in (-70, 70):
            s.span(cx + x - 6, cx + x + 6, cy + y - 6, cy + y + 6, z0, z1)
    for i in range(14):
        z = z0 + 140 * i + 40
        for k in (-70, 70):
            s.span(cx - 64, cx + 64, cy + k - 4, cy + k + 4, z, z + 8).span(cx + k - 4, cx + k + 4, cy - 64, cy + 64, z + 9, z + 17)
            s.box(cx, cy + k, z + 70, 6, 5, 180, pitch=45 if i % 2 else -45)
    s.span(cx - 95, cx + 95, cy - 95, cy + 95, z1, z1 + 14)
    return s


def outpost_far():
    """What hangs below the outpost and stands on it, seen from the station: the lamp on the mast, cables, a crane arm nobody uses."""
    s, r = Painted().brush(0.4), random.Random(27)
    for i in range(12):
        x, y, long = r.uniform(-820, 820), r.uniform(100, 1600), r.uniform(300, 2600)
        w = r.uniform(20, 150)
        s.span(x - w, x + w, y - w * 0.7, y + w * 0.7, -61 - long, -61)
    s.span(-1500, -905, 1180, 1330, -210, -61).span(-1480, -1380, 1200, 1310, -1900, -210.5)
    s.span(-860, -760, 1450, 1550, 1, 1500).span(-2300, -500, 1470, 1530, 1500.5, 1590).span(-2240, -2160, 1470, 1530, 1330, 1500)
    for x in (-2215, -2185):
        s.tube(x, 1500, 330, 4, 2000, 6)
    s.span(-2330, -2070, 1370, 1630, -800, -670)
    s.brush(*Painted.WARM_LIGHT).span(565, 695, 865, 995, 2320, 2500)
    return s


def beacon(warm):
    """One lamp of the line. As large as a door, because it has to be seen over kilometers."""
    return Painted().brush(*(Painted.WARM_LIGHT if warm else Painted.COLD_LIGHT)).box(0, 0, 0, 90 if warm else 400, 90 if warm else 400, 420 if warm else 2600)


FREIGHT_CARS, FREIGHT_LONG = 7, 4160       # cars of the far train and how far it is from one to the next
LINE_END = 420000                          # half the length of its line. Both ends are far behind the last thing that can be seen in the mist


def freight():
    """The far train, 290 m long and 14 m high: one of normal size would be lost in this hall. Along X, origin in its middle
    on the line. The station sees its -Y side."""
    s, r = Painted(), random.Random(31)
    for i in range(FREIGHT_CARS):
        x0 = (i - FREIGHT_CARS / 2) * FREIGHT_LONG + 80
        x1, tall = x0 + FREIGHT_LONG - 160, r.choice((1150, 1300, 1300, 1420))
        s.brush(r.uniform(0.24, 0.34)).span(x0, x1, -600, 600, 60, tall)
        s.brush(0.18).span(x0 + 150, x1 - 150, -520, 520, -140, 59).span(x0 - 170, x0 + 10, -330, 330, 200, 900)
        for _ in range(5):                                                                      # ducts and boxes on the roof and the side
            w, x = r.uniform(180, 700), r.uniform(x0 + 400, x1 - 400)
            s.span(x - w, x + w, -r.uniform(200, 480), r.uniform(200, 480), tall - 20, tall + r.uniform(60, 220))
        for k in range(1, 6):
            x = x0 + (x1 - x0) * k / 6
            s.span(x - 25, x + 25, -640, -580, 100, tall - 60)
        if r.random() < 0.75:                                                                   # a line of windows, with some that stay dark
            for k in range(6):
                if r.random() < 0.8:
                    a = x0 + (x1 - x0) * k / 6 + 60
                    s.brush(*Painted.WARM_LIGHT).span(a, a + (x1 - x0) / 6 - 120, -660, -575, 640, 860)
    end = FREIGHT_CARS / 2 * FREIGHT_LONG
    for side in (-1, 1):
        s.brush(*Painted.COLD_LIGHT).span(side * end - 90, side * end - 40 + 60 * side, -420, 420, 330, 520)
    return s


def freight_line():
    """What it runs on: one girder from mist to mist, on pillars that go down as far as one can see."""
    s, r = Painted().brush(0.34), random.Random(32)
    s.span(-LINE_END, LINE_END, -460, 460, -900, -260).span(-LINE_END, LINE_END, -640, 640, -330, -200)
    for x in range(-LINE_END + 6000, LINE_END, 36000):
        s.brush(r.uniform(0.28, 0.40)).span(x - 420, x + 420, -300, 300, -95000, -899).span(x - 1500, x + 1500, -560, 560, -1500, -880)
        if r.random() < 0.5:
            z = -r.uniform(4000, 16000)
            s.span(x - r.uniform(700, 1900), x + r.uniform(700, 1900), -420, 420, z - r.uniform(900, 3000), z)
    return s


def build():
    metal, concrete, far = (existing(name) for name in ('M_Metal', 'M_Concrete', 'M_Maglev_Far'))
    meshes = {}
    for name, shape, mat, hull in (
            ('SM_Ferry', ferry(), metal, ferry_collision()), ('SM_Ferry_Track', track(), far, None),
            ('SM_Ferry_Outpost', outpost(), concrete, outpost_collision()),
            ('SM_Ferry_Outpost_Metal', outpost_metal(), metal, maglev.rail_collision(Boxes(), *OUT_RAILS)), ('SM_Ferry_Outpost_Far', outpost_far(), far, None),
            ('SM_Ferry_Beacon', beacon(True), far, None), ('SM_Ferry_Beacon_Cold', beacon(False), far, None),
            ('SM_Ferry_Freight', freight(), far, None), ('SM_Ferry_Line', freight_line(), far, None)):
        meshes[name] = static_mesh(name, shape, mat, collision=hull, lods=False)
    return report(meshes)


if __name__ != 'build_kit_ferry':       # build_ferry.py imports this file for its numbers
    RESULT = build()
