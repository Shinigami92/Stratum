"""What the controls of every region look like: shapes, colors and wear. build_kit_controls.py makes meshes and materials from it. Units are cm.
Plain Python without `unreal`, so that it can be checked outside the editor.

Fixed for every family, because the game code, the maps and the tests rely on it. Everything is mounted on a wall at x = 0 and looks along +X:
    button       touched at x 13, round, radius 8 around the origin. Fits into 26 x 34
    lever        turns around the Y axis through the origin, 45 degrees up to 45 down. Held between 26 and 40 from there. Its base fits into 30 x 50
    crank        turns around the X axis through the origin. Rim at radius 27 and x 24, knob above the axis from x 27 to 40
    chain        a bar along Y through the origin, 27 wide. It is pulled down by up to 40 out of a sleeve whose lower rim is 45 above it

The pilot lamp is the common sign of everything one can use: Cast.eye(), warm glass under a lid. To the left of a lever, above a button, in the hub of a crank,
in the middle of a chain handle.
"""
import math

from control_cast import BRASS, GLASS, GRIP, IRON, PAINT, RUBBER, SECOND, STEEL, X, Y, Z, Cast, add, arc, round_rect

DOWN = (0.0, 0.0, -1.0)


def polar(r, degrees, y=0.0):
    """On the plane a lever swings in, 0 is straight out of the wall."""
    a = math.radians(degrees)
    return r * math.cos(a), y, r * math.sin(a)


def around(r, degrees, x):
    """On a wheel, 0 is up."""
    a = math.radians(degrees)
    return x, r * math.sin(a), r * math.cos(a)


def to_hand(start, end, most=1.0):
    """Wear that grows along the arm of a lever."""
    return lambda p: most * min(max((p[0] - start) / (end - start), 0.0), 1.0)


# --- Pieces that several families use -----------------------------------------------------------------

def quadrant(s, r0, r1, a0, a1, y0, y1, n=22, **more):
    """A flat piece of a ring that stands on its edge, beside the arm of a lever. `r1`: a number or a function of the step."""
    n = n if s.detail == 0 else max(6, round(n * s.sides))
    outer = r1 if callable(r1) else lambda i: r1
    loops = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        loops.append([polar(r0, a, y0), polar(outer(i), a, y0), polar(outer(i), a, y1), polar(r0, a, y1)])
    return s.loft(loops, size=min(abs(y1 - y0), 1.4), solid=None, **more)


def blade(s, stations, kind=IRON, cut=0.4, **more):
    """A forged bar along X. `stations`: x, half height, half thickness, and how far its middle is moved up."""
    loops = []
    for x, h, t, *up in stations:
        z, c = up[0] if up else 0.0, min(cut, 0.6 * h, 0.6 * t)
        loops.append([(x, a, z + b) for a, b in ((t, h - c), (t - c, h), (c - t, h), (-t, h - c), (-t, c - h), (c - t, -h), (t - c, -h), (t, c - h))])
    way = [st[0] for st in stations]
    return s.loft(loops, kind=kind, size=2.0, uvs=lambda i, j: (1.6 * j, way[i]), **more)


def grip(s, axis_at, axis, profile, sides=16, touch=0.85, **more):
    return s.lathe(axis_at, axis, profile, sides, kind=GRIP, touch=touch, size=4.0, **more)


def into_wall(s, y, z0, z, r, x=3.6, kind=IRON, bend=3.0, flange=1.6, nut=True, bolts=0, sides=12, nut_kind=None):
    """A pipe that comes down from z0 and goes into the wall at z."""
    s.conduit([(x, y, z0), (x, y, z), (-1.5, y, z)], r, bend, sides, kind=kind)
    if flange:
        s.lathe((0, y, z), X, [(flange * r + 0.4, 0), (flange * r + 0.4, 0.5), (flange * r, 0.75), (r + 0.05, 0.75)], 16, kind=kind, size=1.0)
        for i in range(bolts):
            a = math.tau * (i + 0.5) / bolts
            s.bolt((0.6, y + (flange * r - 0.35) * math.cos(a), z + (flange * r - 0.35) * math.sin(a)), r=0.4, washer=False)
    if nut:
        s.lathe((x, y, z0 - 0.6), DOWN, [(1.55 * r, 0), (1.7 * r, 0.2), (1.7 * r, 1.5), (1.55 * r, 1.7)], 6, kind=nut_kind or kind, size=1.6)
        s.lathe((x, y, z0 - 2.3), DOWN, [(1.3 * r, 0), (1.3 * r, 0.8), (r + 0.05, 0.95)], 12, kind=nut_kind or kind, size=1.0)
    return s


def clip(s, at, r, y=1.0, kind=STEEL):
    """Holds a cable on the plate behind it. `at`: the middle of the cable."""
    if s.detail:
        return s
    x, cy, cz = at
    s.prism([(-r - 1.1, -0.45), (r + 0.35, -0.45), (r + 0.35, 0.45), (-r - 1.1, 0.45)], x - r - 0.05, x + r + 0.22, at=(0, cy, cz), chamfer=0.12, kind=kind)
    return s.screw((x - r + 0.35, cy - y * (r + 0.75), cz), r=0.3)


def link(s, at, high, wide, r, flat, kind=STEEL, sides=6, **more):
    """One link of a chain, standing upright. `flat`: turned by 90 degrees."""
    n = 5 if s.detail == 0 else 3
    half, q = high / 2 - wide / 2, wide / 2 - r
    row = [(q * math.cos(math.pi * k / n), half + q * math.sin(math.pi * k / n)) for k in range(n + 1)]
    row += [(-q * math.cos(math.pi * k / n), -half - q * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return s.path([(at[0], at[1] + u, at[2] + v) if flat else (at[0] + u, at[1], at[2] + v) for u, v in row], r, sides, closed=True, kind=kind, size=2.0, **more)


def rim(s, r, x, thick, n=48, kind=IRON, sides=10, swell=0.0, waves=12, **more):
    """`swell`: it gets thicker and thinner `waves` times, so that wet hands do not slip."""
    n = n if s.detail == 0 else max(20, round(n * s.sides))
    swell = swell if s.detail < 2 else 0.0
    radii = [thick + swell * math.cos(math.tau * waves * i / n) for i in range(n)]
    return s.path([around(r, 360 * i / n, x) for i in range(n)], radii, sides, closed=True, up=X, kind=kind, size=99.0, **more)


def spokes(s, number, r0, r1, x0, x1, thick, bow=26.0, section=None, kind=IRON, start=45.0, sides=8, **more):
    """Curved ones. Straight ones in a ring look like a sign."""
    n = 7 if s.detail == 0 else 4 if s.detail == 1 else 2
    for k in range(number):
        a = start + 360 * k / number
        points = [around(r0 + (r1 - r0) * t, a + bow * math.sin(math.pi * t) * 0.55 + bow * t * 0.5, x0 + (x1 - x0) * t * t * (3 - 2 * t)) for t in (i / n for i in range(n + 1))]
        radii = [thick * (1.25 - 0.45 * math.sin(math.pi * min(i / n * 1.15, 1.0))) for i in range(n + 1)]
        s.path(points, radii, sides, section=section, up=X, kind=kind, size=99.0, touch=lambda p: 0.45 * max((math.hypot(p[1], p[2]) - 15) / 12, 0.0), **more)
    return s


def knob(s, profile, kind=GRIP, collar=STEEL, sides=14, z=27.0):
    """The part of a crank that one holds, on a bolt through the rim."""
    s.lathe((22.4, 0, z), X, [(1.5, 0), (1.5, 0.9), (1.1, 1.2)], 6, kind=STEEL, size=2.0)
    s.lathe((25.4, 0, z), X, [(2.5, 0), (2.7, 0.3), (2.7, 0.9), (2.4, 1.2)], sides, kind=collar, touch=0.5, size=2.0)
    grip(s, (0, 0, z), X, profile, sides, touch=0.9)
    return s.lathe((38.9, 0, z), X, [(1.35, 0), (1.35, 0.6), (0.9, 0.95), (0.3, 1.05)], 10, kind=collar, touch=0.7, size=1.5)


def ratchet(s, r, x0, x1, teeth=12, kind=STEEL, **more):
    """One tooth for every click of StratumCrank.cpp."""
    if s.detail >= 2:
        return s.lathe((x0, 0, 0), X, [(r - 0.5, 0), (r - 0.5, x1 - x0)], 12, kind=kind, size=3.0)
    outline = []
    for i in range(teeth):
        a = 360 * i / teeth
        outline += [around(r - 1.5, a, 0)[1:], around(r - 0.6, a + 14, 0)[1:], around(r, a + 27, 0)[1:]]
    return s.prism(outline, x0, x1, kind=kind, chamfer=0.2, size=3.0, **more)


def pawl(s, x, r, z=17.0, y=-6.5, kind=STEEL):
    """Rests on the ratchet from the side."""
    s.lathe((2, y, z), X, [(1.7, 0), (1.7, x - 1.2)], 10, kind=IRON, size=2.0)
    s.lathe((x + 0.8, y, z), X, [(1.9, 0), (1.9, 0.9), (1.5, 1.2), (0.9, 1.2)], 6, kind=STEEL, size=1.5)
    tip = around(r - 0.35, -4, x)
    s.path([(x, y, z), (x, (y + tip[1]) / 2 - 0.9, (z + tip[2]) / 2 + 0.6), tip], [1.45, 1.15, 0.6], section=[(-1, -0.62), (1, -0.62), (1, 0.62), (-1, 0.62)], up=X, kind=kind, grease=0.6, size=1.5)
    return s


# --- Stratum 1, the shaft: cast iron with old enamel, a grip wrapped with cord ----------------------------

def shaft_plate(s, z0, z1, half, x=2.0, bolts=0.95):
    s.plate(-half, half, z0, z1, 0, x, r=2.6, chamfer=0.55, fine=4.2)
    return s


def shaft_lever_base(s):
    shaft_plate(s, -21, 25, 13)
    for i, (y, z) in enumerate(((10.3, 21.6), (-10.3, 21.6), (-10.3, -17.6), (10.3, -17.6))):
        s.bolt((2.0, y, z), r=1.15 if i == 2 else 0.95, kind=BRASS if i == 2 else STEEL)         # one was replaced by what somebody had
    # The housing: two halves with the slot between them
    outline = [(1.6, -14.4)] + arc(0, 0, 12.4, -62, 62, max(6, round(16 * s.sides))) + [(1.6, 14.4)]
    for y0, y1 in ((2.0, 6.0), (-6.0, -2.0)):
        s.side(outline, y0, y1, chamfer=0.4)
        quadrant(s, 10.9, 13.1, -64, 64, *((5.5, 6.9) if y0 > 0 else (-6.9, -5.5)), n=18)
        out = 1 if y0 > 0 else -1
        s.lathe((0, 5.8 * out, 0), (0, out, 0), [(5.4, 0), (5.4, 1.0), (4.9, 1.5), (3.2, 1.5)], 18, size=3.0)
        s.lathe((0, 7.0 * out, 0), (0, out, 0), [(2.2, 0), (2.2, 1.0), (1.8, 1.4)], 12, kind=STEEL, grease=0.7, size=2.0)
        for a in (-38, 0, 38):
            s.bar(polar(4.6, a, 6.3 * out), polar(11.4, a, 6.3 * out), 1.5, 0.9, up=polar(1, a + 90), chamfer=0.2)
        quadrant(s, 11.9, 12.75, -57, 57, *((1.75, 2.75) if y0 > 0 else (-2.75, -1.75)), n=18, kind=STEEL, touch=0.75, grease=0.35)
    s.side([(1.6, -10)] + arc(0, 0, 6.4, -60, 60, 8) + [(1.6, 10)], -2.1, 2.1, chamfer=0, kind=IRON, grease=0.9)
    for q in (-1, 1):                               # stops
        s.side([(1.6, q * 8), (4.1, q * 6.3), (7.3, q * 10.2), (5.8, q * 11.2), (1.6, q * 14)], -2.1, 2.1, chamfer=0.1, kind=IRON)
        s.box(-0.75, 0.75, -1.6, 1.6, -1.1, 1.1, chamfer=0.25, kind=RUBBER, at=polar(9.9, q * 55.5), size=1.4)
    s.eye((2.0, 9.6, 13.4), high=1.0, kind=PAINT)
    # The wire of the lamp goes down beside the housing and leaves with the pipe
    s.conduit([(3.0, 9.6, 10.8), (3.0, 9.6, -8.5), (3.0, 3.0, -14.6)], 0.5, 1.8, 6, kind=RUBBER)
    clip(s, (3.0, 9.6, 5.6), 0.5)
    clip(s, (3.0, 9.6, -4.6), 0.5)
    into_wall(s, 0, -13.6, -24.2, 1.45, x=3.8, bolts=4)
    # A crack somebody closed with a strap
    s.bar((2.1, -11.9, -4.5), (2.1, -7.6, -12.8), 2.6, 0.7, up=X, kind=IRON, chamfer=0.12)
    s.weld([(2.2, -10.7, -4.0), (2.2, -6.8, -11.8)], 0.32)
    s.weld([(2.2, -13.0, -5.2), (2.2, -8.8, -13.4)], 0.32)


def shaft_lever_handle(s):
    wear = to_hand(15, 27, 0.8)
    blade(s, ((2.0, 2.5, 1.3), (9, 2.2, 1.25), (16, 1.75, 1.15), (22.4, 1.45, 1.15)), touch=wear, grease=lambda p: 0.9 if p[0] < 10 else 0.0)
    s.lathe((20.6, 0, 0), X, [(1.9, 0), (2.15, 0.3), (2.15, 2.1), (1.8, 2.5)], 14, kind=IRON, touch=0.4)
    for i in range(5):                              # wire around the end of the arm
        s.lathe((18.1 + 0.44 * i, 0, 0), X, [(1.85, 0), (2.03, 0.12), (2.03, 0.3), (1.85, 0.42)], 12, kind=STEEL, touch=0.3, size=0.5)
    fork(s, 22.0, 0.95, IRON, [(1.75, -5.8), (1.9, -5.0), (2.0, -2.0), (2.0, 2.0), (1.9, 5.0), (1.75, 5.8)], [(1.9, 0), (2.2, 0.3), (2.2, 1.7), (1.7, 2.2), (0.4, 2.3)])


def shaft_button(s):
    s.plate(-13, 13, -17, 17, 0, 1.6, r=2.4, chamfer=0.45, fine=4.0)
    s.plate(-9.4, 9.4, -13.0, 11.0, 1.4, 4.8, r=3.4, chamfer=0.6, fine=4.0, taper=0.7)
    for i, (y, z) in enumerate(((10.8, 14.6), (-10.8, 14.6), (-10.8, -14.6), (10.8, -14.6))):
        s.bolt((1.6, y, z), r=0.85)
    s.lathe((4.6, 0, 0), X, [(10.0, 0), (10.0, 1.0), (9.6, 3.6), (9.2, 4.2), (8.5, 4.2), (8.2, 3.6), (8.2, 0.4)], 28, size=4.0)
    for a in (45, 135, 225, 315):                   # ribs that hold the collar
        s.bar(add((4.6, 0, 0), (0, 9.3 * math.cos(math.radians(a)), 9.3 * math.sin(math.radians(a)))),
              add((4.6, 0, 0), (0, 11.6 * math.cos(math.radians(a)), 11.6 * math.sin(math.radians(a)))), 1.0, 3.6, up=X, size=1.0)
    s.lathe((5.0, 0, 0), X, [(3.4, 0), (3.4, 4.0)], 14, kind=STEEL, grease=0.7, size=3.0)
    cap = lambda p: 1.0 if p[0] > 12 else 0.45
    s.lathe((0, 0, 0), X, [(7.0, 8.4), (7.5, 8.9), (7.5, 11.2), (7.1, 12.0), (6.0, 12.6), (4.0, 12.95), (0.3, 13.0)], 28, disc=True, kind=STEEL, touch=cap)
    s.eye((1.6, 0, 13.7), high=0.6, kind=PAINT)
    into_wall(s, 0, -14.4, -20.4, 1.15, x=2.9, bend=2.4)


def shaft_crank_base(s):
    s.plate(-21, 21, -21, 20, 0, 2.2, r=4, chamfer=0.6, fine=5.0)
    for i, (y, z) in enumerate(((17.6, 16.6), (-17.6, 16.6), (-17.6, -17.6), (17.6, -17.6))):
        s.bolt((2.2, y, z), r=1.25)
    s.lathe((2.0, 0, 0), X, [(15.4, 0), (15.0, 1.6), (13.6, 6.4), (12.4, 8.6), (10.6, 9.6), (7.4, 9.8)], 28, size=9.0, fine=5.0)
    for a in range(15, 360, 45):                    # ribs over the bell
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.path([(2.4, 16.4 * c, 16.4 * d), (8.6, 13.9 * c, 13.9 * d), (11.4, 11.8 * c, 11.8 * d), (11.8, 7.6 * c, 7.6 * d)], 1.0, section=[(-0.55, -1), (0.55, -1), (0.55, 0.7), (0.3, 1), (-0.3, 1), (-0.55, 0.7)], up=(0.7, c, d), size=1.4)
    s.lathe((11.6, 0, 0), X, [(7.0, 0), (7.0, 1.4), (6.4, 2.0), (4.4, 2.0)], 18, kind=PAINT)
    for a in range(0, 360, 60):
        s.bolt((13.0, 5.6 * math.cos(math.radians(a)), 5.6 * math.sin(math.radians(a))), r=0.5, washer=False)
    s.lathe((13.0, 0, 0), X, [(2.7, 0), (2.7, 14.2)], 14, kind=STEEL, grease=0.6)
    s.eye((26.4, 0, 0), high=0.5, kind=STEEL)
    pawl(s, 16.2, 10.2)
    # Where it goes on into the wall
    s.plate(-7.4, 7.4, -42, -18, 0, 9.4, r=2.2, chamfer=0.7, fine=5.0, taper=0.6)
    for y in (-5.0, 5.0):
        s.box(9.2, 10.2, y - 0.6, y + 0.6, -39.5, -21, chamfer=0.25, size=0.9)
    for z in (-38.5, -31.5, -24.5):
        s.rivet((9.4, 0, z), r=0.8)
    into_wall(s, 0, -41.4, -46.4, 2.3, x=4.6, bend=2.5, flange=1.5, nut=False)


def shaft_crank_wheel(s):
    rim(s, 27, 24, 1.7, touch=0.52, sides=12)
    spokes(s, 4, 4.6, 26, 21.0, 23.8, 1.15, section=[(-1.5, -0.5), (-1.3, -0.75), (1.3, -0.75), (1.5, -0.5), (1.5, 0.5), (1.3, 0.75), (-1.3, 0.75), (-1.5, 0.5)])
    s.lathe((14.8, 0, 0), X, [(2.95, 0), (6.0, 0), (6.0, 3.6), (5.4, 4.2), (5.2, 9.6), (4.6, 10.8), (3.0, 10.8), (2.95, 10.0)], 20, kind=IRON, size=5.0)
    s.bolt((19.0, 0, -5.4), DOWN, r=0.7, washer=False)
    ratchet(s, 10.2, 15.2, 17.2, touch=0.3, grease=0.5)
    s.lathe((22.2, 0, 27), X, [(2.6, 0), (2.8, 0.4), (2.8, 3.0), (2.5, 3.4)], 14, kind=IRON, touch=0.6, size=3.0)
    knob(s, [(1.9, 26.6), (2.1, 27.4), (2.3, 31), (2.25, 35), (2.05, 38), (1.7, 39.0)])


# --- Stratum 2, the works: open, heavy, rusty, hands have polished the steel -----------------------------------

def works_lever_base(s):
    s.plate(-14, 14, -22, 25, 0, 2.4, r=0.8, corner=1, chamfer=0.5, fine=4.2, kind=IRON)
    for y in (-12.7, 12.7):                         # a rim around the plate
        s.box(2.2, 4.0, y - 1.2, y + 1.2, -21.6, 24.6, chamfer=0.35, kind=PAINT)
    for z in (-20.7, 23.7):
        s.box(2.2, 3.7, -11.6, 11.6, z - 1.2, z + 1.2, chamfer=0.35, kind=PAINT)
    for y, z in ((8.6, 20.0), (-8.6, 20.0), (-8.6, -17.2), (8.6, -17.2)):
        s.bolt((2.4, y, z), r=1.4, long=1.6)
    # Two toothed arcs, the arm swings between them and its latch falls into the teeth
    teeth = lambda i: 13.4 if i % 2 else 12.3
    for y0, y1 in ((1.9, 3.7), (-3.7, -1.9)):
        quadrant(s, 9.4, teeth if s.detail < 2 else 12.8, -58, 58, y0, y1, n=44, kind=IRON, touch=0.55, grease=0.3)
        for q in (-1, 1):
            foot = [(2.2, q * 17.4), (2.2, q * 7.4), (4.4, q * 8.4), (6.3, q * 10.9), (5.7, q * 12.4), (4.2, q * 14.4)]        # the latch passes above it
            s.side(foot, *((y0 - 0.1, y1 + 0.9) if y0 > 0 else (y0 - 0.9, y1 + 0.1)), chamfer=0.35, kind=PAINT)
            out = 1 if y0 > 0 else -1
            s.bolt((4.5, out * 4.6, q * 11.2), (0, out, 0), r=0.9, long=0.7)
        out = 1 if y0 > 0 else -1
        s.side([(2.2, -7.4), (2.2, 7.4), (5.6, 4.2), (6.6, 0), (5.6, -4.2)], *((2.0, 5.6) if out > 0 else (-5.6, -2.0)), chamfer=0.5, kind=PAINT)
        s.lathe((1.6, 5.5 * out, 0), (0, out, 0), [(3.1, 0), (3.1, 0.8), (2.4, 1.3), (1.2, 1.3), (1.0, 2.0), (0.5, 2.2)], 14, kind=STEEL, grease=0.8, size=2.0)
    for q in (-1, 1):                               # stops
        s.path([polar(11.0, q * 53, -3.9), polar(11.0, q * 53, 3.9)], 0.95, 10, kind=STEEL, touch=0.3)
    s.box(2.4, 5.0, 6.6, 12.0, 8.6, 17.6, chamfer=0.5, kind=PAINT)
    s.eye((5.0, 9.3, 13.2), high=0.4, kind=IRON)
    s.conduit([(3.4, 9.3, 9.0), (3.4, 9.3, 0), (3.4, 9.3, -12), (3.4, 4.0, -15.4)], 0.65, 2.0, 7, kind=RUBBER)
    # The rod to whatever it switches, with a turnbuckle
    s.box(2.4, 5.6, -11.0, -7.0, 2.4, 6.4, chamfer=0.4, kind=IRON)
    s.path([(4.4, -9.0, 4), (4.4, -9.0, -5.4)], 0.85, 10, kind=STEEL, grease=0.4)
    s.lathe((4.4, -9.0, -5.2), DOWN, [(1.0, 0), (1.5, 0.3), (1.5, 4.7), (1.0, 5.0)], 6, kind=IRON)
    s.conduit([(4.4, -9.0, -10), (4.4, -9.0, -24.0), (-1.0, -9.0, -24.0)], 0.85, 2.6, 10, kind=STEEL, grease=0.4)
    into_wall(s, 1.6, -14.6, -24.2, 1.7, x=4.0, bolts=4)
    s.weld([(2.5, 13.0, -9.0), (2.5, 7.0, -6.2)], 0.45)


def works_lever_handle(s):
    wear = to_hand(16, 27, 0.9)
    blade(s, ((2.0, 2.9, 1.45), (8, 2.6, 1.4), (13.5, 1.9, 1.35), (22.6, 1.5, 1.35)), touch=wear, cut=0.55, grease=lambda p: 0.8 if p[0] < 11 else 0.0)
    # The latch: a second rod below the arm
    s.box(12.2, 14.6, -3.4, 3.4, -3.2, -1.7, chamfer=0.25, kind=STEEL, touch=0.4, grease=0.4)
    s.conduit([(14.0, 0, -2.9), (21.4, 0, -2.8), (22.4, 0, -1.6)], 0.52, 0.6, 7, kind=STEEL, touch=to_hand(16, 24, 0.7))
    for x in (16.6, 20.2):
        s.box(x, x + 0.9, -0.9, 0.9, -3.5, -1.0, chamfer=0.15, kind=IRON, touch=0.3)
    s.spring((15.0, 0, -2.9), X, 0.85, 0, 1.6, 4, wire=0.16, sides=4)
    s.lathe((21.4, 0, 0), X, [(1.8, 0), (2.3, 0.4), (2.3, 1.2), (1.9, 1.7)], 14, kind=IRON, touch=0.8)
    fork(s, 22.3, 1.05, IRON, [(1.7, -5.8), (1.95, -4.6), (2.1, -1.5), (2.1, 1.5), (1.95, 4.6), (1.7, 5.8)], [(2.0, 0), (2.4, 0.4), (2.4, 1.8), (2.0, 2.3), (1.0, 2.4), (0.3, 2.4)], grip_touch=1.0)


def works_button(s):
    s.plate(-13, 13, -17, 17, 0, 2.2, r=0.8, corner=1, chamfer=0.5, fine=4.0, kind=IRON)
    s.lathe((2.0, 0, 0), X, [(12.0, 0), (12.0, 1.2), (11.4, 1.8), (8.6, 2.0), (8.0, 1.4), (5.0, 1.4)], 24, kind=PAINT, size=3.0)
    for a in range(30, 360, 60):
        if a != 90:                                 # one is gone
            s.bolt((3.8, 10.0 * math.sin(math.radians(a)), 10.0 * math.cos(math.radians(a))), r=0.8, washer=False, long=0.6)
    for y in (-11.4, 11.4):                         # cheeks, so nothing that falls down can press it
        s.side([(1.8, -9.5), (1.8, 9.5), (8.5, 6.5), (11.2, 3.0), (11.2, -3.0), (8.5, -6.5)], y - 0.9, y + 0.9, chamfer=0.35, kind=PAINT)
    s.lathe((3.0, 0, 0), X, [(2.4, 0), (2.4, 8.0)], 12, kind=STEEL, grease=0.8, size=2.0)
    s.spring((3.4, 0, 0), X, 4.9, 0.2, 7.0, 4, wire=0.55, sides=7, grease=0.3)
    s.lathe((0, 0, 0), X, [(6.8, 10.2), (7.9, 10.6), (8.0, 11.9), (7.5, 12.5), (6.4, 12.7), (6.1, 12.45), (3.6, 12.5), (3.3, 13.0), (0.3, 13.05)], 26, disc=True, kind=STEEL, touch=lambda p: 1.0 if p[0] > 12.2 else 0.5)
    s.eye((2.2, 0, 13.9), high=0.8, kind=IRON)
    into_wall(s, -7.5, -15.0, -20.8, 1.4, x=3.2, bend=2.4)


def works_crank_base(s):
    s.plate(-21, 21, -22, 20, 0, 2.6, r=1.0, corner=1, chamfer=0.6, fine=5.0, kind=IRON)
    for y, z in ((17.4, 16.4), (-17.4, 16.4), (-17.4, -18.2), (17.4, -18.2)):
        s.bolt((2.6, y, z), r=1.5, long=1.8)
    # An eight-sided block with deep ribs
    eight = [(14.6 * math.cos(math.radians(a)), 14.6 * math.sin(math.radians(a))) for a in range(22, 382, 45)]
    s.prism(eight, 2.4, 10.4, chamfer=0.9, taper=1.6, fine=5.0, size=8.0)
    for a in range(0, 360, 90):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.path([(2.6, 18.6 * c, 18.6 * d), (7.0, 15.0 * c, 15.0 * d), (12.0, 11.0 * c, 11.0 * d), (12.2, 6.0 * c, 6.0 * d)], 1.0, section=[(-0.95, -1.4), (0.95, -1.4), (0.95, 0.75), (0.7, 1), (-0.7, 1), (-0.95, 0.75)], up=(0.7, c, d), size=2.0)
    s.lathe((10.2, 0, 0), X, [(8.4, 0), (8.4, 1.8), (7.6, 2.6), (4.8, 2.6)], 20, kind=IRON, grease=0.4)
    for a in range(45, 405, 90):
        s.bolt((12.6, 6.4 * math.cos(math.radians(a)), 6.4 * math.sin(math.radians(a))), r=0.85, washer=False)
    s.lathe((12.4, 0, 0), X, [(2.7, 0), (2.7, 14.6)], 14, kind=STEEL, grease=0.9)
    s.eye((26.4, 0, 0), high=0.5, kind=IRON)
    pawl(s, 16.4, 11.4, z=18.2, y=-7.6)
    # Two rods in a guide go down into the wall
    s.plate(-8.4, 8.4, -40, -16, 0, 7.6, r=0.8, corner=1, chamfer=0.6, fine=5.0, kind=PAINT)
    for z in (-36.4, -21.4):
        s.box(7.4, 9.6, -8.8, 8.8, z - 1.5, z + 1.5, chamfer=0.4, kind=IRON)
        for y in (-7.2, 7.2):
            s.bolt((9.6, y, z), r=0.9, washer=False)
    for y in (-3.4, 3.4):
        s.conduit([(9.2, y, -14.0), (9.2, y, -39.0), (3.0, y, -46.0), (-2.0, y, -47.0)], 1.35, 4.0, 10, kind=STEEL, grease=0.5)


def works_crank_wheel(s):
    rim(s, 26.9, 24, 1.9, touch=0.50, sides=12)
    web = [(-1.9, -0.42), (-0.42, -0.42), (-0.42, -1.0), (0.42, -1.0), (0.42, -0.42), (1.9, -0.42), (1.9, 0.42), (0.42, 0.42), (0.42, 1.0), (-0.42, 1.0), (-0.42, 0.42), (-1.9, 0.42)]
    spokes(s, 4, 5.4, 25.8, 20.6, 23.8, 1.35, bow=20, section=web if s.detail == 0 else [(-1.9, -0.6), (1.9, -0.6), (1.9, 0.6), (-1.9, 0.6)], kind=IRON)
    s.lathe((15.0, 0, 0), X, [(2.95, 0), (7.0, 0), (7.0, 4.6), (6.2, 5.4), (6.0, 8.6), (5.0, 10.4), (3.0, 10.4), (2.95, 9.6)], 18, kind=IRON, size=5.0)
    for a in (90, 270):                             # a clamp around the hub, with its bolts
        s.lathe(around(7.0, a, 17.6), around(1, a, 0), [(1.3, 0), (1.3, 1.1), (0.9, 1.4)], 6, kind=STEEL, size=1.0)
    ratchet(s, 11.4, 15.4, 17.4, touch=0.4, grease=0.7, kind=IRON)
    s.box(20.6, 26.4, -3.0, 3.0, 24.2, 29.6, chamfer=0.7, kind=IRON, touch=0.6, size=5.0)
    knob(s, [(2.0, 26.8), (2.2, 28), (2.35, 32), (2.1, 36), (1.85, 37.6), (2.2, 38.4), (1.8, 39.1)])


# --- Stratum 3, the cisterns: round flanges, green bronze, rubber against the water --------------------------------

def half_dome(s, x, profile, gap, side, n=14, **more):
    """One side of a dome around the X axis, with a flat face towards the slot in the middle."""
    n = s.n(n, 6)
    loops = []
    for r, h in profile:
        most = math.acos(min(gap / r, 1.0))
        loops.append([(x + h, side * r * math.cos(a), r * math.sin(a)) for a in (most * (2 * i / n - 1) for i in range(n + 1))])
    return s.loft(loops, caps=(True, False), **more)


def flange(s, at, r, x0, x1, bolts, kind=BRASS, inner=0.0, nut=0.8, start=0.0, sides=28):
    s.lathe(at, X, [(r, x0), (r, x1 - 0.4), (r - 0.4, x1), (max(inner, 0.3), x1)], sides, kind=kind, size=x1 - x0 + 1.0, fine=4.5)
    for i in range(bolts):
        a = math.tau * i / bolts + math.radians(start)
        at_ = (at[0] + x1, at[1] + (r - 1.75 * nut) * math.cos(a), at[2] + (r - 1.75 * nut) * math.sin(a))
        s.bolt(at_, r=nut, kind=BRASS, washer=False)
        s.lathe(add(at_, (0.7 * nut, 0, 0)), X, [(0.72 * nut, 0), (0.6 * nut, 0.5 * nut), (0.25 * nut, 0.75 * nut)], 8, kind=BRASS, size=0.8 * nut)
    return s


def cisterns_lever_base(s):
    flange(s, (0, 0, 0), 14.6, 0, 2.2, 8, start=22.5)
    profile = [(11.2, 0), (11.2, 1.0), (10.9, 2.4), (10.0, 4.8), (8.4, 7.2), (6.2, 9.0), (3.8, 10.1), (2.2, 10.5)]
    for side in (-1, 1):
        half_dome(s, 2.0, profile, 2.05, side, kind=PAINT, size=9.0, fine=4.5, solid=None)
        lip = [(2.0 + h, side * 1.95, math.sqrt(max(r * r - 2.05 ** 2, 0.0))) for r, h in profile[1:]]
        s.path(lip + [(a, b, -c) for a, b, c in lip[-2::-1]], 0.5, 6, kind=RUBBER, size=1.0)
    s.lathe((2.0, 0, 0), X, [(11.9, 0), (11.9, 0.9), (11.3, 1.5)], 28, kind=BRASS, size=2.0)
    for q in (-1, 1):
        s.box(1.8, 5.0, -2.2, 2.2, min(q * 9.4, q * 11.6), max(q * 9.4, q * 11.6), chamfer=0.4, kind=BRASS)
    # The lamp stands on its own foot, joined by a pipe
    s.lathe((0, 9.7, 18.2), X, [(3.9, 0), (3.9, 0.9), (3.5, 1.3), (2.9, 1.3)], 18, kind=PAINT, size=2.0)
    s.eye((1.2, 9.7, 18.2), high=1.2, kind=BRASS)
    s.conduit([(1.5, 9.0, 15.2), (1.5, 6.4, 11.0)], 0.8, 1.0, 8, kind=BRASS)
    into_wall(s, 0, -13.4, -22.8, 1.75, x=3.9, kind=BRASS, flange=1.75, bolts=5)


def cisterns_lever_handle(s):
    s.path([(2, 0, 0), (13, 0, 0), (22.6, 0, 0)], [1.5, 1.5, 1.35], 12, kind=BRASS, touch=to_hand(17, 27, 0.85))
    # Folded rubber that lies on the dome and keeps the water out of the slot
    folds = [(3.0, 12.6), (3.3, 13.2), (2.5, 13.9), (2.9, 14.6), (2.2, 15.3), (2.5, 16.0), (1.75, 16.8), (1.75, 17.8), (1.5, 18.0)]
    s.lathe((0, 0, 0), X, folds, 16, kind=RUBBER, size=4.0)
    s.lathe((16.9, 0, 0), X, [(1.95, 0), (1.95, 0.5)], 12, kind=STEEL, size=0.6)
    s.lathe((21.0, 0, 0), X, [(1.5, 0), (2.1, 0.5), (2.3, 1.1), (2.0, 1.8)], 16, kind=BRASS, touch=0.8)
    # Hard rubber with rings for the fingers
    rings = [(1.8, -5.8)]
    for i in range(5 if s.detail < 2 else 0):
        y = -5.35 + 2.2 * i
        rings += [(2.08, y), (2.1, y + 1.3), (1.84, y + 1.6), (1.84, y + 1.95)]
    fork(s, 22.2, 1.05, BRASS, rings + [(1.95, 5.7), (1.8, 5.8)], [(1.95, 0), (2.35, 0.35), (2.35, 1.5), (1.9, 2.05), (0.8, 2.3), (0.3, 2.32)])


def cisterns_button(s):
    flange(s, (0, 0, 0), 12.6, 0, 1.9, 6, start=0, nut=0.75)
    s.lathe((1.7, 0, 0), X, [(9.6, 0), (9.6, 2.6), (9.0, 3.4), (8.0, 3.4), (7.7, 2.4)], 26, kind=PAINT, size=3.0)
    # Rubber over the button
    s.lathe((0, 0, 0), X, [(7.8, 3.6), (7.9, 5.6), (7.3, 6.4), (7.6, 7.4), (7.4, 9.8), (6.6, 11.6), (5.0, 12.6), (2.8, 13.0), (0.3, 13.05)], 24, disc=True, kind=RUBBER, touch=lambda p: 0.85 if p[0] > 11 else 0.1)
    for side in (-1, 1):                            # bars against what drifts by
        n = 8 if s.detail < 2 else 4
        s.path([(1.8 + 10.6 * math.sin(math.pi * i / n) ** 0.6, side * 9.9, -8.2 + 16.4 * i / n) for i in range(n + 1)], 0.75, 8, kind=BRASS, touch=0.3)
    s.lathe((0, 0, 15.2), X, [(3.7, 0), (3.7, 0.8), (3.3, 1.2), (2.9, 1.2)], 18, kind=PAINT, size=2.0)
    s.eye((1.1, 0, 15.2), high=0.9, kind=BRASS)
    into_wall(s, 0, -12.0, -19.4, 1.35, x=2.8, kind=BRASS, bend=2.4, flange=1.7, bolts=0)


def cisterns_crank_base(s):
    flange(s, (0, 0, 0), 20.6, 0, 2.6, 10, nut=1.15, start=18, kind=PAINT)
    s.lathe((2.4, 0, 0), X, [(15.2, 0), (15.0, 1.4), (13.0, 4.4), (9.4, 6.6), (8.2, 7.6), (8.2, 8.6)], 28, kind=PAINT, size=8.0, fine=5.0)
    s.lathe((10.8, 0, 0), X, [(9.4, 0), (9.4, 1.2), (9.0, 1.6), (4.6, 1.6)], 22, kind=BRASS, size=2.0)
    # The packing of the spindle, pressed in by two nuts
    s.lathe((12.2, 0, 0), X, [(4.4, 0), (4.4, 1.4), (4.0, 1.8), (2.7, 1.8)], 16, kind=BRASS, grease=0.5)
    for y in (-6.8, 6.8):
        s.bolt((12.4, y, 0), r=0.95, kind=BRASS, long=1.4)
    s.lathe((13.0, 0, 0), X, [(2.7, 0), (2.7, 14.2)], 14, kind=BRASS, grease=0.5)
    s.eye((26.4, 0, 0), high=0.5, kind=BRASS)
    pawl(s, 16.2, 10.2, kind=BRASS)
    # It stands on its pipe
    s.lathe((5.6, 0, -13.0), DOWN, [(6.4, 0), (6.0, 3.0), (5.2, 6.4), (5.2, 11.4)], 20, kind=PAINT, size=9.0)
    for z in (-24.6, -27.2):
        s.lathe((5.6, 0, z), DOWN, [(8.2, 0), (8.2, 1.9), (7.8, 2.3)], 22, kind=BRASS, size=2.0)
    for i in range(6 if s.detail == 0 else 0):
        a = math.tau * (i + 0.5) / 6
        s.path([(5.6 + 6.9 * math.cos(a), 6.9 * math.sin(a), -23.9), (5.6 + 6.9 * math.cos(a), 6.9 * math.sin(a), -30.3)], 0.75, 6, kind=STEEL)
    s.conduit([(5.6, 0, -29.0), (5.6, 0, -43.4), (-3.0, 0, -43.4)], 4.2, 5.4, 16, kind=PAINT)
    s.lathe((0, 0, -43.4), X, [(6.6, 0), (6.6, 1.0), (6.0, 1.4), (4.3, 1.4)], 20, kind=BRASS, size=2.0)


def cisterns_crank_wheel(s):
    rim(s, 26.9, 24, 1.8, n=72, swell=0.24, waves=12, kind=BRASS, touch=0.6, sides=10)
    spokes(s, 4, 4.4, 25.6, 20.2, 23.8, 1.2, bow=34, kind=BRASS, section=[(math.cos(a) * 1.35, math.sin(a) * 0.75) for a in (math.tau * i / 10 for i in range(10))] if s.detail < 2 else None)
    s.lathe((14.8, 0, 0), X, [(2.95, 0), (5.6, 0), (5.8, 2.4), (5.2, 5.0), (5.4, 7.6), (4.7, 10.2), (3.0, 10.6), (2.95, 9.8)], 20, kind=BRASS, size=5.0)
    ratchet(s, 10.2, 15.2, 17.0, kind=BRASS, touch=0.3, grease=0.4)
    s.lathe((22.0, 0, 26.9), X, [(2.4, 0), (2.7, 0.5), (2.7, 3.2), (2.4, 3.6)], 14, kind=BRASS, touch=0.6, size=3.0)
    knob(s, [(1.9, 26.6), (2.25, 27.2), (2.25, 28.8), (2.0, 29.2), (2.0, 29.6), (2.3, 30.0), (2.3, 32.0), (2.05, 32.4), (2.05, 32.8), (2.3, 33.2), (2.3, 35.2), (2.05, 35.6), (2.05, 36.0), (2.2, 36.4), (2.1, 38.4), (1.7, 39.0)], collar=BRASS)


# --- Stratum 4, the layer and the building site: welded together from what was there -----------------------------------

def cable_in_wall(s, points, r, **more):
    s.conduit(points, r, 2.6, 8, kind=RUBBER, **more)
    end = points[-2]
    return s.lathe((0, end[1], end[2]), X, [(r + 0.9, 0), (r + 0.7, 0.5), (r + 0.1, 0.7)], 10, kind=IRON, size=1.0)


def layer_lever_base(s):
    # Cut out with a torch, held by its welds
    s.prism([(-12.4, -19.6), (-4.6, -20.6), (6.8, -19.8), (12.6, -20.4), (12.2, -5.8), (12.8, 9.4), (11.9, 24.2), (2.2, 23.4), (-9.0, 24.5), (-12.8, 23.6), (-11.9, 4.0)], 0, 1.3, chamfer=0.3, back=False, kind=IRON, fine=4.0)
    for a, b in (((12.7, -14.0), (12.5, -8.0)), ((12.9, 12.0), (12.3, 20.0)), ((-12.4, -15.0), (-12.2, -6.0)), ((-12.2, 9.0), (-12.8, 18.0)), ((-3.0, 24.0), (5.5, 23.8)), ((-2.0, -20.5), (4.0, -20.2))):
        s.weld([(0.5, *a), (0.5, *b)], 0.6)
    # Bent round bars left and right of the arm
    for y in (-3.3, 3.3):
        n = 14 if s.detail == 0 else 8
        bow = [(0.9, y * 1.35, -16.6), (4.0, y * 1.2, -14.0)] + [polar(12.9, -58 + 116 * i / n, y) for i in range(n + 1)] + [(4.0, y * 1.2, 14.0), (0.9, y * 1.35, 16.6)]
        s.path(bow, 0.9, 9, kind=IRON, touch=0.35, size=1.8)
        for z in (-16.6, 16.6):
            s.weld([(1.4, y * 1.35 - 1.3, z), (1.4, y * 1.35 + 1.3, z + 0.4)], 0.55)
    for q in (-1, 1):
        s.path([polar(12.0, q * 55, -4.6), polar(12.0, q * 55, 4.6)], 0.8, 8, kind=STEEL)
        s.path([polar(12.0, q * 55, -2.2), polar(12.0, q * 55, 2.2)], 1.35, 10, kind=RUBBER)      # a piece of hose, against the noise
    # A piece of pipe is the bearing
    for y0, y1 in ((-7.4, -2.0), (2.0, 7.4)):
        s.lathe((0.9, y0, 0), Y, [(1.6, 0), (3.0, 0), (3.0, y1 - y0), (1.6, y1 - y0)], 14, kind=STEEL, grease=0.5, size=3.0)
        s.weld([(1.7, y0 + 0.4, 3.1), (1.7, y1 - 0.4, 3.1)], 0.5)
        s.weld([(1.7, y0 + 0.4, -3.1), (1.7, y1 - 0.4, -3.1)], 0.5)
    for q in (-1, 1):
        s.side([(1.0, q * 2.6), (1.0, q * 10.6), (3.4, q * 3.4)], 4.6, 5.4, chamfer=0.1, kind=IRON)
        s.side([(1.0, q * 2.6), (1.0, q * 10.6), (3.4, q * 3.4)], -5.4, -4.6, chamfer=0.1, kind=IRON)
    # The lamp on a bent strip, its cable taped to the frame
    s.path([(1.6, 8.8, 4.6), (1.7, 8.9, 9.0), (3.0, 9.0, 11.2), (3.4, 9.0, 17.4)], 1.0, section=[(-2.0, -0.2), (2.0, -0.2), (2.0, 0.2), (-2.0, 0.2)], up=X, kind=STEEL, size=1.0)
    s.bolt((1.8, 8.9, 6.4), r=0.8)
    s.eye((3.6, 9.0, 14.4), high=0.5, kind=STEEL)
    cable_in_wall(s, [(3.2, 8.6, 12.2), (5.2, 9.9, 7.4), (3.4, 10.4, -2.0), (4.4, 8.4, -11.0), (3.0, 7.4, -23.4), (-1.5, 7.4, -23.4)], 0.6)
    cable_in_wall(s, [(1.6, 6.8, -0.8), (4.6, 8.4, -5.0), (3.0, 6.2, -13.0), (3.6, 3.8, -23.8), (-1.5, 3.8, -23.8)], 0.95)
    for z, y in ((-13.6, 7.2), (-18.6, 6.4)):
        s.path([(3.4 + 1.7 * math.cos(a), y + 2.5 * math.sin(a), z + 0.3 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], 0.35, 5, closed=True, kind=RUBBER, size=0.7)


def layer_lever_handle(s):
    s.lathe((0, 0, 0), X, [(1.35, 2.0), (1.35, 23.4)], 12, kind=IRON, touch=to_hand(15, 27, 0.8), size=2.0)
    # Broken once, a wider pipe was welded over it
    s.lathe((14.6, 0, 0), X, [(1.4, 0), (1.85, 0.1), (1.85, 6.8), (1.4, 6.9)], 12, kind=STEEL, touch=0.35, size=2.0)
    for x in (14.6, 21.5):
        n = 14
        s.weld([(x, 1.62 * math.cos(math.tau * i / n), 1.62 * math.sin(math.tau * i / n)) for i in range(n + 1)], 0.42, step=0.8)
    # Cloth tape around a piece of pipe, wound thicker on one side
    fork(s, 22.6, 0.9, IRON, [(1.4, -5.8), (1.8, -5.5), (1.9, -3.0), (2.0, 0.5), (2.15, 3.8), (2.05, 5.4), (1.4, 5.8)], [(1.4, 0), (1.5, 0.2), (1.5, 2.4), (1.05, 2.45), (1.0, 1.6), (0.05, 1.5)], 12)


# Raised on a button, as (y, z). Whoever stands in front of it has +y on the left
ARROWS = {'Down': lambda a, b: (a, b), 'Left': lambda a, b: (-b, a), 'Right': lambda a, b: (b, -a)}


def layer_button(s, arrow=None):
    s.prism([(-12.6, -16.2), (3.0, -16.9), (12.5, -16.0), (12.9, 2.0), (12.1, 16.8), (-4.0, 16.2), (-12.9, 16.9), (-12.0, -3.0)], 0, 1.3, chamfer=0.3, back=False, kind=IRON, fine=4.0)
    for a, b in (((12.8, -10.0), (13.0, -2.0)), ((-12.4, -11.0), (-12.2, -5.0)), ((-12.6, 6.0), (-13.0, 13.0)), ((3.0, -17.0), (9.0, -16.5))):
        s.weld([(0.5, *a), (0.5, *b)], 0.6)
    # A thick round plate on a threaded rod, pushed out by a spring
    s.lathe((1.2, 0, 0), X, [(5.4, 0), (5.4, 2.4), (3.0, 2.4)], 14, kind=STEEL, size=2.0)
    s.lathe((1.2, 0, 0), X, [(1.5, 0), (1.5, 10.2)], 10, kind=STEEL, grease=0.6, size=2.0)
    s.spring((3.6, 0, 0), X, 3.4, 0.2, 7.2, 5, wire=0.42, sides=6)
    s.lathe((0, 0, 0), X, [(7.4, 10.8), (7.8, 11.1), (7.75, 12.6), (7.4, 12.9), (0.3, 13.0)], 22, disc=True, kind=IRON, touch=lambda p: 0.5 if arrow or p[0] <= 12.7 else 1.0, size=3.0)
    if arrow:           # lit like the pilot lamp, so it is dark as long as there is no way in this direction
        s.prism([ARROWS[arrow](a, b) for a, b in ((0, -5.6), (5.0, -0.3), (1.8, -0.3), (1.8, 5.2), (-1.8, 5.2), (-1.8, -0.3), (-5.0, -0.3))], 12.6, 13.6, chamfer=0.3, back=False, kind=GLASS, size=2.0)
    else:
        s.lathe((12.9, 0, 0), X, [(1.9, 0), (1.9, 0.12), (0.2, 0.14)], 6, kind=STEEL, touch=1.0, size=1.0)
    # A bent bar around it
    n = 14 if s.detail < 2 else 7
    s.path([(0.8, -10.4, -7.0), (6.0, -10.4, -7.0)] + [(9.6, -10.4 * math.cos(math.pi * i / n), -7.0 - 5.6 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(6.0, 10.4, -7.0), (0.8, 10.4, -7.0)], 0.85, 8, kind=IRON, touch=0.3)
    s.box(1.2, 2.6, -4.0, 4.0, 10.0, 16.0, chamfer=0.2, kind=STEEL)
    s.eye((2.6, 0, 13.2), high=0.4, kind=STEEL)
    cable_in_wall(s, [(2.2, 3.6, 12.8), (3.6, 8.0, 11.0), (2.4, 9.4, 2.0), (3.4, 8.6, -10.0), (2.6, 6.6, -19.0), (-1.5, 6.6, -19.0)], 0.6)
    cable_in_wall(s, [(2.6, 4.6, -2.0), (3.6, 7.0, -7.0), (3.0, 3.6, -19.4), (-1.5, 3.6, -19.4)], 0.95)


def layer_crank_base(s):
    s.prism([(-20.6, -19.0), (-6.0, -21.2), (12.0, -20.0), (20.8, -20.8), (20.0, 3.0), (20.9, 19.4), (4.0, 18.6), (-14.0, 19.8), (-20.0, 18.6), (-19.6, 2.0)], 0, 1.6, chamfer=0.35, back=False, kind=IRON, fine=5.0)
    for a, b in (((20.6, -14.0), (20.3, -4.0)), ((20.6, 8.0), (20.9, 16.0)), ((-20.2, -12.0), (-19.8, -4.0)), ((-20.0, 7.0), (-20.3, 15.0)), ((-10.0, 19.8), (0.0, 19.2)), ((2.0, -21.0), (10.0, -20.4))):
        s.weld([(0.6, *a), (0.6, *b)], 0.7)
    s.lathe((1.4, 0, 0), X, [(8.8, 0), (8.8, 10.4), (6.6, 10.4), (6.6, 9.0)], 20, kind=STEEL, size=5.0)
    s.weld([(1.9, 9.1 * math.cos(math.tau * i / 20), 9.1 * math.sin(math.tau * i / 20)) for i in range(21)], 0.65, step=0.9)
    for a in (20, 140, 260):                        # sheets that stiffen it
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.prism([(8.2, 0.8), (18.6, 0.8), (17.4, 2.4), (9.0, 9.6), (8.2, 9.6)], -0.6, 0.6, u=(0, c, d), v=X, chamfer=0.12, kind=IRON)
    s.lathe((9.6, 0, 0), X, [(6.4, 0), (6.4, 1.6), (5.6, 2.2), (2.8, 2.2)], 6, kind=STEEL, grease=0.4, size=3.0)
    s.lathe((11.0, 0, 0), X, [(2.7, 0), (2.7, 16.2)], 12, kind=STEEL, grease=0.8)
    s.eye((26.4, 0, 0), high=0.5, kind=STEEL)
    pawl(s, 16.2, 10.2, kind=IRON)
    cable_in_wall(s, [(2.2, 8.4, -3.0), (5.0, 11.4, -9.0), (3.6, 10.0, -20.0), (4.6, 8.2, -27.0), (3.6, 7.4, -39.0), (-1.5, 7.4, -39.0)], 0.7)
    # What it turns: a rod in two pieces of pipe
    for z in (-23.6, -36.6):
        s.lathe((6.4, 0, z + 2.6), DOWN, [(3.0, 0), (3.0, 5.2)], 14, kind=STEEL, size=4.0)
        s.box(0, 5.0, -2.4, 2.4, z - 1.9, z + 1.9, chamfer=0.2, kind=IRON)
        s.weld([(4.2, -3.0, z - 2.0), (4.2, -3.0, z + 2.0)], 0.6)
        s.weld([(4.2, 3.0, z - 2.0), (4.2, 3.0, z + 2.0)], 0.6)
    s.conduit([(6.4, 0, -10.0), (6.4, 0, -46.0), (-2.0, 0, -46.0)], 1.7, 3.6, 12, kind=IRON, grease=0.4)
    s.lathe((0, 0, -46.0), X, [(3.4, 0), (3.2, 0.6), (1.8, 0.8)], 12, kind=IRON, size=1.0)


def layer_crank_wheel(s):
    """No wheel, a bent pipe with a weight at its other end."""
    arm = [(20.6, 0, -2.0), (20.6, 0, 6.0), (24.0, 0, 13.0), (24.0, 0, 28.6)]
    s.conduit([(20.6, 0, -20.0), arm[1], arm[2], arm[3]], 1.75, 3.6, 12, kind=IRON, touch=lambda p: 0.7 * min(max((p[2] - 12) / 12, 0.0), 1.0), size=99.0)
    s.lathe((14.8, 0, 0), X, [(2.95, 0), (4.9, 0), (4.9, 10.2), (4.4, 10.8), (2.95, 10.8)], 16, kind=STEEL, size=4.0)
    s.weld([(23.0, 4.95 * math.cos(math.tau * i / 14), 4.95 * math.sin(math.tau * i / 14)) for i in range(15)], 0.5, step=0.9)
    ratchet(s, 10.2, 15.2, 16.8, kind=IRON, touch=0.35, grease=0.5)
    for x0, x1, r, y in ((18.8, 20.1, 6.4, 0.4), (20.2, 21.4, 6.0, -0.3), (21.5, 22.9, 6.2, 0.2), (23.0, 24.4, 5.6, -0.4)):      # round plates, each from somewhere else
        s.lathe((x0, y, -20.8), X, [(r, 0), (r, x1 - x0 - 0.2), (r - 0.2, x1 - x0), (0.4, x1 - x0)], 16, kind=IRON if y > 0 else SECOND, size=2.0)
    s.lathe((24.3, 0, -20.8), X, [(1.9, 0), (1.9, 1.3), (1.6, 1.6)], 6, kind=STEEL, size=1.5)
    s.path([(24.0, 0, -28.4), (24.0, 0, -24.0)], 0.9, 8, kind=IRON, size=1.0)
    s.path([(24.0, -2.6, -28.4), (24.0, 2.6, -28.4)], 0.6, 6, kind=IRON, size=1.0)
    s.lathe((23.4, 0, 27.0), X, [(2.5, 0), (2.5, 2.2)], 6, kind=STEEL, touch=0.4, size=3.0)
    knob(s, [(1.6, 26.4), (2.0, 26.7), (2.1, 30), (2.25, 34), (2.35, 37.6), (2.2, 38.6), (1.6, 39.0)])


# --- Stratum 5, the mist: pressed sheet with pale enamel, thin and tidy, black grips ----------------------------------

def shell(s, rows, corner=5, **more):
    """A housing from row to row: x, y0, y1, z0, z1, radius of the corners. Going down again at the end makes a hollow."""
    k = max(2, round(corner * s.sides))
    return s.loft([[(x, y, z) for y, z in round_rect(y0, y1, z0, z1, r, k)] for x, y0, y1, z0, z1, r in rows], **more)


def mist_lever_base(s):
    shell(s, [(0, -11, 11, -20, 25, 4), (1.0, -11, 11, -20, 25, 4), (1.5, -10.5, 10.5, -19.5, 24.5, 3.5)], fine=4.2, size=2.0)
    shell(s, [(1.3, -7.6, 7.6, -17.6, 17.0, 5.0), (2.4, -6.9, 6.9, -16.9, 16.3, 4.8), (8.6, -6.3, 6.3, -16.0, 15.6, 4.6), (10.0, -5.9, 5.9, -15.6, 15.2, 4.2), (10.6, -5.0, 5.0, -14.7, 14.4, 3.4),
              (10.7, -2.3, 2.3, -12.9, 12.9, 2.2), (10.3, -2.0, 2.0, -12.6, 12.6, 1.95), (5.0, -2.0, 2.0, -12.6, 12.6, 1.95)], size=9.0, solid=None)
    loop = round_rect(-2.35, 2.35, -12.95, 12.95, 2.3, 4)
    s.path([(10.75, y, z) for y, z in loop], 0.34, 6, closed=True, up=X, kind=STEEL, touch=0.5, size=0.7)
    for y0, y1 in ((0.55, 2.05), (-2.05, -0.55)):   # lips that close behind the arm
        s.box(9.6, 9.95, y0, y1, -12.2, 12.2, chamfer=0.1, kind=RUBBER, size=1.0)
    for q in (-1, 1):
        s.box(6.0, 10.4, -1.9, 1.9, min(q * 11.6, q * 12.7), max(q * 11.6, q * 12.7), chamfer=0.2, kind=RUBBER)
    for y, z in ((8.7, -17.0), (-8.7, -17.0), (-8.7, 22.2)):
        s.screw((1.5, y, z), r=0.75)
    s.eye((1.5, 6.4, 20.4), high=0.5, kind=SECOND)
    for y in (-2.4, 2.4):
        into_wall(s, y, -16.4, -22.6, 0.85, x=2.6, kind=STEEL, bend=1.8, flange=1.7, nut=False)
    s.box(1.3, 4.0, -5.0, 5.0, -18.6, -17.0, chamfer=0.4, kind=SECOND)
    s.plate(-9.0, -7.3, 4.0, 12.0, 1.4, 1.75, r=0.8, kind=SECOND, chamfer=0.1, size=0.5)       # a strip of tape over a chipped place


def mist_lever_handle(s):
    wear = to_hand(17, 27, 0.7)
    blade(s, ((2.0, 1.9, 0.75), (13, 1.75, 0.75, 0.0), (16.5, 1.55, 0.75, 0.55), (20, 1.45, 0.75, 0.35), (22.6, 1.35, 0.9, 0.0)), kind=STEEL, touch=wear, cut=0.2)
    s.lathe((21.6, 0, 0), X, [(1.6, 0), (1.95, 0.35), (1.95, 1.0), (1.6, 1.3)], 16, kind=STEEL, touch=0.7)
    # Black and hard, with a hollow for every finger
    rows = [(1.8, -5.8), (2.1, -5.3)]
    if s.detail < 2:
        for i in range(4):
            y = -4.9 + 2.55 * i
            rows += [(1.95, y), (1.84, y + 0.8), (1.95, y + 1.6), (2.12, y + 2.1)]
    fork(s, 22.0, 0.85, STEEL, rows + [(2.1, 5.4), (1.8, 5.8)], [(1.6, 0), (1.9, 0.3), (1.9, 1.5), (1.6, 1.8), (0.3, 1.8)], 18)
    for out in (1, -1):
        s.screw((BAR, 7.5 * out, 0), (0, out, 0), r=0.7)


def mist_button(s):
    shell(s, [(0, -12.6, 12.6, -17, 18, 4.5), (1.0, -12.6, 12.6, -17, 18, 4.5), (4.2, -11.4, 11.4, -15.8, 17.0, 4.2), (5.0, -10.4, 10.4, -14.8, 16.0, 3.6)], fine=4.2, size=4.0)
    s.lathe((4.8, 0, 0), X, [(9.9, 0), (9.9, 0.7), (9.5, 1.1), (8.7, 1.1), (8.5, 0.5)], 28, kind=STEEL, touch=0.3, size=1.5)
    s.lathe((0, 0, 0), X, [(8.0, 4.8), (8.0, 11.2), (7.6, 12.3), (6.7, 12.9), (5.9, 12.95), (3.0, 12.45), (0.3, 12.35)], 28, disc=True, kind=GRIP, touch=lambda p: 0.9 if p[0] > 12.2 else 0.25, size=5.0)
    s.eye((5.0, 0, 12.9), high=0.2, kind=SECOND)
    for y, z in ((9.0, -12.4), (-9.0, -12.4)):
        s.screw((4.95, y, z), r=0.6)
    for y in (-1.6, 1.6):
        into_wall(s, y, -14.0, -20.0, 0.8, x=2.4, kind=STEEL, bend=1.6, flange=1.6, nut=False)


def mist_crank_base(s):
    shell(s, [(0, -20.5, 20.5, -20.5, 20, 8), (1.0, -20.5, 20.5, -20.5, 20, 8), (1.6, -19.9, 19.9, -19.9, 19.4, 7.5)], fine=5.0, size=2.0)
    s.lathe((1.4, 0, 0), X, [(16.4, 0), (16.2, 1.2), (15.0, 3.6), (12.0, 6.6), (8.4, 8.8), (6.6, 9.8), (6.4, 11.4), (5.6, 11.8), (2.8, 11.8)], 30, size=9.0, fine=5.0)
    s.lathe((1.4, 0, 0), X, [(17.0, 0), (17.0, 0.5), (16.6, 0.8), (16.2, 0.8)], 30, kind=STEEL, size=1.0)
    for y, z in ((16.8, 16.0), (-16.8, 16.0), (-16.8, -16.6), (16.8, -16.6)):
        s.screw((1.6, y, z), r=0.95)
    s.lathe((13.0, 0, 0), X, [(2.7, 0), (2.7, 14.2)], 14, kind=STEEL, grease=0.3)
    s.eye((26.4, 0, 0), high=0.5, kind=SECOND)
    pawl(s, 16.2, 10.2)
    shell(s, [(0, -6.4, 6.4, -46, -17, 2.4), (6.4, -6.0, 6.0, -45.4, -17, 2.4), (7.4, -5.0, 5.0, -44.4, -17, 1.8)], fine=5.0, size=7.0)
    for z in (-42.0, -32.0, -23.0):
        s.screw((7.4, 0, z), r=0.7)
    s.box(0, 7.9, -6.9, 6.9, -38.2, -36.6, chamfer=0.3, kind=STEEL)


def mist_crank_wheel(s):
    rim(s, 27, 24, 1.45, kind=STEEL, touch=0.42, sides=12)
    spokes(s, 4, 6.0, 26.2, 21.4, 23.9, 0.8, bow=30, kind=STEEL)
    s.lathe((14.8, 0, 0), X, [(2.95, 0), (4.6, 0), (4.8, 3.6), (7.6, 5.4), (7.8, 6.6), (7.0, 8.4), (4.8, 10.2), (3.4, 10.8), (2.95, 10.4)], 24, kind=PAINT, touch=0.15, size=5.0)
    ratchet(s, 10.2, 15.4, 16.8, touch=0.2, grease=0.3)
    s.lathe((22.4, 0, 27), X, [(2.0, 0), (2.4, 0.4), (2.4, 2.8), (2.0, 3.2)], 14, kind=STEEL, touch=0.6, size=3.0)
    knob(s, [(1.8, 26.6), (2.2, 27.2), (2.0, 29.6), (2.0, 31.4), (2.35, 34.6), (2.45, 36.6), (2.2, 38.4), (1.7, 39.0)])


# --- Stratum 6, the planet and its control room: a fine instrument, sand-colored, brass and dark wood ------------------------

def planet_lever_base(s):
    shell(s, [(0, -13.4, 13.4, -20.5, 25, 5), (1.0, -13.4, 13.4, -20.5, 25, 5), (1.4, -13.0, 13.0, -20.1, 24.6, 4.6)], fine=5.4, size=2.0)
    shell(s, [(1.2, -12.4, 12.4, -19.5, 24.0, 4.2), (2.0, -12.4, 12.4, -19.5, 24.0, 4.2), (2.5, -11.9, 11.9, -19.0, 23.5, 3.8)], fine=5.4, size=2.0)
    outline = [(2.3, -13.0)] + arc(0, 0, 12.2, -72, 72, max(8, round(22 * s.sides))) + [(2.3, 13.0)]
    for out in (-1, 1):
        y = lambda a, b: (a, b) if out > 0 else (-b, -a)
        s.side(outline, *y(2.0, 6.6), chamfer=0.5)
        quadrant(s, 11.6, 12.75, -70, 70, *y(1.9, 2.7), n=22, kind=BRASS, touch=0.7)
        quadrant(s, 11.0, 12.5, -72, 72, *y(6.2, 7.1), n=22, kind=BRASS, touch=0.25)
        for a in range(-45, 46, 15):                # one feels where the arm is
            s.rivet(polar(12.15, a, 4.3 * out), polar(1, a), r=0.5 if a % 45 else 0.85, kind=BRASS, touch=0.5)
        s.lathe((0, 6.4 * out, 0), (0, out, 0), [(6.0, 0), (6.0, 0.7), (5.6, 1.0), (4.6, 1.0), (4.4, 1.5), (1.2, 1.9)], 22, kind=BRASS, size=3.0)
    s.side([(2.3, -9)] + arc(0, 0, 7.0, -64, 64, 8) + [(2.3, 9)], -2.1, 2.1, chamfer=0, kind=IRON, grease=0.6)
    for q in (-1, 1):
        s.side([(2.3, q * 8), (3.9, q * 6.6), (7.2, q * 10.0), (5.2, q * 11.2), (2.3, q * 12.6)], -2.1, 2.1, chamfer=0.1, kind=SECOND)
    s.eye((2.5, 9.0, 18.0), high=0.5, kind=BRASS)
    for y, z in ((-9.2, 20.8), (-9.2, -16.4), (9.2, -16.4)):
        s.screw((2.5, y, z), r=0.8, kind=BRASS)
    for y in (-2.6, 2.6):
        into_wall(s, y, -16.8, -23.4, 0.95, x=3.6, kind=BRASS, bend=2.2, flange=1.8, nut=False)
    s.box(2.2, 5.4, -5.4, 5.4, -18.4, -15.6, chamfer=0.6, kind=BRASS)


def planet_lever_handle(s):
    blade(s, ((2.0, 1.9, 1.05), (12, 1.6, 1.0), (18, 1.25, 1.0), (22.6, 1.15, 1.05)), kind=STEEL, touch=to_hand(16, 26, 0.7), cut=0.45, grease=lambda p: 0.4 if p[0] < 10 else 0.0)
    s.lathe((20.6, 0, 0), X, [(1.5, 0), (1.85, 0.3), (1.7, 0.9), (2.0, 1.4), (2.15, 1.9), (2.15, 2.4), (1.7, 2.7)], 18, kind=BRASS, touch=0.75)
    fork(s, 22.4, 0.95, BRASS, [(1.7, -5.8), (1.8, -5.2), (2.0, -2.8), (2.1, 0), (2.0, 2.8), (1.8, 5.2), (1.7, 5.8)], [(1.85, 0), (2.15, 0.3), (2.15, 1.2), (1.7, 1.75), (0.9, 2.05), (0.3, 2.08)], 18)


def planet_button(s):
    shell(s, [(0, -12.8, 12.8, -17, 18, 5), (0.9, -12.8, 12.8, -17, 18, 5), (1.3, -12.4, 12.4, -16.6, 17.6, 4.6)], fine=4.2, size=2.0)
    shell(s, [(1.1, -11.6, 11.6, -15.8, 16.8, 4.2), (4.0, -11.2, 11.2, -15.4, 16.4, 4.0), (4.6, -10.6, 10.6, -14.8, 15.8, 3.6)], fine=4.2, size=3.0)
    s.lathe((4.4, 0, 0), X, [(10.0, 0), (10.0, 0.8), (9.5, 1.5), (8.9, 1.7), (8.4, 1.4), (8.3, 0.4)], 30, kind=BRASS, touch=0.35, size=2.0)
    s.lathe((0, 0, 0), X, [(7.9, 4.6), (7.9, 9.6), (7.4, 11.2), (6.0, 12.3), (3.8, 12.85), (0.3, 13.0)], 30, disc=True, kind=GRIP, touch=lambda p: 0.85 if p[0] > 11.5 else 0.25, size=5.0)
    s.lathe((0, 0, 0), X, [(8.15, 6.2), (8.15, 6.8), (7.9, 7.0)], 26, kind=BRASS, touch=0.4, size=0.6)
    s.eye((4.6, 0, 13.1), high=0.2, kind=BRASS)
    for y in (-1.8, 1.8):
        into_wall(s, y, -14.6, -20.4, 0.85, x=2.6, kind=BRASS, bend=1.7, flange=1.7, nut=False)


def planet_crank_base(s):
    s.lathe((0, 0, 0), X, [(20.8, 0), (20.8, 0.9), (20.4, 1.3), (19.4, 1.4), (19.2, 2.2), (18.6, 2.6)], 36, size=3.0, fine=5.0)
    s.lathe((0, 0, 0), X, [(18.6, 2.6), (15.6, 3.4), (15.0, 4.2), (13.4, 7.0), (10.4, 9.4), (8.0, 10.2), (7.8, 11.6), (7.0, 12.2), (2.8, 12.2)], 32, size=9.0, fine=5.0)
    s.lathe((2.4, 0, 0), X, [(17.4, 0), (17.4, 0.8), (17.0, 1.1), (16.4, 1.1)], 32, kind=BRASS, size=1.0)
    s.lathe((11.4, 0, 0), X, [(8.3, 0), (8.3, 0.8), (7.9, 1.1), (6.6, 1.1)], 24, kind=BRASS, size=1.0)
    for a in range(30, 390, 60):
        s.screw((1.3, 18.9 * math.cos(math.radians(a)) * 1.04, 18.9 * math.sin(math.radians(a)) * 1.04), r=0.7, kind=BRASS)
    s.lathe((12.0, 0, 0), X, [(2.7, 0), (2.7, 15.2)], 14, kind=STEEL, grease=0.3)
    s.eye((26.4, 0, 0), high=0.5, kind=BRASS)
    pawl(s, 16.2, 10.2, kind=BRASS)
    # A fluted half column down to where it goes into the wall
    shell(s, [(0, -7.4, 7.4, -44, -16, 2.0), (4.6, -7.4, 7.4, -44, -16, 2.0), (5.2, -6.8, 6.8, -43.4, -16, 1.6)], fine=5.0, size=6.0)
    for y in (-4.4, 0.0, 4.4):
        s.path([(5.2, y, -40.0), (5.2, y, -19.6)], 1.35, 10, size=1.2)
    for z in (-42.4, -18.0):
        s.box(0, 6.6, -7.9, 7.9, z - 1.1, z + 1.1, chamfer=0.5, kind=BRASS)


def planet_crank_wheel(s):
    rim(s, 27, 24, 1.75, kind=GRIP, touch=0.75, sides=12)
    for a in (45, 135, 225, 315):                   # brass where two pieces of wood meet, and a spoke
        s.path([around(27, a + 26 * 0.5 + d, 24) for d in (-5, -2.5, 0, 2.5, 5)], 1.95, 12, up=X, kind=BRASS, touch=0.6, size=3.0)
    spokes(s, 4, 4.8, 25.8, 20.8, 23.9, 0.95, bow=26, kind=BRASS)
    s.lathe((14.8, 0, 0), X, [(2.95, 0), (5.2, 0), (5.2, 2.2), (4.6, 3.4), (5.6, 5.4), (5.8, 7.4), (4.9, 9.4), (4.2, 10.6), (3.0, 10.8), (2.95, 10.2)], 22, kind=BRASS, touch=0.2, size=5.0)
    ratchet(s, 10.2, 15.4, 16.8, kind=BRASS, touch=0.25, grease=0.2)
    s.lathe((22.2, 0, 27), X, [(2.2, 0), (2.6, 0.4), (2.6, 3.0), (2.2, 3.4)], 16, kind=BRASS, touch=0.6, size=3.0)
    knob(s, [(1.8, 26.6), (2.1, 27.2), (2.0, 28.4), (2.35, 31.6), (2.45, 34.4), (2.2, 37.0), (1.7, 38.9)], collar=BRASS, sides=16)


# --- Handles on a chain. The links are the same everywhere, SM_Chain hangs above them --------------------------------

SLEEVE = 54.0           # as long, because the upper part of the chain hides in it and must not be seen between the links above
OPENING = 4.6


def hanging(s, collar, deep=1.6):
    """On the middle of the handle: a lamp on both sides, whose collars begin at `deep`, a hook and the chain above it."""
    for out in (1, -1):
        s.eye((deep * out, 0, 0), (out, 0, 0), high=0.3, kind=collar, r=1.35, hood=s.detail < 2)
    # A forged hook that turns in the casting. The lowest link hangs in it, so its wire has to pass above the lower end of that link
    s.lathe((0, 0, 3.6), Z, [(1.7, 0), (1.7, 0.7), (1.2, 1.2)], 12, kind=collar, size=2.0)
    r, big = 1.0, 2.25
    bow = [(big * math.sin(math.radians(a)), 0, 7.55 + big * math.cos(math.radians(a))) for a in range(180, -91, -30)]
    s.path([(0, 0, 4.2), *bow, (-big - 0.75, 0, 6.7)], [0.95, 1.0, 1.05, 1.05, 1.0, 0.95, 0.9, 0.85, 0.78, 0.7, 0.62, 0.45], 8, kind=IRON, touch=0.25, size=2.0)
    s.path([(-0.35, 0, 5.6), (-1.5, 0, 6.2), (-2.35, 0, 7.6)], 0.28, section=[(-1.6, -0.6), (1.6, -0.6), (1.6, 0.6), (-1.6, 0.6)], kind=STEEL, size=0.7)      # keeps it closed
    z, flat = 14.2, True
    while z < 98:
        link(s, (0, 0, z), 14.6, 6.8, r, flat, sides=8 if z < 45 else 5)
        z, flat = z + 12.5, not flat
    return s


def shaft_chain_handle(s):
    s.path([(0, -13.2, 0), (0, -3.0, 0), (0, 3.0, 0), (0, 13.2, 0)], 1.3, 10, kind=IRON, size=3.0)
    s.box(-2.2, 2.2, -3.2, 3.2, -3.1, 3.9, chamfer=0.7, kind=PAINT, touch=0.25)
    for out in (1, -1):
        grip(s, (0, 0, 0), (0, out, 0), [(1.8, 3.2), (2.05, 4.0), (2.15, 8.0), (2.05, 12.0), (1.8, 12.8)], 14)
        s.lathe((0, 12.6 * out, 0), (0, out, 0), [(2.3, 0), (2.7, 0.3), (2.7, 0.9), (2.2, 1.4), (0.8, 1.7)], 14, kind=STEEL, touch=0.8)
    hanging(s, PAINT)


def shaft_chain_sleeve(s):
    s.lathe((0, 0, 0), Z, [(OPENING, 5.0), (OPENING, 0.2), (OPENING + 0.5, 0), (6.2, 0.2), (6.2, 2.2), (5.7, 2.8), (5.7, 24), (6.1, 24.6), (6.1, 26.6), (5.7, 27.2), (5.7, 47), (6.2, 47.6), (6.2, 49.6), (5.2, 51), (3.0, SLEEVE), (1.4, SLEEVE)], 20, size=99.0, fine=6.0)
    for a in range(0, 360, 90):
        c, d = math.cos(math.radians(a + 45)), math.sin(math.radians(a + 45))
        s.bar((5.9 * c, 5.9 * d, 2.4), (5.9 * c, 5.9 * d, 24.6), 1.1, 0.9, up=(c, d, 0), size=1.0)
        s.bolt((6.0 * c, 6.0 * d, 48.6), (c, d, 0), r=0.7, washer=False)
        s.bolt((6.0 * c, 6.0 * d, 25.6), (c, d, 0), r=0.6, washer=False)


def works_chain_handle(s):
    s.path([(0, -13.6, 0), (0, -9, 0.2), (0, 0, 0.9), (0, 9, 0.2), (0, 13.6, 0)], [1.75, 1.95, 2.3, 1.95, 1.75], 12, kind=GRIP, touch=lambda p: 1.0 if abs(p[1]) > 4 else 0.4, size=4.0)
    for out in (1, -1):
        s.lathe((0, 12.9 * out, 0), (0, out, 0), [(1.6, 0), (2.4, 0.4), (2.75, 1.0), (2.4, 1.6), (0.8, 1.9)], 12, kind=GRIP, touch=1.0, size=3.0)
    s.box(-2.4, 2.4, -3.2, 3.2, -3.3, 4.0, chamfer=0.8, kind=IRON, touch=0.3)
    hanging(s, IRON)


def works_chain_sleeve(s):
    s.lathe((0, 0, 0), Z, [(OPENING, 5.0), (OPENING, 0.2), (6.4, 0), (6.4, 3.4), (5.4, 4.4), (5.4, 45), (6.4, 46), (6.4, 50), (4.0, SLEEVE), (1.4, SLEEVE)], 12, kind=IRON, size=99.0, fine=6.0)
    for z in (12, 21, 30, 39):
        s.lathe((0, 0, z), Z, [(5.4, 0), (6.1, 0.3), (6.1, 1.9), (5.4, 2.2)], 12, kind=PAINT, size=2.0)
    for a in range(0, 360, 60):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.bolt((6.2 * c, 6.2 * d, 48.0), (c, d, 0), r=0.8, washer=False)


BAR = 33.0           # where the hand holds a lever, see AStratumLever::GetGrip


def fork(s, start, r, kind, rows, bosses, sides=16, touch=0.8, grip_touch=0.85):
    """The end of a lever: the arm splits at `start` and holds a bar across, with room for a whole fist. The hand holds the bar like a rung, so the wrist is free while the arm turns.
    `rows`: outline of the bar as (radius, y), `bosses`: that of the ends, y counted from the outer face of the bar."""
    wide = 6.7
    for out in (1, -1):
        s.conduit([(start, 0.35 * out, 0), (start + 5.2, wide * out, 0), (BAR, wide * out, 0)], r, 2.4, 10, kind=kind, touch=to_hand(start, BAR - 3, touch))
        s.lathe((BAR, (wide - 1.0) * out, 0), (0, out, 0), bosses, sides, kind=kind, touch=0.8)
    grip(s, (BAR, 0, 0), (0, 1, 0), rows, sides, touch=grip_touch)


def cisterns_chain_handle(s):
    s.path([(0, -13.0, 0), (0, 13.0, 0)], 1.35, 10, kind=BRASS, size=3.0)
    s.lathe((0, 0, -3.4), Z, [(1.2, 0), (2.8, 0.7), (3.3, 2.2), (3.4, 3.4), (3.2, 5.0), (2.4, 6.6), (1.6, 7.2)], 18, kind=BRASS, touch=0.3, size=5.0)
    for out in (1, -1):
        rows = [(1.8, 3.6)]
        for i in range(4 if s.detail < 2 else 0):
            q = 4.0 + 2.1 * i
            rows += [(2.15, q), (2.18, q + 1.3), (1.92, q + 1.6), (1.92, q + 1.85)]
        grip(s, (0, 0, 0), (0, out, 0), rows + [(2.15, 12.5), (1.9, 12.9)], 14)
        s.lathe((0, 12.7 * out, 0), (0, out, 0), [(2.2, 0), (2.6, 0.4), (2.5, 1.0), (1.8, 1.5), (0.5, 1.75)], 14, kind=BRASS, touch=0.8)
    hanging(s, BRASS, 2.5)


def cisterns_chain_sleeve(s):
    s.lathe((0, 0, 0), Z, [(OPENING, 5.0), (OPENING, 0.4), (6.0, 0), (6.5, 0.6), (6.3, 2.0), (5.4, 5.6), (5.0, 11), (5.0, 42), (5.6, 46), (5.4, 49), (3.6, 52), (1.6, SLEEVE), (1.2, SLEEVE)], 22, kind=PAINT, size=99.0, fine=6.0)
    for z in (11, 25, 40):
        s.lathe((0, 0, z), Z, [(5.0, 0), (5.7, 0.3), (5.7, 1.3), (5.0, 1.6)], 22, kind=BRASS, size=1.5)
    s.lathe((0, 0, -0.5), Z, [(4.5, 0.2), (4.5, 0), (5.9, 0), (6.1, 0.9)], 22, kind=RUBBER, size=1.0)


def layer_chain_handle(s):
    """A bent bar, closed to a triangle by its weld."""
    s.conduit([(0, 0.6, 4.6), (0, 12.6, 0.9), (0, 13.4, 0), (0, 12.6, -0.2)], 0.8, 0.8, 8, kind=IRON, touch=0.3, size=1.6)
    s.conduit([(0, -0.6, 4.6), (0, -12.6, 0.9), (0, -13.4, 0), (0, -12.6, -0.2)], 0.8, 0.8, 8, kind=IRON, touch=0.3, size=1.6)
    s.path([(0, -13.6, 0), (0, 13.6, 0)], 1.35, 10, kind=IRON, touch=0.6, size=3.0)
    s.box(-1.9, 1.9, -2.8, 2.8, -2.8, 4.6, chamfer=0.25, kind=STEEL, touch=0.2)
    for out in (1, -1):
        grip(s, (0, 0, 0), (0, out, 0), [(1.4, 3.1), (1.95, 3.4), (2.1, 6.0), (2.05, 9.0), (2.18, 11.6), (1.4, 12.0)], 12)
        s.weld([(0.3, 13.0 * out, 1.0), (-0.3, 13.6 * out, 0.8)], 0.5)
    hanging(s, STEEL)


def layer_chain_sleeve(s):
    s.lathe((0, 0, 0), Z, [(OPENING, 5.0), (OPENING, 0.1), (5.7, 0), (5.7, 30.0), (5.7, 50.0), (1.4, 50.4)], 16, kind=IRON, size=99.0, fine=6.0)
    s.lathe((0.2, 0, 27.0), Z, [(5.7, 0), (6.3, 0.05), (6.3, 6.4), (5.7, 6.5)], 16, kind=STEEL, size=3.0)
    for z in (27.0, 33.5, 50.2):
        n = 20
        s.weld([(5.9 * math.cos(math.tau * i / n), 5.9 * math.sin(math.tau * i / n), z) for i in range(n + 1)], 0.5, step=0.9)
    s.path([(0, -3.0, 49.6), (0, -2.6, 52.6), (0, 0, SLEEVE), (0, 2.6, 52.6), (0, 3.0, 49.6)], 0.95, 8, kind=IRON, size=2.0)


def mist_chain_handle(s):
    s.path([(0, -12.8, 0), (0, 12.8, 0)], 1.1, 10, kind=STEEL, size=3.0)
    shell_ = [(-2.0, 2.6), (-1.2, 3.2), (1.2, 3.2), (2.0, 2.6)]
    s.loft([[(x, y, z) for y, z in round_rect(-r, r, -r, r + 0.8, 1.6, 3)] for x, r in shell_], kind=PAINT, touch=0.2, size=4.0)
    for out in (1, -1):
        grip(s, (0, 0, 0), (0, out, 0), [(1.6, 3.4), (2.1, 3.9), (2.0, 6.0), (2.0, 9.0), (2.25, 11.6), (2.1, 13.0), (1.4, 13.7), (0.4, 13.9)], 16)
    hanging(s, SECOND, 1.3)


def mist_chain_sleeve(s):
    s.lathe((0, 0, 0), Z, [(OPENING, 5.0), (OPENING, 0.4), (5.0, 0), (5.7, 0.3), (5.9, 1.2), (5.9, 47.5), (5.4, 50.0), (3.4, 52.6), (1.4, SLEEVE)], 24, size=99.0, fine=6.0)
    for z in (3.4, 45.2):
        s.lathe((0, 0, z), Z, [(5.9, 0), (6.15, 0.15), (6.15, 1.15), (5.9, 1.3)], 24, kind=STEEL, size=1.0)
    for z in (12.0, 38.0):
        s.screw((5.85, 0, z), r=0.6)


def planet_chain_handle(s):
    s.path([(0, -12.6, 0), (0, 12.6, 0)], 1.1, 10, kind=STEEL, size=3.0)
    s.lathe((0, 0, -3.2), Z, [(0.6, 0), (2.4, 0.5), (3.2, 1.8), (3.4, 3.2), (3.0, 5.2), (2.2, 6.4), (1.6, 7.2)], 20, kind=BRASS, touch=0.4, size=5.0)
    for out in (1, -1):
        s.lathe((0, 3.0 * out, 0), (0, out, 0), [(2.2, 0), (2.4, 0.5), (2.0, 1.0)], 16, kind=BRASS, touch=0.5, size=2.0)
        grip(s, (0, 0, 0), (0, out, 0), [(1.75, 3.9), (1.9, 4.6), (2.15, 8.0), (2.05, 11.0), (1.75, 12.6)], 16)
        s.lathe((0, 12.4 * out, 0), (0, out, 0), [(1.95, 0), (2.4, 0.4), (2.35, 1.0), (1.6, 1.6), (0.4, 1.85)], 16, kind=BRASS, touch=0.8)
    hanging(s, BRASS, 2.5)


def planet_chain_sleeve(s):
    s.lathe((0, 0, 0), Z, [(OPENING, 5.0), (OPENING, 0.4), (5.0, 0), (6.2, 0.2), (6.3, 1.4), (5.6, 2.2), (5.6, 46.8), (6.3, 47.6), (6.2, 48.8), (4.8, 50.4), (2.6, 51.6), (2.2, 53.0), (1.4, SLEEVE)], 24, size=99.0, fine=6.0)
    for z in (4.0, 23.5, 43.0):
        s.lathe((0, 0, z), Z, [(5.6, 0), (6.0, 0.3), (6.0, 1.5), (5.6, 1.8)], 24, kind=BRASS, size=1.5)


def back_cover(s, y0, y1, z0, z1, kind=PAINT, deep=5.4):
    """What one sees of a lever that hangs on a post and not on a wall. In a wall nobody sees it."""
    s.box(-1.3, 0.4, y0 - 1.8, y1 + 1.8, z0 - 1.8, z1 + 1.8, chamfer=0.35, kind=IRON, fine=9.0)
    s.box(-deep, -1.0, y0, y1, z0, z1, chamfer=1.1, kind=kind, fine=9.0)
    if s.detail > 1:
        return
    wide = y1 - y0
    for q in (0.28, 0.72):                          # ribs
        s.box(-deep - 1.1, -deep + 0.3, y0 + q * wide - 0.7, y0 + q * wide + 0.7, z0 + 3.5, z1 - 3.5, chamfer=0.4, kind=kind)
    for y in (y0 + 2.2, y1 - 2.2):
        for z in (z0 + 2.4, z1 - 2.4):
            s.lathe((-deep + 0.05, y, z), (-1, 0, 0), [(1.5, 0), (1.5, 0.25), (0.95, 0.3), (0.95, 0.95), (0.7, 1.15), (0.0, 1.15)], 6, kind=STEEL, size=1.5)
    # The cable leaves at the bottom
    y = y0 + 0.5 * wide
    s.lathe((-2.9, y, z0 + 0.3), (0, 0, -1), [(1.9, 0), (1.9, 1.6), (1.4, 2.0), (1.4, 3.2)], 6, kind=BRASS, size=1.6)
    s.path([(-2.9, y, z0 - 1.5), (-2.9, y, z0 - 9.0), (-2.2, y, z0 - 15.0)], 0.95, 8, kind=RUBBER, size=3.0)


# --- Beside the levers that move something large ----------------------------------------------------------------------------
# A pin through the arm of the handle takes a rack with it, the rack turns a wheel, and the wheel lifts a weight. StratumLever.cpp moves the parts and knows LINK_PIN and
# LINK_WHEEL. To the right of the lever as one looks at it, that is -Y. The weight never comes to the left of its axis, so no hand is ever in its way.
LINK_PIN = 18.0         # from the axis of the lever
LINK_WHEEL = 10.4       # radius at which the teeth meet
LINK_AXIS = -32.8       # y of the wheel
LINK_ARM = 37.0


def link_base(s, family):
    back_cover(s, -43.5, -19.5, -37, 40, kind=IRON if family in ('works', 'layer') else PAINT, deep=3.6)
    s.plate(-46, -17, -40, 43, 0, 2.2, r=2.6 if family not in ('works', 'layer') else 0.8, chamfer=0.5, fine=5.0, kind=IRON if family in ('works', 'layer') else PAINT)
    for z in (28.4, -30.4):                         # straps over the plate of the lever, they hold it where there is no wall behind
        s.box(0, 1.5, -18, 19.5, z - 1.7, z + 1.7, chamfer=0.3, kind=IRON)
        s.bolt((1.5, 17.0, z), r=0.9)
        s.bolt((1.5, -15.4, z), r=0.9)
    for y, z in ((-42.6, 39.4), (-42.6, -36.4), (-20.6, 39.8), (-20.6, -36.8)):
        s.bolt((2.2, y, z), r=1.1)
    # Bearing of the wheel, held by ribs
    s.lathe((2.0, LINK_AXIS, 0), X, [(12.6, 0), (12.2, 1.2), (8.6, 3.0), (6.6, 6.2), (5.6, 6.6)], 26, kind=IRON if family != 'cisterns' else BRASS, size=6.0, fine=5.0)
    for a in range(20, 360, 60):
        s.bolt((3.0, LINK_AXIS + 10.6 * math.cos(math.radians(a)), 10.6 * math.sin(math.radians(a))), r=0.7, washer=False)
    s.lathe((8.4, LINK_AXIS, 0), X, [(2.2, 0), (2.2, 13.4)], 14, kind=STEEL, grease=0.8)
    s.lathe((21.6, LINK_AXIS, 0), X, [(3.0, 0), (3.0, 1.2), (2.3, 1.7), (0.6, 1.8)], 6, kind=STEEL, size=2.0)
    # Two guides in which the rack runs
    for z in (33.5, -34.0):
        s.box(2.0, 14.8, -25.0, -16.8, z - 2.6, z + 2.6, chamfer=0.5, kind=IRON, grease=0.4)
        s.bolt((14.8, -20.9, z), r=0.95)
        s.lathe((11.0, -20.9, z + 2.6), Z, [(3.2, 0), (3.0, 0.7)], 14, kind=BRASS, grease=0.7, size=1.5)
    # What the weight comes to rest on, up and down
    for a, r in ((-3, 21.5), (163, 21.5)):
        y, z = LINK_AXIS - r * math.sin(math.radians(a)), r * math.cos(math.radians(a))
        s.box(2.0, 17.6, y - 1.9, y + 1.9, z - 1.4, z + 1.4, chamfer=0.3, kind=IRON)
        s.box(14.4, 18.4, y - 2.3, y + 2.3, z - 1.9, z + 1.9, chamfer=0.6, kind=RUBBER)


def link_rack(s, family):
    """Goes up and down with the pin. Origin at the axis of the lever."""
    pitch, first = math.tau * LINK_WHEEL / 14, -24.5
    outline = [(-18.6, -49), (-18.6, 53)] + [(-22.4, 53)]
    if s.detail < 2:
        n = int(49 / pitch)
        for i in range(n, 0, -1):                   # teeth, from the top down
            z = first + pitch * i
            outline += [(-22.4, z), (-24.2, z - 0.28 * pitch), (-24.2, z - 0.5 * pitch), (-22.4, z - 0.78 * pitch)]
    outline += [(-22.4, -49)]
    s.prism(outline[::-1], 9.0, 13.0, chamfer=0.2, kind=STEEL, grease=0.55, size=4.0)
    for z in (-50.5, 53):
        s.box(8.2, 13.8, -23.6, -17.6, z, z + 1.6, chamfer=0.4, kind=IRON)
    # The slot for the pin
    for z0, z1 in ((-4.6, -1.35), (1.35, 4.6)):
        s.box(8.8, 21.6, -19.6, -17.4, z0, z1, chamfer=0.35, kind=STEEL, touch=0.35, grease=0.4)
    s.box(20.2, 22.0, -19.7, -17.3, -4.6, 4.6, chamfer=0.4, kind=STEEL)
    s.box(8.4, 13.6, -23.0, -17.4, -6.6, 6.6, chamfer=0.4, kind=IRON)


def link_pin(s, family):
    """Sits in the arm of the handle and turns with it. Origin and axis as the handle."""
    s.lathe((LINK_PIN, 2.4, 0), (0, -1, 0), [(0.6, -0.5), (2.0, 0), (2.0, 1.0), (1.05, 1.3), (1.05, 21.6), (1.9, 21.7), (1.9, 22.7), (1.4, 23.0), (0.4, 23.0)], 12, kind=STEEL, touch=0.3, grease=0.3)
    s.lathe((LINK_PIN, -1.6, 0), (0, -1, 0), [(1.05, 0), (2.0, 0.2), (2.0, 1.4), (1.05, 1.6)], 6, kind=STEEL, size=2.0)


def link_weight(s, family):
    """The wheel and what it lifts. Origin on the axis of the wheel, the arm points up."""
    n = 14
    if s.detail >= 2:
        s.lathe((9.2, 0, 0), X, [(LINK_WHEEL, 0), (LINK_WHEEL, 3.6)], 12, kind=STEEL, size=4.0)
    else:
        teeth = []
        for i in range(n):
            a = 360 * (i + 0.5) / n
            teeth += [around(LINK_WHEEL + d, a + 360 / n * q, 0)[1:] for d, q in ((-0.9, 0.0), (0.9, 0.28), (0.9, 0.5), (-0.9, 0.78))]
        s.prism(teeth, 9.2, 12.8, chamfer=0.2, kind=STEEL, grease=0.6, size=4.0)
    s.lathe((8.8, 0, 0), X, [(4.6, 0), (4.6, 5.0), (4.0, 5.6), (4.0, 10.4), (3.4, 11.0), (2.3, 11.0)], 18, kind=IRON, size=4.0)
    # The arm, with a short end on the other side
    s.prism([(-1.6, -10.5), (1.6, -10.5), (2.7, 0), (1.5, LINK_ARM + 4), (-1.5, LINK_ARM + 4), (-2.7, 0)], 14.6, 17.6, chamfer=0.45, kind=IRON, size=4.0)
    at = LINK_ARM
    if family == 'works':                           # plates, as many as somebody needed
        s.lathe((16.1, 0, at - 13), Z, [(1.3, 0), (1.3, 21)], 10, kind=STEEL)
        for i, wide in enumerate((8.0, 8.0, 7.2, 8.0, 5.6)):
            s.box(12.6 - 0.2 * (i % 2), 20.4, -wide, wide, at - 9 + 3.1 * i, at - 6.2 + 3.1 * i, chamfer=0.4, kind=IRON if i != 2 else PAINT)
        s.lathe((16.1, 0, at + 6.6), Z, [(2.4, 0), (2.4, 1.8)], 6, kind=STEEL, size=2.0)
    elif family == 'cisterns':                      # a ball
        s.lathe((16.1, 0, at), Z, [(8.2 * math.cos(math.radians(a)), 8.2 * math.sin(math.radians(a))) for a in (-80, -60, -40, -20, 0, 20, 40, 60, 80)], 22, kind=BRASS, size=9.0, fine=5.0)
        s.lathe((16.1, 0, at), Z, [(8.2, -0.8), (8.7, -0.5), (8.7, 0.5), (8.2, 0.8)], 22, kind=PAINT, size=1.5)
        s.lathe((16.1, 0, at + 8.0), Z, [(2.2, 0), (2.2, 1.8)], 6, kind=STEEL, size=2.0)
    elif family == 'layer':                         # what somebody found, tied to the arm
        for i, (y, r, long) in enumerate(((-5.0, 4.3, 15.0), (4.4, 4.9, 12.0), (-0.2, 3.4, 18.0))):
            x = 16.1 + (3.6 if i == 2 else 0)
            s.lathe((x, y, at - long / 2), Z, [(0.7 * r, 0.3), (0.72 * r, 0), (r, 0), (r, long), (0.72 * r, long), (0.7 * r, long - 0.3)], 14, kind=IRON if i else SECOND, size=5.0)
        for z in (at - 3.6, at + 2.8):
            s.path([(13.0, -8.8, z), (20.5, -8.6, z + 0.5), (23.4, -0.5, z), (20.6, 8.6, z - 0.4), (12.6, 8.4, z), (13.2, 0, z)], 0.42, 6, closed=True, kind=STEEL)
    elif family == 'mist':                          # a drum with smooth edges
        s.lathe((11.6, 0, at), X, [(6.6, 0), (8.6, 0.7), (9.2, 2.2), (9.2, 7.2), (8.6, 8.7), (6.6, 9.4), (2.4, 9.4)], 26, kind=PAINT, size=9.0, fine=5.0)
        s.lathe((14.9, 0, at), X, [(9.2, 0), (9.6, 0.4), (9.6, 2.0), (9.2, 2.4)], 26, kind=RUBBER, size=1.6)
        s.bolt((21.0, 0, at), r=1.5)
    else:                                           # cast in one piece, with a rim
        s.lathe((12.4, 0, at), X, [(9.4, 0), (9.8, 0.5), (9.8, 6.2), (9.2, 6.9), (7.6, 6.9), (7.0, 6.0), (3.6, 6.0), (3.2, 6.9), (1.0, 6.9)], 26, kind=IRON if family == 'shaft' else BRASS, size=8.0, fine=5.0)
        s.bolt((19.2, 0, at), r=1.4)
        for a in (90, 210, 330):
            s.bar((18.5, 3.4 * math.cos(math.radians(a)), at + 3.4 * math.sin(math.radians(a))), (18.5, 7.2 * math.cos(math.radians(a)), at + 7.2 * math.sin(math.radians(a))), 1.4, 1.0, up=X)


# --- Not a control: shows on a ruler where something that moves is ------------------------------------------------------

def index(s):
    """A steel finger in a clamp, on a wall at x = 0, from y -31 to +15. Its thin end is what one reads. Made for the ruler of the column in the stacks."""
    s.plate(-31, -14, -9.5, 9.5, 0, 1.2, r=1.2, chamfer=0.3, kind=IRON, fine=5.0)
    for y in (-28.4, -16.6):
        for z in (-6.8, 6.8):
            s.bolt((1.2, y, z), r=1.0)
    s.plate(-27.5, -17.5, -5.6, 5.6, 1.0, 5.8, r=0.8, chamfer=0.7, kind=IRON)
    for z in (-2.8, 2.8):
        s.bolt((5.8, -22.5, z), r=0.85)
    # Broad where it is held and thin at the ruler, painted at that end so that one sees it from the other side
    s.prism([(-19, -4.4), (-8, -4.0), (0, -2.9), (0, 2.9), (-8, 4.0), (-19, 4.4)], 1.6, 3.6, chamfer=0.4, kind=STEEL, touch=0.2)
    s.prism([(-0.3, -2.9), (13.2, -1.0), (14.6, -0.5), (14.6, 0.5), (13.2, 1.0), (-0.3, 2.9)], 1.5, 3.7, chamfer=0.3, kind=PAINT, size=3.0)
    return s.path([(3.3, -14.0, 0), (4.8, -11.5, 0), (4.8, -4.5, 0), (3.3, -2.4, 0)], 0.6, 8, kind=STEEL, touch=0.4)     # to set it by hand


# --- Colors and wear --------------------------------------------------------------------------------------------------
# Every kind of surface has a coat and what is below it, seen where hands and edges wore it off. `Hold`: how well the coat holds, about 0.2 to 0.9.
# In the order PAINT, IRON, STEEL, BRASS, GRIP, RUBBER, GLASS, SECOND

STEEL_BARE = (0.235, 0.235, 0.24)
RUBBER_ = (0.020, 0.0205, 0.022)
NONE = (0.0, 0.0, 0.0)


def look(paint, second, grip_coat, grip_worn, wrap, iron=(0.046, 0.048, 0.051), steel=(0.105, 0.106, 0.110), brass=(0.095, 0.074, 0.040), bright=(0.36, 0.255, 0.115),
         hold=(0.52, 0.62, 0.42, 0.50, 0.62, 0.95, 9.0, 0.52), rust=(0.9, 0.35, 0.22, 0.0, 0.0, 0.0, 0.0, 0.9), rust_color=(0.085, 0.041, 0.022),
         rough=(0.46, 0.62, 0.50, 0.55, 0.78, 0.74, 0.1, 0.46), worn=(0.36, 0.34, 0.27, 0.26, 0.40, 0.50, 0.1, 0.36), grip_metal=0.0, dust=0.55, dust_color=(0.10, 0.098, 0.092),
         glow=(1.0, 0.46, 0.13)):
    """`wrap`: pattern of the grip (0 none, 1 cord, 2 tape, 3 wood, 4 rings), distance in cm, depth, its circumference."""
    return {
        'Coat': (paint, iron, steel, brass, grip_coat, RUBBER_, NONE, second),
        'Core': (STEEL_BARE, STEEL_BARE, (0.30, 0.30, 0.305), bright, grip_worn, (0.031, 0.030, 0.029), NONE, STEEL_BARE),
        'CoatRough': rough, 'CoreRough': worn,
        'CoatMetal': (0.0, 0.45, 0.6, 0.35, grip_metal, 0.0, 0.0, 0.0), 'CoreMetal': (0.75, 0.75, 0.85, 0.85, grip_metal, 0.0, 0.0, 0.75),
        'Hold': hold, 'Rust': rust, 'Painted': (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
        'RustColor': rust_color, 'Dust': dust, 'DustColor': dust_color, 'Wrap': wrap, 'Glow': glow,
    }


LOOKS = {
    'Shaft': look((0.050, 0.070, 0.077), (0.085, 0.050, 0.030), (0.150, 0.108, 0.066), (0.072, 0.048, 0.032), (1.0, 0.42, 0.75, 13.8), hold=(0.40, 0.58, 0.42, 0.50, 0.62, 0.95, 9.0, 0.45)),
    'Works': look((0.165, 0.108, 0.048), (0.060, 0.055, 0.050), (0.085, 0.066, 0.052), (0.225, 0.210, 0.190), (0.0, 1.0, 0.0, 13.8), iron=(0.052, 0.045, 0.040), hold=(0.34, 0.60, 0.42, 0.5, 0.42, 0.95, 9.0, 0.45),
                  rust=(1.0, 0.95, 0.55, 0.0, 0.5, 0.0, 0.0, 1.0), rust_color=(0.105, 0.045, 0.019), grip_metal=0.75, worn=(0.36, 0.34, 0.27, 0.26, 0.24, 0.50, 0.1, 0.36), dust=0.6, dust_color=(0.095, 0.070, 0.050),
                  glow=(1.0, 0.41, 0.10)),
    'Cisterns': look((0.034, 0.053, 0.049), (0.05, 0.05, 0.05), (0.024, 0.026, 0.026), (0.040, 0.039, 0.036), (0.0, 1.0, 0.0, 13.8), brass=(0.058, 0.084, 0.071), bright=(0.215, 0.150, 0.080),
                     hold=(0.58, 0.62, 0.42, 0.46, 0.62, 0.95, 9.0, 0.52), rust=(0.8, 0.55, 0.40, 0.0, 0.0, 0.0, 0.0, 0.8), rough=(0.30, 0.45, 0.40, 0.48, 0.60, 0.50, 0.1, 0.40), dust=0.12, glow=(1.0, 0.52, 0.17)),
    'Layer': look((0.040, 0.038, 0.037), (0.110, 0.040, 0.022), (0.092, 0.083, 0.068), (0.045, 0.040, 0.034), (2.0, 2.6, 0.55, 13.4), iron=(0.040, 0.038, 0.037), steel=(0.082, 0.080, 0.080),
                  hold=(0.50, 0.56, 0.44, 0.5, 0.66, 0.95, 9.0, 0.44), rust=(0.8, 0.50, 0.35, 0.0, 0.0, 0.0, 0.0, 0.9), rust_color=(0.070, 0.036, 0.022), dust=0.45, dust_color=(0.050, 0.048, 0.046), glow=(1.0, 0.42, 0.11)),
    'Mist': look((0.130, 0.126, 0.108), (0.115, 0.128, 0.130), (0.020, 0.019, 0.018), (0.033, 0.030, 0.027), (0.0, 1.0, 0.0, 13.8), steel=(0.170, 0.172, 0.175), hold=(0.60, 0.62, 0.46, 0.5, 0.62, 0.95, 9.0, 0.60),
                 rust=(1.0, 0.45, 0.10, 0.0, 0.0, 0.0, 0.0, 0.9), rough=(0.48, 0.55, 0.40, 0.55, 0.36, 0.74, 0.1, 0.42), worn=(0.40, 0.34, 0.24, 0.26, 0.24, 0.50, 0.1, 0.36), dust=0.45, dust_color=(0.105, 0.100, 0.088),
                 glow=(1.0, 0.50, 0.16)),
    'Planet': look((0.325, 0.258, 0.168), (0.060, 0.034, 0.020), (0.080, 0.043, 0.023), (0.128, 0.078, 0.044), (3.0, 1.0, 0.0, 13.8), brass=(0.150, 0.108, 0.050), bright=(0.44, 0.31, 0.135),
                   hold=(0.60, 0.62, 0.44, 0.44, 0.58, 0.95, 9.0, 0.60), rust=(0.7, 0.30, 0.10, 0.0, 0.0, 0.0, 0.0, 0.5), rough=(0.40, 0.55, 0.42, 0.46, 0.44, 0.74, 0.1, 0.40), worn=(0.40, 0.34, 0.24, 0.22, 0.30, 0.50, 0.1, 0.36),
                   dust=0.5, dust_color=(0.33, 0.28, 0.21), glow=(1.0, 0.50, 0.15)),
}
FAMILIES = tuple(LOOKS)
LINKS = ('Link_Base', 'Link_Rack', 'Link_Pin', 'Link_Weight')
KINDS = ('Button', 'Lever_Base', 'Lever_Handle', 'Crank_Base', 'Crank_Wheel', 'Chain_Handle', 'Chain_Sleeve')


def on_lever(p, n):
    """Where a point of the handle is while the lamp of the base shines on it: up or down."""
    for degrees, share in ((45, 0.6), (-45, 0.4)):
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        yield (p[0] * c - p[2] * s, p[1], p[0] * s + p[2] * c), (n[0] * c - n[2] * s, n[1], n[0] * s + n[2] * c), share


def cast(family, kind, detail=0):
    """`kind`: one of KINDS, `Index`, or `Button_` and one of ARROWS for the layer."""
    s = Cast(detail, seed=f'{family} {kind}')
    if kind == 'Index':
        index(s)
    elif kind in LINKS:
        globals()[kind.lower()](s, family.lower())
    elif kind.startswith('Button_'):
        globals()[f'{family.lower()}_button'](s, kind[7:])
    else:
        globals()[f'{family.lower()}_{kind.lower()}'](s)
        if kind == 'Lever_Base':
            back_cover(s, -9.0, 9.0, -15.5, 19.5, kind=IRON if family in ('Works', 'Layer') else PAINT)
    return s


def surface(family, kind, detail=0):
    """Everything build_kit_controls.py needs for one LOD, see Cast.surface()."""
    s = cast(family, kind, detail)
    base = {'Lever_Handle': 'Lever_Base', 'Crank_Wheel': 'Crank_Base'}.get(kind)
    if base:            # the lamp sits in the other mesh and shines on this one
        return s.surface(cast(family, base, detail).lamps, wall=False, poses=on_lever if kind == 'Lever_Handle' else None)
    wall = not kind.startswith('Chain') and kind not in LINKS[1:]
    return s.surface(wall=wall, open_back=0.05 if wall else None)
