"""Builds the line that everything hangs on, docs/spoilers/REASON.md: one cable as thick as a person, dark with a pale stripe, held by brackets, and over each of them a glass bulb.
Dead: the bulbs are dark. Live: they glow, weak and cold. Safe to run again. Needs build_kit.py. Units are cm.

Every place has its own piece, drawn along the points in here, so the cable can hang, lie and bend. Place.thread() in place_lib.py puts it into the map together with its brackets.

SM_Thread_<name>          the cable of a place, in the coordinates of the place, and SM_Thread_<name>_Stripe the line on it
SM_Thread_Holder          bracket. Origin in the middle of the cable, +X along it, +Y away from the wall. Its arm is 200 long, what is too long of it is in the wall
SM_Thread_Glass           the bulb on it, dark, and SM_Thread_Glow the same while the line is live
SM_Thread_End             where it was cut: bare strands. Origin in the middle of the cut, +X is the way the cable would go on
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
from kit_lib import Shape, existing, material, report, static_mesh

THICK = 24.0                                # half of it


def between(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def run(points, out, every=2000.0, sag=45.0):
    """Along a wall over these points, from bracket to bracket. Returns the way of the cable and the brackets: (x, y, z, direction away from the wall)."""
    way, holders = [], []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        n = max(1, round(math.dist(a, b) / every))
        level = math.dist(a[:2], b[:2]) / math.dist(a, b)
        for k in range(n + (i == len(points) - 2)):
            holders.append((*between(a, b, k / n), out))
        for k in range(8 * n + 1):
            x, y, z = between(a, b, k / 8 / n)
            t = k / 8 % 1
            way.append((x, y, z - 4 * sag * level * t * (1 - t)))
    return way, holders


def curve(points, n=10):
    """Soft through all points, for what hangs or lies."""
    way = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        for k in range(n):
            t = k / n
            way.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)))
    return way + [points[-1]]


def even(way, step):
    """The same way in steps of one length, with round corners: it is too thick for a sharp bend."""
    out, rest = [way[0]], step
    for a, b in zip(way, way[1:]):
        long = math.dist(a, b)
        while long and rest <= long:
            out.append(between(a, b, rest / long))
            rest += step
        rest -= long
    if math.dist(out[-1], way[-1]) < step / 3 and len(out) > 2:
        out.pop()
    out.append(way[-1])
    for _ in range(3):
        out = [out[0]] + [tuple((p[k] + 2 * q[k] + r[k]) / 4 for k in range(3)) for p, q, r in zip(out, out[1:], out[2:])] + [out[-1]]
    return out


W = 10000                                   # the walls of the shaft


def rim():
    """It came over the corner beside the broken bridge. Its brackets broke out there, now it hangs in a deep bow."""
    first, a = run([(-W - 60, 5900, 1250), (-W + 150, 6300, 1250), (-W + 150, 7300, 1200)], 0, 1000)
    last, b = run([(-7100, W - 150, 1120), (-1000, W - 150, 960), (900, W - 150, 960)], -90)
    bow = curve([first[-1], (-9560, 7980, 760), (-8640, 8800, 330), (-7760, 9560, 610), last[0]])
    return dict(ways=[first + bow[1:] + last[1:] + [(1300, W + 80, 960)]], holders=a[1:] + b)


def power():
    """From the ring down to where nobody has been, beside the lamps that climb the same wall."""
    way, holders = run([(W - 240, 5200 + 640, z) for z in (8300, -8600)], 180, 1700)
    return dict(ways=[way], holders=holders, radius=62.0, step=400.0, scale=4.5)


def board():
    """Above the station, along the wall that leans back. The three thin cables that feed the switch plate begin here."""
    z = 130
    y = -2000 - math.tan(math.radians(30)) * z
    way, holders = run([(4300, y + 92, z), (9900, y + 92, z)], 90, 1100, 30)
    return dict(ways=[[(4120, y - 70, z)] + way + [(10080, y - 70, z)]], holders=holders)


def cistern():
    """Down along the round wall, through the surface of the lake. The way of the water shows more and more of it."""
    def at(a, z, reach=5905):
        return 7000 + reach * math.cos(math.radians(a)), reach * math.sin(math.radians(a)), z

    turns = [(241, -230), (226, -1290), (198, -1560), (172, -1720)]
    way, holders = [at(242, -170, 6080)], []
    for (a, z), (b, h) in zip(turns, turns[1:]):
        n = max(1, round(abs(a - b) * 103 / 1300))              # a degree is 103 along the wall
        for k in range(8 * n):
            t = k / 8 / n
            if k % 8 == 0:
                holders.append((*at(a + (b - a) * t, z + (h - z) * t), a + (b - a) * t + 180))
            sink = 4 * 40 * (k / 8 % 1) * (1 - k / 8 % 1)
            way.append(at(a + (b - a) * t, z + (h - z) * t - sink))
    return dict(ways=[way + [at(172, -1720), at(170.6, -1735, 6090)]], holders=holders + [(*at(172, -1720), 352)], scale=1.7, radius=34.0)


def fans():
    """Along the right wall and through the bulkhead of the last fan, which drives it."""
    way, holders = run([(14900, 1205, 480), (20300, 1205, 480)], -90, 1100, 30)
    return dict(ways=[[(14700, 1370, 480)] + way + [(20500, 1370, 480)]], holders=holders)


def seam():
    """Across below the ceiling of the hall with the plug. The new mass has grown over it."""
    return dict(ways=[curve([(8130, 930, 960), (8260, 890, 958), (8700, 640, 905), (9250, 300, 880), (9700, -10, 905), (9880, -120, 910)], 14)], holders=[])


def builders():
    """The crack has cut it. One end hangs out of the west wall, the other one over the ledge on the east side, and between them there is nothing."""
    west = curve([(110, 1720, 1130), (300, 1720, 1132), (450, 1722, 1085), (520, 1726, 930), (532, 1730, 730), (520, 1734, 560)])
    east = curve([(3720, 2560, 960), (3500, 2560, 965), (3345, 2558, 915), (3270, 2552, 760), (3262, 2548, 570), (3280, 2546, 430)])
    return dict(ways=[west, east], holders=[], cuts=((520, 1734, 557, 160, -85), (3280, 2546, 427, 0, -83)))


def blinds():
    """Along the front above the window and down to the last contact, over the sphere on the balcony."""
    x = 5890 + 95
    way, holders = run([(x, -2130, 1215), (x, 1860, 1215)], 0, 800, 22)
    return dict(ways=[[(5820, -2270, 1215)] + way + [(x, 1985, 1205), (x, 2060, 1150), (x, 2085, 1080), (x, 2085, 1010)]], holders=holders)


ROUTES = {'Rim': rim, 'Power': power, 'Board': board, 'Cistern': cistern, 'Fans': fans, 'Seam': seam, 'Builders': builders, 'Blinds': blinds}


def route(name):
    """What place_lib needs to know: brackets as (x, y, z, out, the cable's direction there), and their size."""
    r = {'radius': THICK, 'step': 90.0, 'scale': 1.0, 'cuts': (), **ROUTES[name]()}
    r['ways'] = [even(way, r['step']) for way in r['ways']]
    spots = []
    for x, y, z, out in r['holders']:
        way = min(r['ways'], key=lambda w: min(math.dist((x, y, z), q) for q in w))
        i = min(range(len(way)), key=lambda k: math.dist((x, y, z), way[k]))
        a, b = way[max(i - 1, 0)], way[min(i + 1, len(way) - 1)]
        long = math.dist(a, b)
        spots.append((*way[i], out, tuple((b[k] - a[k]) / long for k in range(3))))        # on the cable, it is rounder than the points
    r['holders'] = spots
    return r


def cable(ways, radius):
    s = Shape()
    for way in ways:
        s.path(way, radius, 12, size=1000)
    return s


def stripe(ways, radius):
    """A thin band on it, on the side that looks into the room: a flat tube that sinks into the cable."""
    s = Shape()
    for way in ways:
        line, side = [], None
        for i, q in enumerate(way):
            a, b = way[max(i - 1, 0)], way[min(i + 1, len(way) - 1)]
            along = kit_lib.unit(tuple(b[k] - a[k] for k in range(3)))
            up = side or ((0.0, 0.0, 1.0) if abs(along[2]) < 0.9 else (0.0, 1.0, 0.0))
            right = kit_lib.unit(kit_lib.cross(up, along))
            side = kit_lib.unit(kit_lib.cross(along, right))
            line.append(right + side)
        for sign in (-1, 1):                # on both sides, one never knows from where it is seen
            s.path([tuple(q[k] + radius * 0.93 * (sign * f[k] * 0.94 + f[3 + k] * 0.34) for k in range(3)) for q, f in zip(way, line)], radius * 0.17, 6, size=1000)
    return s


def holder():
    s = Shape().tube(0, 0, 0, THICK + 5, 20, 16, pitch=90, size=60).box(0, 0, 0, 13, 74, 13, size=40, bevel=1)
    for y in (-34, 34):                     # the bolts of its two halves
        s.tube(0, y, 0, 4, 24, 8, size=20)
    s.box(0, -108, -34, 15, 176, 15, size=100, bevel=1).box(0, 0, -33, 30, 38, 14, size=40, bevel=1)
    s.box(0, -196, -10, 44, 8, 100, size=60, bevel=1).box(0, -118, -82, 9, 190, 9, roll=31, size=60)
    return s.tube(0, 0, THICK + 9, 6, 16, 10, size=20)


BULB = [(4, 0), (12, 2), (12, 5), (7, 7), (7, 10), (13.5, 13), (15, 24), (13.5, 35), (8, 42), (0.1, 44)]


def bulb(more=0.0):
    return Shape().lathe(0, 0, THICK + 16, [(r + more if r > 1 else r, z + (more if z > 40 else 0)) for r, z in BULB], 16, smooth=True, size=200)


def end():
    s = Shape().tube(-6, 0, 0, THICK + 2.5, 14, 14, pitch=90, size=60)
    for i in range(9):
        a, r = 2.4 * i, 4 + 1.9 * i
        long = 34 + 17 * ((i * 5) % 4)
        y, z = r * math.cos(a), r * math.sin(a)
        s.path([(-8, y, z), (long * 0.4, y * 1.2, z * 1.2 - 2), (long * 0.75, y * 1.7, z * 1.6 - 9), (long, y * 2.3, z * 2.0 - 24 - 4 * (i % 3))], 3.2, 6, size=30)
    return s


if __name__ != 'build_kit_thread':          # the places only want the ways
    metal = existing('M_Metal')
    dark = material('M_Thread', (0.020, 0.021, 0.023), 0.62)
    pale = material('M_Thread_Stripe', (0.460, 0.430, 0.360), 0.80)
    glass = material('M_Thread_Glass', (0.030, 0.050, 0.055), 0.12)
    live = material('M_Thread_Glow', (0.0, 0.0, 0.0), 1.0, emissive=(1.7, 3.1, 3.9))
    copper = material('M_Thread_Copper', (0.300, 0.120, 0.055), 0.42, 0.8)
    meshes = {}
    for name in ROUTES:
        r = route(name)
        meshes[f'SM_Thread_{name}'] = static_mesh(f'SM_Thread_{name}', cable(r['ways'], r['radius']), dark, lods=False)
        meshes[f'SM_Thread_{name}_Stripe'] = static_mesh(f'SM_Thread_{name}_Stripe', stripe(r['ways'], r['radius']), pale, lods=False)
    meshes['SM_Thread_Holder'] = static_mesh('SM_Thread_Holder', holder(), metal, thin=6.0)
    meshes['SM_Thread_Glass'] = static_mesh('SM_Thread_Glass', bulb(), glass)
    meshes['SM_Thread_Glow'] = static_mesh('SM_Thread_Glow', bulb(0.7), live)
    meshes['SM_Thread_End'] = static_mesh('SM_Thread_End', end(), copper)
    RESULT = report(meshes)
