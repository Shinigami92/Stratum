"""Builds what grows in the shaft of L_Demo without a plan, in /Game/Stratum/Greybox: ragged layers, hanging masses, doors and stairs
without a goal, cables and hoses. Units are cm. Safe to run again. Run build_kit.py and build_kit_demo.py first."""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
import growth_shapes
importlib.reload(growth_shapes)
from kit_lib import Shape, custom, existing, lib, material, mel, new_material, report, static_mesh


# --- Layers over older walls --------------------------------------------------

def parted(r, cells):
    """Bays of two or three cells."""
    cuts = [0]
    while cells - cuts[-1] > 4:
        cuts.append(cuts[-1] + r.choice((2, 3)))
    return cuts + ([cuts[-1] + 2] if cells - cuts[-1] == 4 else []) + [cells]


def runs(numbers):
    """Neighbors in a list of numbers, as (first, last)."""
    found = []
    for n in sorted(numbers):
        if found and n == found[-1][1] + 1:
            found[-1][1] = n
        else:
            found.append([n, n])
    return found


def layer(name, cell=400):
    """About 44 x 44 m of newer wall, faces +X, origin at the bottom center of its back. The outline is ragged and there are holes, so the older wall behind it stays visible.
    It was built and never finished: piers carry it from top to bottom, a course runs along every floor, and between them stand large slabs or flutes. Where it ends, the courses and piers
    just go on for some meters. Large parts only: small relief far away glitters."""
    seed, cells, holes = growth_shapes.LAYERS[name]
    x0, x1, *_ = reach = growth_shapes.REACH[name]
    r = random.Random(seed)
    there = growth_shapes.covered(r, cells, holes)
    s = Shape(relief=True)
    columns, floors = parted(r, cells), parted(r, cells)
    n = len(columns) - 1
    proud = r.randrange(n)                              # one or two bays stand out as far as it goes, the others stay behind them
    front = [x1 - 86 if c in (proud, proud + 1) else 0.58 * (x1 - 86) + 14 * c for c in range(n)]
    foot = [r.choice(floors[1:3]) if c in (proud, proud + 1) else 0 for c in range(n)]          # and only from this floor on
    fluted = {r.choice([c for c in range(n) if c != proud])}

    def at(k):
        return (k - cells / 2) * cell

    def deep(c, j):
        return front[c] if j >= foot[c] else 0.58 * (x1 - 86) + 14 * c

    def part(d0, d1, y0, y1, z0, z1, size=None):
        s.box((d0 + d1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, d1 - d0, y1 - y0, z1 - z0, size=size)
    whole = {}
    for c, (i0, i1) in enumerate(zip(columns, columns[1:])):
        for j0, j1 in zip(floors, floors[1:]):
            d, filled = deep(c, j0), {(i, j) for i in range(i0, i1) for j in range(j0, j1)} & there
            if len(filled) == (i1 - i0) * (j1 - j0):
                part(-r.uniform(2, 60), d, at(i0), at(i1), at(j0) + 0.5 * cells * cell, at(j1) + 0.5 * cells * cell, 300)
                whole[c, j0] = j1
                continue
            for i in range(i0, i1):                     # what is broken shows its core, further back
                for a, b in runs([j for q, j in filled if q == i]):
                    part(-r.uniform(2, 60), d - 96 - 9 * (i % 3), at(i), at(i + 1), a * cell, (b + 1) * cell, 200)
    for (c, j0), j1 in whole.items():                   # slabs, with a joint between two of them
        y0, y1, z0, z1, d = at(columns[c]) + 84, at(columns[c + 1]) - 84, j0 * cell + 58, j1 * cell - 58, deep(c, j0)
        if c in fluted:
            continue
        count = 2 if y1 - y0 > 900 else 1
        lift = z0 + (z1 - z0) * (0.36 if j1 - j0 == 3 else 0.5)
        for k in range(count):
            a, b = y0 + (y1 - y0) * k / count + 11 * k, y0 + (y1 - y0) * (k + 1) / count - 11 * (count - 1 - k)
            for low, high in ((z0, lift - 9), (lift + 9, z1)) if j1 - j0 == 3 else ((z0, z1),):
                part(d - 5, d + 34, a, b, low, high, 34)
    for c in fluted:                                    # they run through as far as the wall behind them does, some are longer
        for a, b in runs([j for (q, j0), j1 in whole.items() if q == c for j in range(j0, j1)]):
            y0, y1 = at(columns[c]) + 70, at(columns[c + 1]) - 70
            count = round((y1 - y0) / 165)
            step = (y1 - y0) / count
            for k in range(count):
                y = y0 + step * (k + 0.5)
                part(deep(c, b) - 60, deep(c, b) + 40, y - 0.27 * step, y + 0.27 * step, a * cell - r.choice((0, 0, 90, 240)), (b + 1) * cell + r.choice((0, 0, 60)), 40)
    for k, j in enumerate(floors):                      # courses. They end somewhere in the air, or at the next pier
        for i0, i1 in runs([i for i in range(cells) if (i, j) in there or (i, j - 1) in there]):
            for c in range(n):
                a, b = max(i0, columns[c]), min(i1 + 1, columns[c + 1])
                if a < b:
                    far = i1 > i0                       # a single block has no beams
                    y0 = at(a) - (r.choice((60, 110, 190, 340)) if a == i0 and far else 4)
                    y1 = at(b) + (r.choice((60, 110, 190, 340)) if b == i1 + 1 and far else 4)
                    near = [deep(c, q) for q in (j - 1, j) if any((i, q) in there for i in range(a, b))]
                    part(min(near) - 130 + 3 * k, max(near) + 56 + 3 * (c % 2), y0, y1, j * cell - 52, j * cell + 44, 150)
    for k, i in enumerate(columns):                     # piers
        for a, b in runs([j for j in range(cells) if (i, j) in there or (i - 1, j) in there]):
            near = [deep(c, j) for c, q in ((k - 1, i - 1), (k, i)) for j in range(a, b + 1) if (q, j) in there]
            wide = 84 + 7 * (k % 2)
            if b - a > 1:                               # not for a single block. The longer ones hang down, that is what was built last
                part(min(near) - 130 - 4 * k, max(near) + 82 - 5 * (k % 2), at(i) - wide, at(i) + wide, a * cell - r.choice((90, 180, 330, 560)), (b + 1) * cell + r.choice((60, 120, 260)), 160)
    c = min(max(proud - 1, 0), n - 1)                   # pipes beside one pier, through all courses and out below
    for a, b in runs([j for (q, j0), j1 in whole.items() if q == c for j in range(j0, j1)])[-1:]:
        for k, radius in enumerate((36, 22, 22)):
            low, high = a * cell - 420 + 130 * k, (b + 1) * cell + 200 - 60 * k
            s.tube(deep(c, b) + 52 + 0.4 * radius, at(columns[c]) + 112 + 76 * k, (low + high) / 2, radius, high - low, 8)
    fit(s, reach)
    return s


def fit(s, reach):
    """Cuts all boxes off at `reach` (x, y, z, from and to), and what comes closest gets as long as that."""
    for axis in range(3):
        for sign, end in ((-1, reach[2 * axis]), (1, reach[2 * axis + 1])):
            ends = [sign * place[axis] + sides[axis] / 2 for place, sides in s.boxes]
            for (place, sides), there in zip(s.boxes, ends):
                more = sign * end - there
                if more < 0 or there == max(ends) and more > 0:
                    sides[axis] += more
                    place[axis] += sign * more / 2


def hanging(seed, wide=2600, deep=1800, longest=5600, columns=30):
    """A mass that grew downwards: columns of very different length. Origin at the top center, hangs along -Z."""
    r = random.Random(seed)
    s = Shape()
    s.box(0, 0, -150, deep * 0.86, wide * 0.9, 300)
    tips = [(r.uniform(-0.25, 0.25) * deep, r.uniform(-0.3, 0.3) * wide) for _ in range(2)]
    for n in range(columns):
        sx, sy = r.uniform(240, 780), r.uniform(240, 920)       # few and large: every thin edge costs time in VR
        x, y = r.uniform(-deep / 2 + sx / 2, deep / 2 - sx / 2), r.uniform(-wide / 2 + sy / 2, wide / 2 - sy / 2)
        away = min(math.hypot((x - tx) / (deep * 0.6), (y - ty) / (wide * 0.55)) for tx, ty in tips)
        length = longest * max(0.08, max(0.0, 1 - away) ** 1.6) * r.uniform(0.55, 1.05) + 260
        if n % 5 == 0:
            sx, sy, length = r.uniform(60, 130), r.uniform(60, 130), length * 1.35     # thin ones that stick out below
        s.box(x, y, -length / 2 - 20, sx, sy, length, size=min(sx, sy))
        if sx > 200 and r.random() < 0.6:               # a collar around it
            s.box(x, y, -length * r.uniform(0.35, 0.92), sx + 70, sy + 70, r.uniform(60, 220), size=70)
    for _ in range(7):                                  # hoses that end in the air
        x, y, length = r.uniform(-0.4, 0.4) * deep, r.uniform(-0.4, 0.4) * wide, r.uniform(0.4, 1.15) * longest
        bend = r.uniform(-160, 160)
        s.path([(x + bend * math.sin(2.2 * t / 8), y + bend * 0.6 * math.sin(3.1 * t / 8), -200 - length * t / 8) for t in range(9)], r.uniform(14, 34), 7)
    return s


def overgrown(seed, wide=3000, high=5200, deep=1500):
    """A volume that steps out of a wall the higher it gets, ragged below. Faces +X, origin at the bottom center of its back."""
    r = random.Random(seed)
    s = Shape(relief=True)
    s.box(deep * 0.3, 0, high * 0.72, deep * 0.6, wide * 0.8, high * 0.5)
    blocks = [(deep * 0.6, 0, wide * 0.8, high * 0.47)]         # how far they stand out, their middle and width, where they begin
    for n in range(54):
        t = r.random() ** 0.7                           # more of it at the top
        d = deep * (0.18 + 0.82 * t) * r.uniform(0.6, 1.05)
        w, h = r.uniform(180, 900), r.uniform(300, 1500) * (0.6 + 0.6 * t)
        y = r.uniform(-wide / 2 + w / 2, wide / 2 - w / 2) * (0.55 + 0.45 * t)
        z = min(high * (0.1 + 0.85 * t) * r.uniform(0.9, 1.08), high - h / 2)
        s.box(d / 2, y, z, d, w, h, size=min(d, w, h))
        blocks.append((d, y, w, z - h / 2))
    for _ in range(18):                                 # strips hanging from the front, each one out of a block above it
        w, h, d = r.uniform(50, 140), r.uniform(400, 1500), r.uniform(50, 120)
        x, y, z = r.uniform(0.2, 0.95) * deep, r.uniform(-0.45, 0.45) * wide, high * r.uniform(0.25, 0.55)
        above = [b for b in blocks if abs(y - b[1]) < b[2] / 2] or [max(blocks, key=lambda b: b[2])]
        reach, middle, width, low = min(above, key=lambda b: max(x + d / 2 - b[0], 0) + 0.5 * abs(b[3] - z - h / 2))
        x, y = min(x, reach - d / 2 - 3), min(max(y, middle - width / 2 + w / 2 + 2), middle + width / 2 - w / 2 - 2)
        s.box(x, y, low + 40 - h / 2, d, w, h + 80, size=min(d, w))
    return s


def broken_floor(seed, cells=13, cell=700, thick=900):
    """A floor that once started to close the shaft, about 90 x 90 m, origin in the middle of its underside. The edge is torn, masses hang from it."""
    r = random.Random(seed)
    half = (cells - 1) / 2
    bumps = [(r.uniform(0, math.tau), r.randint(2, 5), r.uniform(0.1, 0.24)) for _ in range(4)]
    s = Shape()
    there = {(i, j) for i in range(cells) for j in range(cells)
             if max(abs(i - half), abs(j - half)) * 0.6 + 0.4 * math.hypot(i - half, j - half)
             <= half * (0.86 + sum(a * math.sin(n * math.atan2(j - half, i - half) + p) for p, n, a in bumps))}
    free = set(there)
    for i, j in sorted(there):
        if (i, j) not in free:
            continue
        w = h = 1
        while w < 4 and r.random() < 0.75 and all((i + w, j + k) in free for k in range(h)):
            w += 1
        while h < 4 and r.random() < 0.75 and all((i + k, j + h) in free for k in range(w)):
            h += 1
        for a in range(w):
            for b in range(h):
                free.discard((i + a, j + b))
        below, above = r.uniform(0, 420), thick * r.uniform(0.6, 1.1)
        s.box((i + w / 2 - cells / 2) * cell, (j + h / 2 - cells / 2) * cell, (above - below) / 2, w * cell + r.uniform(5, 90), h * cell + r.uniform(5, 90), above + below)
    for i, j in sorted(there):                          # beams that reach over the edge
        for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i + du, j + dv) in there or r.random() < 0.3:
                continue
            reach, wide, at = r.uniform(200, 1600), r.uniform(60, 220), r.uniform(-0.4, 0.4) * cell
            x, y = (i + 0.5 - cells / 2) * cell, (j + 0.5 - cells / 2) * cell
            if du:
                s.box(x + du * (cell + reach) / 2, y + at, r.uniform(60, thick * 0.6), reach + cell, wide, r.uniform(60, 200), size=wide)
            else:
                s.box(x + at, y + dv * (cell + reach) / 2, r.uniform(60, thick * 0.6), wide, reach + cell, r.uniform(60, 200), size=wide)
    for _ in range(22):                                 # ribs below
        i, j = r.choice(sorted(there))
        long, deep = r.uniform(900, 3200), r.uniform(150, 420)
        sx, sy = (long, r.uniform(80, 200)) if r.random() < 0.5 else (r.uniform(80, 200), long)
        s.box((i + 0.5 - cells / 2) * cell, (j + 0.5 - cells / 2) * cell, -deep / 2 - 100, sx, sy, deep, size=80)
    return s


# --- Without a goal -----------------------------------------------------------

def blind_door():
    """Frame for SM_Door on a wall with relief, faces +X, origin at the middle of the sill. Opening 3 x 3.5 m."""
    s = Shape().box(20, 0, -25, 120, 460, 50, bevel=2.0)
    for y in (-185, 185):
        s.box(15, y, 185, 110, 70, 370, bevel=2.0)
    return s.box(28, 0, 392, 136, 470, 64, bevel=2.0).box(-20, 0, 180, 10, 300, 360)


def balcony():
    """6 x 3 m with a railing, no door to it. Origin at the wall, middle of the floor, faces +X."""
    s = Shape().box(150, 0, -14, 300, 600, 28)
    for y in (-220, 0, 220):
        s.box(110, y, -70, 240, 16, 90, size=40)
        s.box(60, y, -130, 130, 14, 60, size=30)
    for h in (38, 74, 110):
        s.box(294, 0, h, 5, 600, 5)
        for y in (-297, 297):
            s.box(147, y, h, 292, 5, 5)
    for y in range(-297, 300, 99):
        s.box(294, y, 55, 4, 4, 108)
    for x in (100, 200):
        for y in (-297, 297):
            s.box(x, y, 55, 4, 4, 108)
    return s


def concrete_stair():
    """One flight of 16 m length, 10 m height and 4 m width along +X. Two beams carry it, so the steps can be seen from below too.
    Parts of the railing are gone."""
    s = Shape()
    for y in (-105, 105):
        s.box(800, y, 438, 1887, 46, 58, pitch=32.005, size=400)
    for i in range(50):
        s.box(32 * (i + 0.5), 0, 20 * (i + 1) - 10, 38, 400 - 2 * (i % 2), 20, size=60)
    for side, y in enumerate((-186, 186)):
        for i in range(0, 50, 5):
            if (i + 10 * side) % 25 != 20:      # some posts are missing
                s.box(32 * (i + 0.5), y, 20 * (i + 1) + 55, 7, 7, 112, size=45)
        for t0, t1 in (((0.0, 0.42), (0.55, 1.0)), ((0.12, 0.74),))[side]:
            s.box(800 + 1600 * ((t0 + t1) / 2 - 0.5), y, 620 + 1000 * ((t0 + t1) / 2 - 0.5), 1887 * (t1 - t0), 8, 8, pitch=32.005, size=45)
    return s


# --- Cables and hoses ---------------------------------------------------------

def sagging(length, sag, n, y=0.0, z=0.0, sway=0.0):
    """Points of something that hangs between two points at the same height, along +X."""
    return [(length * i / n, y + sway * math.sin(math.pi * i / n), z - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]


def span_cables(seed):
    """Five cables across 200 m, along +X."""
    r = random.Random(seed)
    s = Shape()
    for i, radius in enumerate((26, 20, 17, 14, 14)):
        s.path(sagging(20000, r.uniform(1500, 3000), 26, (i - 2) * 85 + r.uniform(-20, 20), r.uniform(-60, 60), r.uniform(-300, 300)), radius, 7)
    return s


def span_hose():
    """A thick hose across 200 m, along +X, with collars every 12.5 m."""
    points = sagging(20000, 2700, 48)
    s = Shape().path(points, 62, 12)
    for i in range(3, 48, 3):
        a, b = points[i - 1], points[i + 1]
        s.tube(*points[i], 80, 90, 12, pitch=90 + math.degrees(math.atan2(b[2] - a[2], b[0] - a[0])), size=40)
    return s


def garland(seed):
    """Cables along a wall between clamps, 20 m along +Y, faces +X. Ends fit the next piece."""
    r = random.Random(seed)
    s = Shape()
    for y, less in ((0, 0), (1000, 0), (2000, 1)):      # the last one a little smaller: the next piece has its first one there
        s.box(62 - less / 2, y, 0, 124 - less, 26 - less, 250 - less, size=60)
    for i, radius in enumerate((22, 16, 13, 10, 10, 8)):
        x, z = 92 + 9 * (i % 3), 95 - i * 38
        points = []
        for part in range(2):
            sag = r.uniform(60, 330)
            points += [(x + 8 * math.sin(math.pi * k / 14), 1000 * (part + k / 14), z - sag * 4 * (k / 14) * (1 - k / 14)) for k in range(14)]
        s.path(points + [(x, 2000, z)], radius, 12)
    return s


def drape(seed, hoses=11, longest=6500):
    """A bundle of hoses that hangs down and ends in the air. Origin at the top."""
    r = random.Random(seed)
    s = Shape()
    for i in range(hoses):
        length, a = longest * r.uniform(0.3, 1.0), r.uniform(0, math.tau)
        x, y, out = r.uniform(-110, 110), r.uniform(-160, 160), r.uniform(20, 260)
        s.path([(x + out * math.cos(a) * math.sin(1.9 * t / 9), y + out * math.sin(a) * math.sin(2.4 * t / 9), 40 - length * t / 9) for t in range(10)],
               r.choice([9, 12, 16, 22, 34]), 7)
    s.box(0, 0, 20, 300, 420, 60)
    return s


HOSE = 90       # radius of the great hose, the same everywhere


def hose_piece():
    """10 m of the great hose along +Z, origin at the bottom. The clamps reach back to a wall at x = -120."""
    s = Shape().tube(0, 0, 500, HOSE, 1000, 20, size=2 * HOSE)
    for z in (30, 530):
        s.tube(0, 0, z, HOSE + 13, 60, 20, size=26)
    return s.box(-80, 0, 500, 110, 90, 60).box(0, 0, 500, 216, 216, 34, size=26)


def great_hose_low():
    """The lower part of the great hose, in the coordinates of L_Demo: out of the wall under the first ledge, beside the first bridge,
    over the ring and up the pillar. Has to fit B1 in build_demo.py and demo_growth.py."""
    start, end, side = (-8880, 6950, 0), (-1640, 1330, -2500), -388      # the first bridge, and how far the hose is from its middle
    dx, dy = end[0] - start[0], end[1] - start[1]
    flat = math.hypot(dx, dy)

    def beside(t, up):
        return start[0] + dx * t - dy / flat * side, start[1] + dy * t + dx / flat * side, -2500 * t + up

    knots = [(-10250, 4350, -1750), (-9700, 4500, -1700), (-9150, 4850, -1350), (-8700, 5350, -820), beside(0.13, -60), beside(0.2, 25)]
    knots += [beside(0.2 + 0.1 * i, 25 - 16 * (i % 2)) for i in range(1, 7)]
    knots += [beside(0.9, 60), (-2120, 1170, -2020), (-1720, 780, -1640), (-1330, 450, -1330), (-1135, 352, -900), (-1122, 350, -500), (-1122, 350, 0)]
    points = []
    for i in range(len(knots) - 1):                     # Catmull-Rom through the knots
        p0, p1, p2, p3 = knots[max(i - 1, 0)], knots[i], knots[i + 1], knots[min(i + 2, len(knots) - 1)]
        n = 6
        for k in range(n):
            t = k / n
            points.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                       + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in range(3)))
    points.append(knots[-1])
    return points


def great_hose():
    points = great_hose_low()
    s = Shape().path(points, HOSE, 20, size=2 * HOSE)
    along, last = 0.0, 0.0
    for a, b in zip(points, points[1:]):
        along += math.dist(a, b)
        if along - last > 500 and b is not points[-1]:
            last = along
            d = [b[k] - a[k] for k in range(3)]
            size = math.dist(a, b)
            ring = [tuple(b[k] + d[k] / size * o for k in range(3)) for o in (-30, 30)]
            s.path(ring, HOSE + 13, 20, size=26)
    return s


# --- Build --------------------------------------------------------------------

concrete, metal, cable = (existing(n) for n in ('M_Concrete', 'M_Metal', 'M_Cable'))
hose = material('M_Hose', (0.19, 0.18, 0.16), 0.6, texture='Paint', tile=200.0, rust=True, world=True)


def door_glow_material(name):
    """Cold light in the depth behind a door: falls in from above and is lost towards the floor and the sides. Not a lamp."""
    mat, node = new_material(name)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('used_with_instanced_static_meshes', True)
    local = node(unreal.MaterialExpressionVertexInterpolator, -700, 0)
    mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -900, 0), '', local, '')
    light = custom(node, """
float up = saturate(Pos.z / 350.0), side = saturate(1.0 - abs(Pos.y) / 150.0);
float wedge = smoothstep(0.0, 0.5, side - 0.35 * (1.0 - up));
return lerp(float3(0.012, 0.018, 0.028), float3(0.15, 0.215, 0.30), wedge * lerp(0.25, 1.0, up * up)) * lerp(0.5, 1.2, Instance);
""", unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=(local, ''), Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 200), ''))
    mel.connect_material_property(light, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


glow = door_glow_material('M_Glow_Door')

meshes = {}


def add(name, shape, mat, **options):
    meshes[name] = static_mesh(name, shape, mat, options.pop('collision', None), **options)


for name in growth_shapes.LAYERS:
    add(name, layer(name), concrete)
for n, seed in enumerate((601, 604)):
    add(f'SM_Hanging_{"AB"[n]}', hanging(seed), concrete)
add('SM_Hanging_C', hanging(609, 1500, 1200, 3600, 28), concrete)
for n, seed in enumerate((701, 703)):
    add(f'SM_Overgrown_{"AB"[n]}', overgrown(seed), concrete)
add('SM_Broken_Floor', broken_floor(801), concrete)
add('SM_Door_Blind', blind_door(), concrete)
add('SM_Door_Glow', Shape().box(0, 0, 175, 4, 298, 348), glow, lods=False)
add('SM_Balcony', balcony(), metal, thin=5.0)
add('SM_Stair_Concrete', concrete_stair(), concrete)
add('SM_Span_Cables_A', span_cables(901), cable, lods=False)
add('SM_Span_Cables_B', span_cables(902), cable, lods=False)
add('SM_Span_Hose', span_hose(), cable, lods=False)
add('SM_Garland_A', garland(911), cable)
add('SM_Garland_B', garland(912), cable)
add('SM_Drape_A', drape(921), cable, lods=False)
add('SM_Drape_B', drape(922, 8, 4200), cable, lods=False)
add('SM_Hose_Piece', hose_piece(), hose)
add('SM_Great_Hose', great_hose(), hose, lods=False)

RESULT = report(meshes)
