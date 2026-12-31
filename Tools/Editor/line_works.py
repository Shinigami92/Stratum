"""The foundry that passes the windows of the train in `line`: ladles as large as houses pour molten metal. For build_kit_line.py, builds nothing by itself.
Coordinates are the ones of SM_Line_Works: cm, +X is the way of the train, the big windows look towards +Y, z 0 is the floor of the cabin. Nothing in here is turned in the map, so
offsets of materials can be written in the same axes.

Large things stand 33 m apart: at 23 m/s that is less than one per second. Only small ones that do not glow much stand closer.
"""
import math
import random

import build_kit_maglev as kit
import kit_lib
from build_kit_maglev import Painted, custom, finish_unlit, float3, mel, new_material, noise_texture, through_vertex, unreal, vertex_paint

LOW, HIGH, FAR = -4200, 3600, 8600          # floor, ceiling and the wall at the back
FRONT, REAR = 3300, 6500                    # middle of both rows
STEP, FIRST = 3300, 3150
DECK = -2600                                # what the front row stands on
R, TOP, FOOT = 780.0, 765.0, -935.0         # a ladle: its radius, rim and bottom seen from its pins
LEAN = 38.0                                 # how far it is tilted while it pours
PIVOT = -260.0                              # height of its pins then
WALL = 70.0                                 # how thick it is
CATCH = -1880.0                             # surface of what catches the metal

# Vertex colors of the molten parts. R: 0 is a surface, 0.5 falls, 1 cools down. B: how hot
POOL, FALL, COOL = 0.0, 0.5, 1.0


def bent(pivot, tilt):
    """A function that tilts around the pins along Y: positive leans towards +X. Without `pivot` for directions"""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    x0, y0, z0 = pivot
    return lambda x, y, z: (x0 + x * c + z * s, y0 + y, z0 - x * s + z * c)


def rolled(pivot, tilt):
    """The same around X: positive leans towards the train"""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    x0, y0, z0 = pivot
    return lambda x, y, z: (x0 + x, y0 + y * c - z * s, z0 + y * s + z * c)


class Works(Painted):
    def turned(self, place, profile, sides=48, size=1000.0, arc=(0.0, 1.0)):
        """lathe() with corners that stay sharp, and `place` puts it where it belongs. `arc`: only this part of the circle"""
        o = place(0, 0, 0)
        a, b = arc

        def build(m, error):
            vertices, normals, triangles = [], [], []
            for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
                out, up = kit_lib.unit((z1 - z0, r0 - r1, 0.0))[:2]
                first = len(vertices)
                for j in range(sides + 1):
                    t = math.tau * (a + (b - a) * j / sides)
                    c, s = math.cos(t), math.sin(t)
                    vertices += [place(r0 * c, r0 * s, z0), place(r1 * c, r1 * s, z1)]
                    normals += [kit_lib.sub(place(out * c, out * s, up), o)] * 2
                    if j:
                        p, q = first + 2 * j - 2, first + 2 * j
                        triangles += [(p, q, q + 1), (p, q + 1, p + 1)]
            kit_lib.append_buffers(m, vertices, normals, triangles)

        self.parts.append((size, build))
        return self

    def block(self, place, x0, x1, y0, y1, z0, z1):
        """A box between two corners, tilted with the rest"""
        return self.solid(*([place(x, y, z) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for z in (z0, z1)))

    def disc(self, x, y, z, a, b, sides=40, rings=4, size=1000.0):
        """A flat ellipse that faces up"""
        def build(m, error):
            vertices = [(x, y, z)] + [(x + a * k / rings * math.cos(math.tau * j / sides), y + b * k / rings * math.sin(math.tau * j / sides), z) for k in range(1, rings + 1) for j in range(sides)]
            triangles = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
            for k in range(rings - 1):
                for j in range(sides):
                    p, q = 1 + k * sides + j, 1 + k * sides + (j + 1) % sides
                    triangles += [(p, q, q + sides), (p, q + sides, p + sides)]
            kit_lib.append_buffers(m, vertices, [(0.0, 0.0, 1.0)] * len(vertices), triangles)

        self.parts.append((size, build))
        return self


# --- Where everything stands ------------------------------------------------------------------------------------

def stations():
    """(x, what it does, which way it pours) of the front row"""
    return [(FIRST + STEP * i, 'pour' if i % 2 == 0 else 'full', 1 if i % 4 == 0 else -1) for i in range(7)]


def lip(x, way):
    """Where the metal leaves a ladle that pours"""
    p = bent((x, FRONT, PIVOT), LEAN * way)(way * (R + 70), 0, TOP - 40)
    return p


def stream(x, way):
    """Middle of what falls: a list of points, faster and faster"""
    a = lip(x, way)
    drop = a[2] - CATCH
    return [(a[0] + way * (150 * (t - 1) if t < 0.0 else 330 * t), a[1], a[2] - drop * t * t) for t in (i / 14 for i in range(15))]


REARS = [(FIRST + 1500 + STEP * i, 24 + 9 * (i * 7 % 4)) for i in range(7)]            # x and how far they lean towards the train
REAR_MOUTH = 430.0


def mouth(x, lean):
    return rolled((x, REAR, -500), lean)(0, 0, 1530)


def lights():
    """(x, y, lower end, upper end, how strong): what glows, as short upright lines"""
    found = []
    for x, kind, way in stations():
        if kind == 'pour':
            line = stream(x, way)
            found += [(line[8][0], FRONT, CATCH, line[0][2], 1.0)]
        else:
            found += [(x, FRONT, -560, -380, 0.62)]
    for i, (x, lean) in enumerate(REARS):
        if i % 3 != 1:
            m = mouth(x, lean)
            found += [(m[0], m[1] - 60, m[2], m[2] + 240, 0.62)]
    return found


# --- The dark parts -----------------------------------------------------------------------------------------------

def ladle(s, x, way, tone):
    """One that is tilted by `way` (0 stands upright): plates, bands, ribs, a lip, pins with their hooks"""
    z = PIVOT if way else DECK + 240 - FOOT
    put = bent((x, FRONT, z), LEAN * way)
    s.brush(tone)
    s.turned(put, [(0.1, FOOT + 60), (R * 0.70, FOOT), (R * 0.80, FOOT + 30), (R * 0.86, FOOT + 130), (R * 0.985, TOP - 120), (R * 1.0, TOP - 119)], 56)
    s.brush(tone * 1.16)
    for h, thick, out in ((FOOT + 190, 90, 44), (-250, 120, 60), (140, 120, 60), (TOP - 130, 130, 84)):
        q = R * (0.86 + 0.125 * (h - FOOT - 130) / (TOP - 250 - FOOT)) + 2
        s.turned(put, [(q, h), (q + out, h + 8), (q + out, h + thick - 8), (q, h + thick)], 56)
    s.turned(put, [(R + 84, TOP - 1), (R - WALL, TOP), (R - WALL - 30, FOOT + 200)], 56)              # rim and the inner side
    s.brush(tone * 0.88)
    for k in range(20):                                                                             # ribs between the bands
        a = math.tau * (k + 0.5) / 20
        if abs(math.sin(a)) > 0.93:
            continue
        side = bent((0, 0, 0), 0)
        c, d = math.cos(a), math.sin(a)
        p = [[(q * c - w * d, q * d + w * c, h) for q in (R * f - 10, R * f + 34) for w in ((-13, 13) if q < R * f else (13, -13))] for h, f in ((FOOT + 270, 0.90), (TOP - 128, 0.985))]
        s.solid(*([put(*v) for v in ring] for ring in p))
    s.brush(tone * 1.1)
    for m in ((way,) if way else (1,)):                                                             # the lip
        s.solid(*([put(m * u, w, h) for u, w in ((R - 90, -half), (R + 190, -half * 0.62), (R + 190, half * 0.62), (R - 90, half))] for h, half in ((TOP - 190, 170), (TOP - 74, 230))))
        for e in (-1, 1):
            s.solid(*([put(m * u, e * w, h) for u, w in ((R - 90, 205), (R + 190, 118), (R + 190, 160), (R - 90, 262))] for h in (TOP - 80, TOP + 26)))
    for e in (-1, 1):                                                                               # pins, their plates and what stiffens them
        s.brush(tone * 1.05).block(put, -330, 330, e * (R * 0.93), e * (R + 96), -300, 300)
        s.brush(tone * 1.2).block(put, -240, 240, e * (R + 90), e * (R + 128), -210, 210)
        s.brush(0.50).tube(x, FRONT + e * (R + 250), z, 118, 330, 28, roll=90).tube(x, FRONT + e * (R + 424), z, 158, 26, 28, roll=90)
    return z


def crane(s, x, z, tone, high=1500):
    """Two hooks as tall as houses, a beam across, ropes and the bridge that carries all of it"""
    top = z + 1180
    for e in (-1, 1):
        y = FRONT + e * (R + 268)
        s.brush(tone)
        rim = [(x + 262 * math.cos(math.radians(a)), z + 262 * math.sin(math.radians(a))) for a in range(-215, 40, 15)]      # the hook, open on one side
        inner = [(x + 136 * math.cos(math.radians(a)), z + 136 * math.sin(math.radians(a))) for a in range(-215, 40, 15)]
        for (a, b), (c, d), (p, q), (u, v) in zip(rim, rim[1:], inner, inner[1:]):
            s.solid([(a, y - 62, b), (c, y - 62, d), (u, y - 62, v), (p, y - 62, q)], [(a, y + 62, b), (c, y + 62, d), (u, y + 62, v), (p, y + 62, q)])
        s.solid([(x - 252, y - 58, z + 60), (x - 118, y - 58, z + 40), (x - 118, y + 58, z + 40), (x - 252, y + 58, z + 60)], [(x - 100, y - 58, z + 560), (x + 100, y - 58, z + 560), (x + 100, y + 58, z + 560), (x - 100, y + 58, z + 560)])
        s.span(x - 100, x + 100, y - 58, y + 58, z + 540, top + 60)
        s.brush(tone * 1.25)
        for h in (z + 640, z + 860, z + 1080):
            s.span(x - 112, x + 112, y - 66, y + 66, h, h + 34)
        s.tube(x, y, top + 60, 70, 190, 20, roll=90)
    s.brush(tone * 1.1).span(x - 130, x + 130, FRONT - R - 420, FRONT + R + 420, top - 40, top + 250)
    s.brush(tone * 0.9)
    for y in range(int(FRONT - R - 340), int(FRONT + R + 400), 190):
        s.span(x - 142, x + 142, y - 10, y + 10, top - 34, top + 244)
    s.brush(tone * 1.2)
    for y in (FRONT - 460, FRONT + 460):                                                            # blocks with wheels
        s.span(x - 95, x + 95, y - 170, y + 170, top + 240, top + 430)
        for k in (-105, -35, 35, 105):
            s.tube(x, y + k, top + 350, 128, 26, 24, roll=90)
        s.brush(0.34)
        for k in (-122, -52, 18, 88):
            for u in (-116, 116):
                s.tube(x + u, y + k, (top + 350 + high) / 2, 5, high - top - 350, 6)
        s.brush(tone * 1.2)
    s.brush(tone).span(x - 420, x + 420, FRONT - 760, FRONT + 760, high - 10, high + 130)          # the car on top, with drums
    for y in (FRONT - 460, FRONT + 460):
        s.brush(tone * 1.2).tube(x, y, high + 250, 170, 560, 24, pitch=90)
    s.brush(tone * 0.95).span(x + 180, x + 400, FRONT - 700, FRONT - 380, high + 130, high + 380)
    for u in (-520, 520):                                                                           # the bridge
        s.brush(tone * 0.92).span(x + u - 70, x + u + 70, 960, 5560, high - 210, high + 90)
        s.brush(tone * 1.12).span(x + u - 96, x + u + 96, 955, 5565, high + 86, high + 112).span(x + u - 96, x + u + 96, 955, 5565, high - 232, high - 206)
        for y in range(1200, 5500, 420):
            s.span(x + u - 86, x + u + 86, y - 9, y + 9, high - 208, high + 88)
    for h in (150, 200):
        s.brush(0.34).span(x - 605, x - 600, 960, 5560, high + h, high + h + 5)
    for y in range(980, 5560, 305):
        s.span(x - 606, x - 600, y - 3, y + 3, high + 100, high + 204)
    s.brush(tone * 1.1)
    for y in (1010, 5500):
        s.span(x - 760, x + 760, y - 110, y + 110, high - 330, high - 200)
        for u in (-600, 600):
            s.tube(x + u, y, high - 372, 78, 60, 20, roll=90)
    # The cabin of whoever moves it, with a cold lamp
    s.brush(tone * 0.9).span(x + 590, x + 860, 1010, 1300, high - 560, high - 220).brush(0.62, 0.0)
    s.brush(*Painted.COLD_SPOT).span(x + 640, x + 810, 1003, 1012, high - 430, high - 330)


def shapes():
    """SM_Line_Works: everything that does not glow by itself"""
    r = random.Random(54)
    s, long = Works().brush(0.42), kit_long()
    near = -kit.TUNNEL_Y - 30
    s.span(0, long, near - 60, near, LOW, HIGH).span(0, long, FAR, FAR + 80, LOW, HIGH).span(0, long, near - 60, FAR + 80, LOW - 80, LOW).span(0, long, near - 60, FAR + 80, HIGH, HIGH + 80)
    kit.wall_x(s, -1, 60, near - 60, FAR + 80, LOW, HIGH, kit.HOLE)
    kit.wall_x(s, long - 60, long + 1, near - 60, FAR + 80, LOW, HIGH, kit.HOLE)
    s.brush(0.34).portal(-40, 130).portal(long - 130, long + 40)
    s.brush(0.36).beam(0, long)
    for x in range(1500, long, STEP):                                                       # what carries the line, and the frames of the hall
        s.brush(0.30).span(x - 90, x + 90, -110, 110, LOW, kit.TUNNEL_LOW + 4).span(x - 240, x + 240, -150, 150, -520, kit.TUNNEL_LOW + 3)
        for z in (-1300, -2500):
            s.span(x - 130, x + 130, -140, 140, z - 60, z + 60)
        s.brush(0.52).span(x - 60, x + 60, near - 2, near + 24, LOW, HIGH)
        s.brush(0.34).span(x - 70, x + 70, near, FAR, 2300, 2360).span(x - 70, x + 70, near, FAR, 2860, 2920)
        for k, y in enumerate(range(0, FAR - 200, 620)):                                    # lattice girders
            a, b = (2350, 2870) if k % 2 else (2870, 2350)
            s.brush(0.32).solid(*([(x - 22, y + v, a + w), (x + 22, y + v, a + w), (x + 22, y + 620 + v, b + w), (x - 22, y + 620 + v, b + w)] for v, w in ((-26, 0), (26, 24))))
        for y in (1010, 5560):                                                              # columns, each made of two with bars between them. Close to the train only their upper part, or they
            foot = 1130 if y < 2000 else LOW                                                # would hide everything once per second
            s.brush(0.38)
            for u in (-150, 150):
                s.span(x + u - 34, x + u + 34, y - 90, y + 90, foot, 2310)
            for z in range(foot + 200, 2200, 430):
                s.span(x - 150, x + 150, y - 60, y - 48, z, z + 46)
                if z + 436 < 2310:
                    s.solid(*([(x - 140, y - 60 + v, z + 40), (x - 110, y - 60 + v, z + 40), (x + 140, y - 60 + v, z + 436), (x + 110, y - 60 + v, z + 436)] for v in (0, 12)))
            s.brush(0.42).span(x - 260, x + 260, y - 150, y + 150, max(940, foot), 1080 if foot < 0 else 1210)
        s.brush(0.36).span(x - 100, x + 100, FAR - 90, FAR + 2, LOW, HIGH)
    for y in (1010, 5500):                                                                  # what the cranes drive on
        s.brush(0.40).span(0, long, y - 60, y + 60, 1076, 1100).span(0, long, y - 26, y + 26, 900, 1080).span(0, long, y - 14, y + 14, 1098, 1130).brush(0.36).span(0, long, y - 60, y + 60, 880, 904)
    x = 300.0
    while x < long - 900:                                                                   # panels on the near wall, seen through the small windows
        b = x + r.uniform(600, 1700)
        s.brush(r.uniform(0.44, 0.62)).span(x, min(b, long - 200) - 14, near - 1, near + r.uniform(5, 14), -140, r.choice((190, 260, 330)))
        x = b
    x = 200.0
    while x < long - 700:                                                                   # the wall at the back: bays, ducts and shutters
        b = x + r.uniform(500, 1300)
        z = LOW
        while z < HIGH - 300:
            t = z + r.uniform(700, 1900)
            s.brush(r.uniform(0.34, 0.50)).span(x, b - 30, FAR - r.uniform(20, 160), FAR + 1, z, min(t, HIGH) - 30)
            z = t
        x = b
    # The deck of the front row: rails, a railing towards the train, trusses below
    a, b = 700, long - 700
    s.brush(0.40).span(a, b, 2050, 4560, DECK - 60, DECK).brush(0.36).span(a, b, 2040, 2100, DECK - 330, DECK + 8).span(a, b, 4510, 4570, DECK - 330, DECK + 8)
    for y in (2960, 3640):
        s.brush(0.50).span(a, b, y - 16, y + 16, DECK - 1, DECK + 34)
    for x in range(a, b - 300, 330):
        s.brush(0.33).span(x - 10, x + 10, 2028, 2042, DECK - 326, DECK + 4)
    for h in (52, 106):
        s.brush(0.38).span(a, b, 2064, 2070, DECK + h, DECK + h + 6)
    for x in range(a + 4, b, 275):
        s.span(x - 3, x + 3, 2063, 2071, DECK, DECK + 110)
    for x in range(1500, long, STEP):
        s.brush(0.34).span(x - 110, x + 110, 2300, 2560, LOW, DECK - 50).span(x - 110, x + 110, 4060, 4320, LOW, DECK - 50).span(x - 160, x + 160, 2060, 4550, DECK - 420, DECK - 50)
    s.brush(0.34)
    for y in (4900, 5300):                                                                  # the walls of the channel on the floor
        s.span(400, long - 400, y - 30, y + 30, LOW, LOW + 190)

    for i, (x, kind, way) in enumerate(stations()):
        tone = 0.40 + 0.025 * (i * 3 % 4)
        if kind == 'pour':
            z = ladle(s, x, way, tone)
            crane(s, x, z, 0.36 + 0.02 * (i % 3))
            c = stream(x, way)[-1][0]                                                       # what catches it: a tub on wheels
            tub = bent((c, FRONT, 0), 0)
            s.brush(0.44).turned(tub, [(560, DECK + 210), (600, DECK + 230), (690, CATCH + 60), (780, CATCH + 62), (780, CATCH + 130), (650, CATCH + 131), (640, CATCH - 200)], 48)
            s.brush(0.50)
            for h in (DECK + 330, DECK + 520):
                s.turned(tub, [(630 + 0.12 * (h - DECK - 330), h), (680 + 0.12 * (h - DECK - 330), h + 8), (680 + 0.12 * (h - DECK - 330), h + 62), (636 + 0.12 * (h - DECK - 330), h + 70)], 48)
            s.brush(0.38).span(c - 760, c + 760, FRONT - 420, FRONT + 420, DECK + 120, DECK + 216)
            for u in (-600, -360, 360, 600):
                for y in (2960, 3640):
                    s.tube(c + u, y, DECK + 104, 72, 46, 20, roll=90)
            s.brush(0.34).span(c - 860, c - 750, FRONT - 40, FRONT + 40, DECK + 140, DECK + 190).span(c + 750, c + 860, FRONT - 40, FRONT + 40, DECK + 140, DECK + 190)
        else:
            z = ladle(s, x, 0, tone)
            for u in (-470, 470):                                                           # it stands on two blocks and is held at its pins
                s.brush(0.40).span(x + u - 130, x + u + 130, FRONT - 620, FRONT + 620, DECK, DECK + 300)
            for e in (-1, 1):
                y = FRONT + e * (R + 262)
                s.brush(0.38).solid([(x - 330, y - 80, DECK), (x + 330, y - 80, DECK), (x + 330, y + 80, DECK), (x - 330, y + 80, DECK)], [(x - 160, y - 80, z - 96), (x + 160, y - 80, z - 96), (x + 160, y + 80, z - 96), (x - 160, y + 80, z - 96)])
                s.brush(0.44).span(x - 220, x + 220, y - 96, y + 96, z - 150, z - 90)
            # Its lid hangs above it on chains, lit from below
            up = 560 + 160 * (i % 3)
            lid = bent((x, FRONT, up), (-4, 3, 5)[i % 3])
            s.brush(0.42).turned(lid, [(0.1, -40), (R - 60, -60), (R + 60, -20), (R + 60, 60), (R * 0.8, 150), (R * 0.30, 220), (R * 0.28, 330), (0.1, 331)], 48)
            s.brush(0.48)
            for k in range(10):
                t = math.tau * (k + 0.5) / 10
                q, w = math.cos(t), math.sin(t)
                s.solid(*([lid(f * q - e * w * 12, f * w + e * q * 12, h) for f, h in ((R * 0.30, 206), (R * 0.30, 262), (R - 20, 142), (R - 20, 78))] for e in (-1, 1)))
            for t in (0.5, 2.6, 4.7):
                p = lid((R - 60) * math.cos(t), (R - 60) * math.sin(t), 90)
                s.brush(0.36).path([p, (x + 40 * math.cos(t), FRONT + 40 * math.sin(t), 1500)], 11, 6, size=60)
            s.brush(0.40).span(x - 90, x + 90, FRONT - 90, FRONT + 90, 1480, 1660).tube(x, FRONT, 2010, 26, 720, 8)
            # A platform around its rim, with a stair of rungs. Somebody works here
            q = R + 330
            s.brush(0.40).turned(bent((x, FRONT, DECK + 240 - FOOT + 560), 0), [(q - 210, -14), (q, -14), (q, 0), (q - 210, 0), (q - 210, -14)], 48, arc=(0.53, 0.97))
            for k in range(23):
                t = math.tau * (0.53 + 0.44 * k / 22)
                s.brush(0.38).tube(x + (q - 8) * math.cos(t), FRONT + (q - 8) * math.sin(t), DECK + 240 - FOOT + 614, 3, 108, 6)
            for h in (608, 664):
                s.path([(x + (q - 8) * math.cos(t), FRONT + (q - 8) * math.sin(t), DECK + 240 - FOOT + h) for t in (math.tau * (0.53 + 0.44 * k / 44) for k in range(45))], 3, 5, size=60)
            for k in range(6):
                t = math.tau * (0.55 + 0.40 * k / 5)
                s.path([(x + (R + 40) * math.cos(t), FRONT + (R + 40) * math.sin(t), DECK + 240 - FOOT + 300), (x + (q - 20) * math.cos(t), FRONT + (q - 20) * math.sin(t), DECK + 240 - FOOT + 548)], 9, 6, size=60)

    # The rear row: vessels like pears, with their mouths towards the train
    for i, (x, lean) in enumerate(REARS):
        put, tone = rolled((x, REAR, -500), lean), 0.36 + 0.03 * (i * 5 % 4)
        s.brush(tone).turned(put, [(0.1, -1350), (640, -1330), (900, -1050), (1010, -600), (1030, 300), (930, 760), (REAR_MOUTH + 90, 1500), (REAR_MOUTH + 110, 1530), (REAR_MOUTH, 1535), (REAR_MOUTH - 10, 1200)], 56)
        s.brush(tone * 1.18)
        for h, q in ((-420, 1020), (-60, 1026), (330, 1026), (760, 930)):
            s.turned(put, [(q, h - 10), (q + 66, h), (q + 66, h + 88), (q, h + 98)], 56)
        s.turned(put, [(REAR_MOUTH + 100, 1420), (REAR_MOUTH + 180, 1428), (REAR_MOUTH + 170, 1530), (REAR_MOUTH + 60, 1540)], 48)
        for e in (-1, 1):
            u = x + e * 1290
            s.brush(tone).tube(x + e * 1180, REAR, -500, 190, 360, 24, pitch=90)
            s.brush(0.36).solid([(u - 150, REAR - 620, LOW), (u + 150, REAR - 620, LOW), (u + 150, REAR + 620, LOW), (u - 150, REAR + 620, LOW)], [(u - 150, REAR - 260, -330), (u + 150, REAR - 260, -330), (u + 150, REAR + 260, -330), (u - 150, REAR + 260, -330)])
            s.brush(0.42).tube(x + e * 1462, REAR, -500, 330, 70, 32, pitch=90)
        # The hood above takes the smoke
        w = 720 + 60 * (i % 3)
        s.brush(0.38).solid([(x - w, REAR - 1250, 1500), (x + w, REAR - 1250, 1500), (x + w, REAR + 200, 1500), (x - w, REAR + 200, 1500)], [(x - 330, REAR - 500, 2250), (x + 330, REAR - 500, 2250), (x + 330, REAR + 100, 2250), (x - 330, REAR + 100, 2250)])
        s.brush(0.42).span(x - w - 20, x + w + 20, REAR - 1270, REAR + 220, 1430, 1505).brush(0.36).tube(x, REAR - 200, 2900, 330, 1400, 24)

    for y, z, radius in ((1500, 1900, 95), (1760, 1740, 60), (4900, 1700, 150), (4700, -900, 110), (7900, 500, 190)):     # pipes along the hall
        s.brush(r.uniform(0.34, 0.5)).tube(long / 2, y, z, radius, long - 40, 20, pitch=90)
        for x in range(1500, long, STEP):
            s.span(x - 26, x + 26, y - radius - 16, y + radius + 16, z - radius - 14, z + radius + 14)
            s.span(x - 12, x + 12, y - 12, y + 12, z, 2310)
    # Moulds on the rails between the ladles, and lamps for whoever works at them
    for x, hot in moulds():
        s.brush(0.42).solid(*([(x - a, FRONT - 1.5 * a, z), (x + a, FRONT - 1.5 * a, z), (x + a, FRONT + 1.5 * a, z), (x - a, FRONT + 1.5 * a, z)] for z, a in ((DECK + 110, 150), (DECK + 640, 128))))
        s.brush(0.36).span(x - 190, x + 190, FRONT - 390, FRONT + 390, DECK + 60, DECK + 116)
    for x in range(1500 + 420, long - 1000, STEP):
        s.brush(*Painted.COLD_SPOT).span(x - 34, x + 34, 2096, 2110, DECK + 300, DECK + 318).brush(0.36).span(x - 5, x + 5, 2100, 2110, DECK, DECK + 330).span(x - 42, x + 42, 2090, 2116, DECK + 318, DECK + 326)
        s.brush(*Painted.COLD_SPOT).span(x - 60, x + 60, 5460, 5474, 820, 838)
    s.brush(0.30)
    for x in range(4600, long - 1000, 6600):                                                # hooks on chains
        s.tube(x, 1250, 1400, 9, 1840, 8).span(x - 60, x + 60, 1220, 1280, 380, 500).tube(x, 1250, 330, 26, 110, 12)
    return s


def moulds():
    """(x, how hot) of what was filled a while ago"""
    r, found = random.Random(7), []
    taken = [x + 1100 * way for x, kind, way in stations() if kind == 'pour'] + [x for x, kind, _ in stations() if kind == 'full']
    for k, x in enumerate(range(1000, kit_long() - 900, 760)):
        if all(abs(x - v) > 1350 for v in taken):
            found.append((x, 0.25 + 0.5 * r.random()))
    return found


def kit_long():
    """How long the hall is"""
    return 26400


MIST = (0.0120, 0.0082, 0.0064), (0.0150, 0.0108, 0.0080), (0.0230, 0.0072, 0.0020), 11000         # in front of light, away from it, below, and how far one sees


# --- What glows -----------------------------------------------------------------------------------------------------------

class Glow(Works):
    """Raw vertex colors: kind, a random number, how hot"""

    def hot(self, kind, heat):
        self.marks.append((len(self.parts), kind ** (1 / 2.2) if kind else 0.0, heat))        # mesh() of Painted makes it the number again
        return self


def molten():
    """SM_Line_Works_Molten"""
    s = Glow()
    c = math.cos(math.radians(LEAN))
    for x, kind, way in stations():
        if kind == 'full':
            s.hot(POOL, 0.9).disc(x, FRONT, DECK + 240 - FOOT + TOP - 130, R - WALL + 4, R - WALL + 4)
            continue
        a, line, half = lip(x, way), stream(x, way), (R - WALL) / c
        s.hot(POOL, 1.0).disc(a[0] - way * (half + 130), FRONT, a[2] - 6, half, R - WALL - 30)
        s.span(a[0] - way * 330, a[0] + way * 4, FRONT - 92, FRONT + 92, a[2] - 30, a[2] - 4)                    # over the lip
        s.hot(FALL, 1.0)
        n = len(line)
        rings = [(p, 112 - 52 * min(1.0, 2.2 * i / n), 60 + 4 * math.sin(i * 1.9)) for i, p in enumerate(line)]
        rings[0] = ((line[0][0] - way * 26, line[0][1], line[0][2] - 16), 98, 24)

        def build(m, error, rings=rings, way=way):
            sides, vertices, normals, triangles = 20, [], [], []
            for i, (p, wide, deep) in enumerate(rings):
                for j in range(sides + 1):
                    t = math.tau * j / sides
                    vertices.append((p[0] + way * deep * math.cos(t), p[1] + wide * math.sin(t), p[2]))
                    normals.append(kit_lib.unit((way * math.cos(t) / deep, math.sin(t) / wide, 0.0)))
                    if i and j:
                        d = i * (sides + 1) + j
                        triangles += [(d - sides - 2, d - sides - 1, d), (d - sides - 2, d, d - 1)]
            kit_lib.append_buffers(m, vertices, normals, triangles)

        s.parts.append((1000.0, build))
        s.hot(POOL, 1.0).disc(line[-1][0], FRONT, CATCH, 650, 650)
    for i, (x, lean) in enumerate(REARS):
        put = rolled((x, REAR, -500), lean)
        s.hot(POOL, 0.35 if i % 3 == 1 else 0.95).turned(put, [(0.1, 1300), (REAR_MOUTH - 4, 1230)][::-1], 40)
    s.hot(COOL, 0.8)                                                                        # channels on the floor
    s.span(600, kit_long() - 600, 4930, 5270, LOW - 1, LOW + 40)
    for x, heat in moulds():
        s.hot(COOL, heat).span(x - 108, x + 108, FRONT - 166, FRONT + 166, DECK + 600, DECK + 646)
    return s


def sparks():
    """Where sparks fly: (place, how high, how many)"""
    r = random.Random(3)
    places = []
    for x, kind, way in stations():
        if kind == 'pour':
            a, b = stream(x, way)[-1], stream(x, way)[0]
            places += [(a, 1.0, 150), (b, 0.3, 24)]
    for i, (x, lean) in enumerate(REARS):
        if i % 3 == 0:
            places.append((mouth(x, lean), 0.7, 60))
    return places, r


def spark_mesh(places, r):
    vertices, normals, triangles, colors = [], [], [], []
    for (x, y, z), power, count in places:
        for _ in range(count):
            u, v = r.random(), r.random()
            first = len(vertices)
            for side in (-1, 0, 1):                                                          # the middle one is its point
                vertices.append((x + 2.0 * side, y, z + 3.0 * (side == 0)))
                normals.append((0.0, -1.0, 0.0))
                colors.append((u, v, (side + 1) / 2, power))
            triangles.append((first, first + 2, first + 1))
    m = unreal.new_object(unreal.DynamicMesh)
    kit_lib.append_buffers(m, vertices, normals, triangles)
    unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list([unreal.LinearColor(*c) for c in colors]))
    return m


class Sparks:
    """What static_mesh() needs of a shape"""

    def __init__(self):
        self.parts = [(1000.0, None)]

    def mesh(self, error=0.0, meters=False):
        return spark_mesh(*sparks())

    def separate(self):
        return []


# --- Materials ----------------------------------------------------------------------------------------------------------------

HEAT = (1.0, 0.33, 0.062)

# The light of what glows on everything around it, and in the mist between it and the eye. Both are exact enough for a short upright line, and cheaper than one real lamp
HEAT_LIGHT = '''
#define WORKS_HEAT(AT, LOW_, TOP_, POWER) { float3 l = float3(AT, clamp(Pos.z, LOW_, TOP_)) - Pos; float l2 = dot(l, l) + 30000.0; warm += POWER * saturate(0.12 + 0.88 * dot(n, l) * rsqrt(l2)) * exp(-l2 / 1.4e7) / (1.0 + l2 / 3.2e5); float go = clamp(dot(AT - eye.xy, dir.xy) / max(dot(dir.xy, dir.xy), 0.001), 0.0, dist); float3 p = eye + go * dir; p -= float3(AT, clamp(p.z, LOW_, TOP_)); float h2 = dot(p, p); haze += POWER * exp(-go / 7000.0) * (0.72 / (1.0 + h2 / 7.0e4) + 0.28 / (1.0 + h2 / 9.0e5)); }
float3 eye = Pos - ray;
float warm = 0.0, haze = 0.0;
LINES
'''


def heat_changes():
    """For in_other_mist() of build_kit_line.py"""
    lines = ''.join(f'WORKS_HEAT(float2({x:.0f}.0, {y:.0f}.0), {a:.1f}, {b:.1f}, {power:.2f})\n' for x, y, a, b, power in lights())
    return (('if (Paint.b > 0.9)\n{', HEAT_LIGHT.replace('LINES', lines) + f'color += shade * {float3([0.62 * v for v in HEAT])} * warm;\nif (Paint.b > 0.9)\n{{'),
            ('return lerp(color, MaglevMist(dir), t);', f'return lerp(color, MaglevMist(dir), t) + {float3([0.085 * v for v in HEAT])} * haze;'))


MOLTEN = '''
float3 n = normalize(Normal);
float3 ray = Parameters.WorldPosition_CamRelative;
float dist = max(length(ray), 1.0);
float t = ResolvedView.GameTime;
float hot = Paint.b;
float3 color;
if (Paint.r > 0.3 && Paint.r < 0.8)
{
    // It falls: streaks that run down with it, faster and faster, thin dark skins on them, and its rim cools first
    float run = sqrt(max(LIP - Pos.z, 0.0)) * 0.036 - 0.62 * t;
    float2 at = float2(0.0021 * (Pos.y + Pos.x), 0.42 * run);
    float a = Texture2DSample(Clouds, CloudsSampler, at).r, b = Texture2DSample(Clouds, CloudsSampler, at * float2(3.1, 1.7) + 0.37).g;
    float face = saturate(-dot(n, ray) / dist);
    hot = saturate(0.34 + 0.58 * face + 1.7 * (a - 0.5) + 1.1 * (b - 0.5));
}
else if (Paint.r < 0.3)
{
    // A surface: skins drift on it, and between them it is bright
    float2 at = (abs(n.z) > 0.5 ? Pos.xy : Pos.xz) / 2400.0 + Paint.g * 7.0;
    float2 push = Texture2DSample(Clouds, CloudsSampler, at * 0.7 + float2(0.006, 0.004) * t).rg - 0.5;
    float a = Texture2DSample(Clouds, CloudsSampler, at + 0.30 * push + float2(-0.010, 0.007) * t).b;
    float b = Texture2DSample(Clouds, CloudsSampler, 2.7 * at + 0.40 * push + float2(0.009, 0.013) * t).r;
    float crack = 1.0 - saturate(abs(a + 0.5 * b - 0.75) / 0.085);
    hot = saturate(hot * (0.36 + 0.62 * crack * crack + 1.1 * (b - 0.5)));
}
else
{
    float a = Texture2DSample(Clouds, CloudsSampler, Pos.xy / 900.0 + float2(0.02 * t, 0.0)).g;
    hot *= saturate(0.55 + 1.6 * (a - 0.35));
}
// From dark red over orange to nearly white
color = float3(2.3, 0.52, 0.055) * hot * hot + float3(4.6, 2.5, 0.75) * pow(hot, 7.0) + float3(0.22, 0.022, 0.002) * saturate(3.0 * hot);
return color * exp(-dist / 16000.0) + MIST_WARM * (1.0 - exp(-dist / 12000.0));
'''

# Thrown up from where it lands. Every spark starts again after its own time, somewhere else
SPARKS = '''
float2 own = Paint.rg;
float life = lerp(1.1, 2.3, own.y);
float age = ResolvedView.GameTime / life + own.x * 7.31;
float turn = floor(age);
age = frac(age) * life;
float4 dice = frac(sin((turn * 0.731 + own.xyxy * float4(1.0, 1.7, 2.3, 3.1) + float4(0.0, 0.31, 0.57, 0.83)) * float4(127.1, 311.7, 269.5, 183.3)) * 43758.5453);
float power = Paint.a;
float around = 6.2831853 * dice.x, up = lerp(320.0, 900.0, dice.y * dice.y) * power, out_ = lerp(60.0, 430.0, dice.z) * power;
float3 v = float3(cos(around) * out_, sin(around) * out_, up);
float3 at = v * age - float3(0.0, 0.0, 330.0 * age * age);
float3 speed = v - float3(0.0, 0.0, 660.0 * age);
float3 side = normalize(cross(speed, Seen) + 0.0001);
Hot = saturate(1.0 - age / life);
float which = Paint.b * 2.0 - 1.0;
return at + side * 2.4 * (0.5 + Hot) * which + speed * 0.05 * (1.0 - abs(which));
'''


def molten_material(name, mist):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    code = MOLTEN.replace('LIP', f'{lip(0, 1)[2] + 10:.1f}').replace('MIST_WARM', float3(mist))
    color = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=through_vertex(node, unreal.MaterialExpressionLocalPosition, 100),
                   Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 300), ''), Paint=vertex_paint(node), Clouds=noise_texture(node))
    return finish_unlit(mat, color, name)


def spark_material(name):
    kinds = unreal.CustomMaterialOutputType
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    hot = unreal.CustomOutput()
    hot.set_editor_property('output_name', 'Hot')
    hot.set_editor_property('output_type', kinds.CMOT_FLOAT1)
    paint = node(unreal.MaterialExpressionVertexColor, -1200, 500)
    both = node(unreal.MaterialExpressionAppendVector, -900, 500)
    if not (mel.connect_material_expressions(paint, '', both, 'A') and mel.connect_material_expressions(paint, 'A', both, 'B')):
        raise RuntimeError(f'{name}: the numbers of the sparks were not connected')
    moved = custom(node, SPARKS, kinds.CMOT_FLOAT3, [hot], Paint=(both, ''),
                   Seen=(node(unreal.MaterialExpressionWorldPosition, -1200, 150, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), ''))
    passed = node(unreal.MaterialExpressionVertexInterpolator, -200, 300)
    if not mel.connect_material_expressions(moved, 'Hot', passed, '') or not mel.connect_material_property(moved, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f'{name}: the way of the sparks was not connected')
    color = custom(node, 'return float3(3.4, 0.95, 0.13) * Hot + float3(5.6, 3.4, 1.15) * Hot * Hot * Hot;', kinds.CMOT_FLOAT3, Hot=(passed, ''))
    return finish_unlit(mat, color, name)
