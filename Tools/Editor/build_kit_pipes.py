"""Meshes for the places `drain` and `spiral`. Units are cm. Safe to run again. Needs build_kit.py and build_kit_round.py.

    Drain, a pipe of 4 m and what branches off it. The big pipe itself is SM_BigPipe_* (floor at z 0, axis at z 150, inner radius 200)
    SM_Drain_Skylight       400 of the big pipe along +X, with a shaft and a grate in its crown. Under the lid of the shaft (z 700) is room for a lamp
    SM_Drain_Side           400 of the big pipe along +X, with a mouth for the small pipe on +Y. That one begins at (200, 262), going along +Y
    SM_Drain_Skylight_Lining, SM_Drain_Side_Lining     what is not the pipe itself: shaft and grate, niche and plate. Of dark iron, because it faces whoever comes with a lamp and
                            the metal of the pipe is nearly white from there. The same origin
    SM_Drain_Duct           500 of the small pipe along +X. Floor at z 0, axis at z 95, inner radius 130, so 220 high and 177 wide at the floor. Scale it in X
    SM_Drain_Collar         a square plate with a round hole, for a big pipe in a wall. +X out of the wall, front at x 10, back at x -120, floor of the pipe at z 0
    SM_Drain_Collar_Small   the same for the small pipe
    SM_Drain_Grate          bars in the mouth of a small pipe, across X
    SM_Drain_Flap           a round plate in front of the small pipe, +X out of the wall. Slides up between the rails of SM_Drain_Flap_Frame by FLAP_UP
    SM_Drain_Lid            round lid of radius 345, lies on the floor around a hole. Its three rods meet at LID_HUB above it
    SM_Drain_Cap            iron plate on the column of the stairs below that lid, radius 84, 4 high
    SM_Drain_Column         1000 of a round column, stands on z 0. SM_Drain_Capital: its head, 260 high, 480 wide at the top
    SM_Drain_Rings          rings on still water around falling drops, a square of 700

    Spiral, a tank of radius 25 m that leans. All of these are made for the upright tank, place_spiral.py leans them with everything else
    SM_Spiral_Ramp          15 degrees of a ramp on the inside of the wall, 300 wide, rises RAMP_RISE. Origin as SM_Ledge_In_25. Three brackets carry it.
                            _B: the middle one is broken off, _C: the first one, _Bent: the first one came off the wall and hangs askew. The way on it is the same
    SM_Spiral_Ramp_Rail     its railing, bars and posts, no collision
    SM_Spiral_Ramp_Last, SM_Spiral_Ramp_First      7.5 degrees with a broken end: where the ramp stops, and where it goes on. Origin in the middle of these 7.5 degrees. _Iron: what sticks
                            out of the break, the same origin
    SM_Spiral_Platform      a platform of 340 x 340 that hangs level from a trolley, 430 above its floor. Railings at +-Y, open towards +-X
    SM_Spiral_Float         the same size on three drums, for the water. Closed towards the wall (-Y), a board for a lever and a mast with a lamp at +Y. Origin on its deck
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
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_place as rp
importlib.reload(rp)
import round_lib
importlib.reload(round_lib)
from kit_lib import append_buffers, custom, existing, lib, material, mel, new_material, report, static_mesh
from round_lib import ABOVE, BELOW, LEFT, RIGHT, Hull, Line, Round, loft_faces, ngon, rect, smooth_path, upright, wall

# --- Numbers the scripts of the places use as well -----------------------------------------------------------------

BIG, BIG_OUT, BIG_AXIS = rp.PIPE_RADIUS, rp.PIPE_RADIUS + rp.PIPE_SHELL, rp.PIPE_AXIS
SMALL, SMALL_OUT, SMALL_AXIS = 130.0, 138.0, 95.0
SMALL_FLOOR = math.sqrt(SMALL ** 2 - SMALL_AXIS ** 2)       # half its width
SIDE_AT, SIDE_OUT = 200.0, 262.0            # where the small pipe begins in SM_Drain_Side: x, and y from the middle of the big one
SHAFT_LID = 700.0                           # lower side of the lid on the shaft of SM_Drain_Skylight
FLAP_UP = 286.0
LID_RADIUS, LID_HOLE, LID_HIGH, LID_HUB = 345.0, 330.0, 34.0, 250.0
RAMP_RISE, RAMP_WIDE = 42.0, 300.0
PLATFORM, TROLLEY = 340.0, 430.0

ALWAYS = 5000.0             # `size` of parts that stay in every LOD


def polar(radius, angle, a=0.0, b=0.0):
    return a + radius * math.cos(math.radians(angle)), b + radius * math.sin(math.radians(angle))


def arc(radius, first, last, steps, b=0.0):
    return [polar(radius, first + (last - first) * i / steps, 0.0, b) for i in range(steps + 1)]


# --- Pipes ------------------------------------------------------------------------------------------------------------

def tube_shell(s, x0, x1, inner, outer, z):
    """A whole ring along X, seen from both sides."""
    def build(out, error):
        n = (48 if outer > 100 else 32) if error < 4 else 16 if error < 14 else 8
        for r in (outer, inner):
            loft_faces(out, Line((x0, 0, 0), (x1, 0, 0)).stations()(error), lambda t: ngon(0, z, r, n), smooth=True, caps=(False, False), inside=r == inner)
    s.part(ALWAYS, build)


def open_shell(s, x0, x1, inner, outer, z, first, last):
    """A ring with a gap: from the angle `first` to `last`."""
    def build(out, error):
        n = max(4, round((last - first) / (11.25 if error < 4 else 22.5 if error < 14 else 45)))
        section = arc(outer, first, last, n, z) + arc(inner, last, first, n, z)
        loft_faces(out, Line((x0, 0, 0), (x1, 0, 0)).stations()(error), lambda t: section, smooth=[*range(1, n), *range(n + 2, 2 * n + 1)])
    s.part(ALWAYS, build)


def ring(s, x, z, profile, sides=32, size=10):
    """Turned around a pipe along X. The heights of the profile go along +X."""
    with s.at(x, 0, z, pitch=-90):
        s.lathe(0, 0, 0, profile, sides, size=size)


def flange(s, x, back, inner, outer, z, wide, bolts):
    """Half a flange, the other half belongs to the next piece. `back`: 1 if the piece lies at +X of it."""
    for profile, size in (([(inner, 0.0), (outer + wide, 0.0), (outer + wide, 6.2), (outer + wide - 1, 7.2), (outer - 2, 7.2)], wide),
                          ([(inner + 0.5, 6.0), (inner - 3, 6.0), (inner - 3, 0.0), (inner, 0.0)], 3.0)):
        ring(s, x, z, profile if back > 0 else [(r, -h) for r, h in reversed(profile)], size=size)
    for i in range(bolts):
        a, b = polar(outer + wide / 2, 360 / bolts * (i + 0.5), 0, z)
        s.tube(x + back * 8.4, a, b, 0.17 * wide, 3.4, 6, pitch=90, size=3.4)


def rib(s, x, outer, z, high=9.0):
    ring(s, x, z, [(outer - 2, -4.5), (outer + high, -4.5), (outer + high, 4.5), (outer - 2, 4.5)])


def straps(s, x0, x1, inner, outer, z, angles=(45, 135, 225, 315)):
    """Along the pipe, where the texture changes its direction."""
    for angle in angles:
        for r0, r1, back in ((outer - 1, outer + 1.8, 3), (inner - 1.6, inner + 1, 1)):
            if r0 < inner and 180 < angle < 360:
                continue
            turn = math.degrees(3.4 / inner)
            section = [polar(r, a, 0, z) for r, a in ((r0, angle - turn), (r1, angle - turn), (r1, angle + turn), (r0, angle + turn))]
            s.loft(Line((x0, 0, 0), (x1, 0, 0)).stations(), section, 0, {back}, caps=(False, False), size=3)


def shell_hull(c, x0, x1, inner, outer, z, first, step, count):
    for i in range(count):
        a, b = first + step * i, first + step * (i + 1)
        c.loft(Line((x0, 0, 0), (x1, 0, 0)).stations(), [polar(inner, a, 0, z), polar(outer, a, 0, z), polar(outer, b, 0, z), polar(inner, b, 0, z)])


BIG_FLOOR = math.sqrt(BIG ** 2 - BIG_AXIS ** 2) - 1


def big_floor(s, long):
    s.loft(Line((0.8, 0, 0), (long - 0.8, 0, 0)).stations(), rect(-BIG_FLOOR, BIG_FLOOR, -5, 0), 0, {RIGHT, LEFT}, size=30)
    for x in (long / 2 - 100, long / 2 + 100):          # strips over the joints of the floor plates
        s.box(x, 0, 0.2, 9, 2 * BIG_FLOOR - 12, 2, bevel=0.5, skip=('-z',))


def skylight():
    long, x0, x1, half = 400.0, 90.0, 310.0, 27.0
    s = Round()
    tube_shell(s, 0, x0, BIG, BIG_OUT, BIG_AXIS)
    tube_shell(s, x1, long, BIG, BIG_OUT, BIG_AXIS)
    open_shell(s, x0 - 0.5, x1 + 0.5, BIG, BIG_OUT, BIG_AXIS, 90 + half, 450 - half)
    straps(s, 0, long, BIG, BIG_OUT, BIG_AXIS)
    for x, back in ((0.0, 1), (long, -1)):
        flange(s, x, back, BIG, BIG_OUT, BIG_AXIS, 18, 16)
    for x in (54, 346):
        rib(s, x, BIG_OUT, BIG_AXIS)
    big_floor(s, long)
    y = BIG * math.sin(math.radians(half))
    low = BIG_AXIS + BIG * math.cos(math.radians(half))
    c = Hull().span(0, long, -142, 142, -40, 0)
    shell_hull(c, 0, long, BIG, BIG_OUT, BIG_AXIS, -45, 22.5, 12)
    pipe, s = s, Round()
    # The shaft
    for side in (-1, 1):
        s.span(x0 - 16, x1 + 16, side * y, side * (y + 16), low - 16, SHAFT_LID, size=ALWAYS)
        s.span(*sorted(((x0, x0 - 16) if side < 0 else (x1, x1 + 16))), -y, y, low - 30, SHAFT_LID, size=ALWAYS)
        s.span(x0 - 6, x1 + 6, side * (y - 7), side * (y + 3), low - 6, low + 9, bevel=1.5, size=8)                    # a frame around its lower end
        s.span(*sorted(((x0 - 3, x0 + 8) if side < 0 else (x1 - 8, x1 + 3))), -y - 2, y + 2, low - 7, low + 8, bevel=1.5, size=8)
    s.span(x0 - 24, x1 + 24, -y - 24, y + 24, SHAFT_LID, SHAFT_LID + 14, bevel=2, size=ALWAYS)
    for z in (430, 610):                                # joints of its rings
        for side in (-1, 1):
            s.span(x0 - 1, x1 + 1, side * (y - 2.5), side * (y + 1), z, z + 9, bevel=0.8, size=3)
            s.span(*sorted(((x0 - 1, x0 + 2.5) if side < 0 else (x1 - 2.5, x1 + 1))), -y, y, z + 0.8, z + 8.2, bevel=0.8, size=3)
    # The grate
    for i in range(9):
        q = x0 + (x1 - x0) * (i + 0.5) / 9
        s.span(q - 1.6, q + 1.6, -y - 1, y + 1, 520, 530, size=6)
    for q in (-y / 2.6, y / 2.6):
        s.span(x0 - 1, x1 + 1, q - 2.4, q + 2.4, 515, 525, size=6)
    return pipe, c, s


def side_mouth():
    """The wall of the big pipe is cut out, and a niche leads to a flat plate with the hole for the small one."""
    long, x0, x1, top = 400.0, 45.0, 355.0, 35.0
    floor = math.degrees(math.asin(-BIG_AXIS / BIG))
    s = Round()
    tube_shell(s, 0, x0, BIG, BIG_OUT, BIG_AXIS)
    tube_shell(s, x1, long, BIG, BIG_OUT, BIG_AXIS)
    open_shell(s, x0 - 0.5, x1 + 0.5, BIG, BIG_OUT, BIG_AXIS, top, 360 + floor)
    straps(s, 0, long, BIG, BIG_OUT, BIG_AXIS, (135, 225))
    for a, b in ((0, x0), (x1, long)):
        straps(s, a, b, BIG, BIG_OUT, BIG_AXIS, (45, 315))
    for x, back in ((0.0, 1), (long, -1)):
        flange(s, x, back, BIG, BIG_OUT, BIG_AXIS, 18, 16)
    big_floor(s, long)
    pipe, s = s, Round()
    y, high = SIDE_OUT, BIG_AXIS + BIG * math.sin(math.radians(top)) + 9
    s.span(x0 - 8, x1 + 8, 118, y + 13, -16, -0.8, size=ALWAYS)
    s.span(x0 - 8, x1 + 8, 152, y + 13, high, high + 14, size=ALWAYS)
    side = [*arc(BIG + 0.8, floor, top + 3, 8, BIG_AXIS), (y + 6, high + 6), (y + 6, -10)]
    for q0, q1 in ((x0 - 10, x0), (x1, x1 + 10)):
        s.loft(Line((q0, 0, 0), (q1, 0, 0)).stations(), side, 1.5, (), range(1, 8), size=ALWAYS)
    dip = math.degrees(math.asin((-14 - SMALL_AXIS) / SMALL))
    hole = [(SIDE_AT + a, b) for a, b in arc(SMALL + 0.6, 180 - dip, dip, 18, SMALL_AXIS)]
    plate = [(hole[-1][0], -14), (x1 + 5, -14), (x1 + 5, high + 6), (x0 - 5, high + 6), (x0 - 5, -14), (hole[0][0], -14), *hole[1:-1]]
    s.loft(Line((0, y, 0), (0, y + 12, 0), (1.0, 0.0, 0.0)).stations(), plate, 1.2, {0, 4}, range(6, 6 + len(hole) - 2), size=ALWAYS)
    with s.at(SIDE_AT, y, SMALL_AXIS, roll=90):         # its Z axis points back into the big pipe
        s.lathe(0, 0, 0, [(SMALL + 26, -1), (SMALL + 26, 5), (SMALL + 24, 7), (SMALL, 7), (SMALL, -1)], 32, size=8)
    for i in range(12):
        a, b = polar(SMALL + 13, 30 * i + 15, SIDE_AT, SMALL_AXIS)
        if b > 4:
            s.tube(a, y - 8, b, 3, 3.4, 6, roll=90, size=3)
    c = Hull().span(0, long, -142, 142, -40, 0).span(x0 - 8, x1 + 8, 100, y + 13, -40, 0)
    for i in range(12):
        a = -45 + 22.5 * i
        ends = ((0, x0), (x1, long)) if a < 22 else ((0, long),)
        for q0, q1 in ends:
            shell_hull(c, q0, q1, BIG, BIG_OUT, BIG_AXIS, a, 22.5, 1)
    for q0, q1 in ((x0 - 20, x0), (x1, x1 + 20)):
        c.span(q0, q1, 192, y + 13, 0, high)
    for i in range(9):
        a, b = 210 - 30 * i, 180 - 30 * i
        c.loft(Line((0, y, 0), (0, y + 13, 0), (1.0, 0.0, 0.0)).stations(), [polar(r, q, SIDE_AT, SMALL_AXIS) for r, q in ((SMALL, a), (SMALL + 62, a), (SMALL + 62, b), (SMALL, b))])
    return pipe, c, s


def duct():
    long = 500.0
    s = Round()
    tube_shell(s, 0, long, SMALL, SMALL_OUT, SMALL_AXIS)
    straps(s, 0, long, SMALL, SMALL_OUT, SMALL_AXIS, (45, 135))
    for x, back in ((0.0, 1), (long, -1)):
        flange(s, x, back, SMALL, SMALL_OUT, SMALL_AXIS, 14, 12)
    rib(s, long / 2, SMALL_OUT, SMALL_AXIS, 7)
    half = SMALL_FLOOR - 0.6
    s.loft(Line((0.8, 0, 0), (long - 0.8, 0, 0)).stations(), rect(-half, half, -5, 0), 0, {RIGHT, LEFT}, size=20)
    for i in range(8):                                  # welded on, so that feet find hold where it slopes
        s.box(long * (i + 0.5) / 8, 0, 0.9, 4, 120, 2.6, bevel=0.5, skip=('-z',))
    c = Hull().span(0, long, -96, 96, -30, 0)
    shell_hull(c, 0, long, SMALL, SMALL_OUT, SMALL_AXIS, -60, 30, 10)
    return s, c


def collar(hole, axis, half):
    """A thick plate that fills the square around a pipe."""
    back, front = -120.0, 10.0
    low, high = axis - half, axis + half
    n = 32
    s = Round()
    for side in (1, -1):                                # two halves, so each of them is an outline without a hole
        round_part = arc(hole, 90, -90, n // 2, axis)
        outline = [(0, low), (half, low), (half, high), (0, high), *round_part]
        s.loft(Line((back, 0, 0), (front, 0, 0)).stations(), [(side * a, b) for a, b in outline], 0, {3, len(outline) - 1}, range(5, len(outline) - 1), size=ALWAYS)
    for y0, y1, z0, z1 in ((-half - 3, half + 3, high - 22, high + 3), (-half - 3, half + 3, low - 3, low + 22), (-half - 3, -half + 22, low + 21, high - 21), (half - 22, half + 3, low + 21, high - 21)):
        s.span(front - 4, front + 9, y0, y1, z0, z1, bevel=1.8, size=12)
    wide = 26 if half > 200 else 20
    ring(s, front, axis, [(hole + wide, -1), (hole + wide, 7), (hole + wide - 2, 9), (hole - 3, 9), (hole - 3, -6)], size=12)
    count = 16 if half > 200 else 12
    for i in range(count):
        a, b = polar(hole + wide / 2, 360 / count * (i + 0.5), 0, axis)
        s.tube(front + 10.4, a, b, 3.4, 3.6, 6, pitch=90, size=3.6)
    for y in (-1, 1):                                   # gussets in the corners
        for z in (-1, 1):
            a, b = y * (half - 36), axis + z * (half - 36)
            s.tube(front + 1.5, a, b, 9, 5, 8, pitch=90, size=8)
    c = Hull()
    for i in range(16):
        a, b = 22.5 * i, 22.5 * (i + 1)
        reach = [half / max(abs(math.cos(math.radians(q))), abs(math.sin(math.radians(q)))) for q in (a, b)]
        c.loft(Line((back, 0, 0), (front + 8, 0, 0)).stations(), [polar(hole, a, 0, axis), polar(reach[0], a, 0, axis), polar(reach[1], b, 0, axis), polar(hole, b, 0, axis)])
    return s, c


def grate():
    """In the mouth of a small pipe. Some bars are gone, but nobody fits through."""
    s = Round()
    ring(s, 0, SMALL_AXIS, [(SMALL + 3, -5), (SMALL + 3, 5), (SMALL - 7, 5), (SMALL - 7, -5), (SMALL + 3, -5)], size=ALWAYS)
    for i, y in enumerate(range(-105, 106, 30)):
        high = math.sqrt((SMALL + 1.5) ** 2 - y * y)              # they end in the wall of the pipe
        if i != 5:
            s.tube(0, y, SMALL_AXIS, 2.2, 2 * high, 8, size=5)
        else:                                           # one is broken and bent
            s.path([(0, y, SMALL_AXIS + high), (0, y, SMALL_AXIS + 0.42 * high), (7, y + 3, SMALL_AXIS + 0.24 * high)], 2.2, 8, size=5)
            s.path([(0, y, SMALL_AXIS - high), (0, y, SMALL_AXIS - 0.35 * high), (-5, y - 4, SMALL_AXIS - 0.2 * high)], 2.2, 8, size=5)
    for z in (-52, 48):
        half = math.sqrt((SMALL + 1) ** 2 - (abs(z) + 3.5) ** 2)
        s.box(3.4, 0, SMALL_AXIS + z, 2, 2 * half, 7, size=5)
    return s, Hull().span(-6, 6, -SMALL_FLOOR, SMALL_FLOOR, 0, 2 * SMALL_AXIS + 24)


def flap():
    """Flat at the bottom, where it stands on the sill. Through the bars of its eye one sees whether there is light behind it."""
    r, eye, cut = 144.0, 24.0, -34.0
    dip = math.degrees(math.asin((cut - SMALL_AXIS) / r))
    eye_z = 150.0
    s = Round()
    for side in (1, -1):
        outer = arc(r, dip, 90, 14, SMALL_AXIS)
        inner = arc(eye, 90, -90, 8, eye_z)
        outline = [(0, cut), *outer, *inner]
        s.loft(Line((3, 0, 0), (13, 0, 0)).stations(), [(side * a, b) for a, b in outline], 0, {len(outer), len(outline) - 1}, [*range(2, len(outer)), *range(len(outer) + 2, len(outline) - 1)], size=ALWAYS)
    rim = [(13, *polar(r - 7, dip + (180 - 2 * dip) * i / 28, 0, SMALL_AXIS)) for i in range(29)]
    s.path(rim, 5, 8, size=ALWAYS)
    low = math.sqrt((r - 7) ** 2 - (cut + 6 - SMALL_AXIS) ** 2)
    s.span(8, 20, -low, low, cut + 1, cut + 13, bevel=1.5, size=10)
    s.path([(15, *polar(eye + 5, 15 * i, 0, eye_z)) for i in range(25)], 4, 8, size=8)
    for y in (-10, 0, 10):
        s.tube(8, y, eye_z, 1.5, 2 * eye + 4, 6, size=3)
    for z in (30, 95, 203):                             # beams across it, with shoes that run in the rails
        half = math.sqrt((r - 9) ** 2 - (z - SMALL_AXIS) ** 2)
        s.span(12, 25, -half, half, z - 8, z + 8, bevel=1.2, size=12)
        s.span(23, 27.6, -half + 6, half - 6, z - 11, z - 6, size=4).span(23, 27.6, -half + 6, half - 6, z + 6, z + 11, size=4)
    for y in (-1, 1):
        for z in (42, 150):
            s.span(6, 18, *sorted((y * 120, y * 166)), z - 7, z + 7, bevel=1, size=10)
            s.tube(12, y * 170, z, 8, 10, 12, roll=90, size=10)
    s.path([(16, -16, 236), (16, -16, 252), (16, 16, 252), (16, 16, 236)], 3, 8, size=6)            # an eye for its rope
    c = Hull()
    for side in (1, -1):
        outline = [(0, cut), *arc(r, dip, 90, 5, SMALL_AXIS)]
        c.loft(Line((2, 0, 0), (24, 0, 0)).stations(), [(side * a, b) for a, b in outline])
    return s, c


def flap_frame():
    s = Round()
    top = 236 + FLAP_UP + 60
    for y in (-1, 1):
        a, b = sorted((y * 162, y * 184))
        s.span(-4, 4, a, b, -34, top, bevel=1.0, size=ALWAYS)                                       # a channel around the rollers, open towards the flap
        s.span(20, 27, a, b, -34, top, bevel=1.0, size=ALWAYS)
        s.span(3, 21, *sorted((y * 177, y * 184)), -34, top, size=ALWAYS)
        for z in range(20, int(top), 130):
            s.span(-12, 30, *sorted((y * 181, y * 192)), z, z + 12, bevel=1.0, size=8)
        s.tube(14, y * 173, -28, 9, 12, 8, size=8)
    s.span(-12, 34, -192, 192, top - 4, top + 24, bevel=2.0, size=ALWAYS)
    for y in (-26, 26):                                 # the pulley above it
        s.span(2, 30, y - 3, y + 3, top - 40, top, bevel=0.8, size=6)
    s.tube(16, 0, top - 24, 17, 9, 20, roll=90, size=14).tube(16, 0, top - 24, 3, 62, 8, roll=90, size=5)
    s.path([(16, 0, top - 40), (16, 0, 252)], 1.4, 6, size=3)                                       # hangs in front of the flap, and stays when it is up
    c = Hull()
    for y in (-1, 1):
        c.span(-6, 28, *sorted((y * 160, y * 186)), -34, top)
    return s, c.span(-12, 34, -192, 192, top - 4, top + 24)


# --- The lid --------------------------------------------------------------------------------------------------------------

def lid():
    r, high = LID_RADIUS, LID_HIGH
    s = Round()
    s.lathe(0, 0, 0, [(LID_HOLE - 22, 3), (r, 3), (r, high - 3), (r - 3, high)], 48, size=ALWAYS)
    s.lathe(0, 0, 0, [(r - 3, high), (r - 26, high), (r - 28, high - 5), (1, high - 5)], 48, size=ALWAYS)            # the plate on top
    s.lathe(0, 0, 0, [(1, high - 11), (LID_HOLE - 22, high - 11), (LID_HOLE - 22, 3)], 48, size=ALWAYS)             # and seen from below
    for i in range(12):
        with s.at(yaw=30 * i + 15):
            s.span(38, LID_HOLE - 20, -6, 6, 5, high - 10.4, bevel=1.0, skip=('+z',), size=12)
            s.span(60, r - 27, -3.5, 3.5, high - 6, high - 1.6, bevel=0.8, skip=('-z',), size=4)
    for q in (110, 215):
        s.lathe(0, 0, 0, [(q - 5, 9), (q + 5, 9), (q + 5, high - 10), (q - 5, high - 10), (q - 5, 9)], 32, size=9)
    s.lathe(0, 0, 0, [(44, 4), (44, high - 10)], 24, size=20).lathe(0, 0, 0, [(1, 4), (44, 4)][::-1], 24, size=20)
    s.lathe(0, 0, 0, [(52, high - 6), (52, high + 4), (48, high + 7), (1, high + 7)], 24, size=12)
    for i in range(3):
        a, b = polar(232, 120 * i, 0, 0)
        with s.at(a, b, 0, yaw=120 * i):
            s.span(-13, 13, -9, 9, high - 6, high + 4, bevel=1.2, size=8)
            for y in (-6, 6):
                s.span(-9, 9, y - 2, y + 2, high + 3, high + 22, bevel=0.8, size=5)
        lean = math.degrees(math.atan2(LID_HUB - high - 14, 232 - 16))
        s.path([polar(232, 120 * i, 0, 0) + (high + 14,), polar(16, 120 * i, 0, 0) + (LID_HUB,)], 2.6, 8, size=6)
        assert 40 < lean < 50
    s.lathe(0, 0, LID_HUB, [(1, -10), (21, -10), (24, -7), (24, 7), (21, 10), (1, 10)], 20, size=14)
    s.path([(0, -11, LID_HUB + 6), (0, -11, LID_HUB + 26), (0, 11, LID_HUB + 26), (0, 11, LID_HUB + 6)], 3, 8, size=6)
    c = Hull()
    for i in range(6):
        c.prism([(0, 0), polar(r, 60 * i), polar(r, 60 * i + 30), polar(r, 60 * i + 60)], 3, high - 3)
    return s, c


def cap():
    """An iron plate on the column of the stairs in the silo. Low, because the lid lies above it."""
    s = Round().lathe(0, 0, 0, [(84, -4), (84, 1.6), (83, 2.6), (1, 2.6)], 40, size=ALWAYS)
    s.lathe(0, 0, 0, [(64, 2.4), (64, 3.4), (1, 3.4)], 40, size=8)
    for i in range(8):
        x, y = polar(74, 45 * i + 10)[:2]
        s.lathe(x, y, 0, [(4.4, 2.4), (4.4, 3.4), (3.6, 4.0), (0.2, 4.0)], 6, size=4)
    return s


# --- The hall of columns --------------------------------------------------------------------------------------------------

COLUMN = 85.0


def column():
    r = COLUMN
    s = Round().lathe(0, 0, 0, [(r, 0), (r, 1000)], 28, True, size=ALWAYS)
    for z in (0, 250, 500, 750):                        # rings of the formwork, the lowest one doubles where two pieces meet
        s.lathe(0, 0, z, [(r - 1, 2), (r + 4, 2), (r + 5, 4), (r + 5, 13), (r + 4, 15), (r - 1, 15)], 28, size=5)
    for k in range(4):                                  # where the texture changes its direction
        with s.at(yaw=45 + 90 * k):
            s.span(r - 3, r + 2.4, -4, 4, 0, 1000, size=4)
    for k, (a, z) in enumerate(((20, 120), (110, 370), (200, 620), (290, 870))):
        with s.at(yaw=a):
            s.tube(r + 1, 0, z, 5, 7, 8, pitch=90, size=5)
    c = Hull()
    c.prism([polar(r, 36 * i) for i in range(5)] + [polar(r, 180)], 0, 1000)
    return s, c.prism([polar(r, 180 + 36 * i) for i in range(5)] + [polar(r, 0)], 0, 1000)


def capital():
    """The column opens like a mushroom and carries a square plate."""
    r, top = COLUMN, 260.0
    line = [(r + (225 - r) * (1 - math.cos(math.radians(90 * t))), 200 * math.sin(math.radians(90 * t))) for t in (i / 8 for i in range(9))]
    s = Round().lathe(0, 0, 0, line, 28, True, size=ALWAYS)
    s.lathe(0, 0, 0, [(r - 1, -8), (r + 9, -8), (r + 11, -5), (r + 11, 8), (r + 9, 11), (r - 1, 11)], 28, size=10)
    for k in range(4):
        s.path([(math.cos(math.radians(45 + 90 * k)) * (q + 1.2), math.sin(math.radians(45 + 90 * k)) * (q + 1.2), z) for q, z in line], 3.2, 6, size=5)
    s.span(-240, 240, -240, 240, 200, top, bevel=4, skip=('+z',), size=ALWAYS)
    s.span(-228, 228, -228, 228, 190, 201, bevel=2, skip=('+z',), size=9)
    c = Hull().span(-240, 240, -240, 240, 200, top)
    for (r0, z0), (r1, z1) in ((line[2], line[4]), (line[4], line[6]), (line[6], line[8])):
        c.loft(Line((0, 0, z0), (0, 0, z1), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(), lambda t, r0=r0, r1=r1: ngon(0, 0, r0 + (r1 - r0) * t, 6))
    return s, c


# --- Rings on the water -----------------------------------------------------------------------------------------------------

WET = 350.0                                             # half the side of the square

RINGS = '''
const float2 P = (UV - 0.5) * 2.0 * Half;               // in cm
const float2 V = Parameters.CameraVector.xy / max(length(Parameters.CameraVector.xy), 0.01);
const float dist = length(Parameters.WorldPosition_CamRelative);
float glow = 0.0;
for (int i = 0; i < 5; i++)
{
    // Each of the five drops falls somewhere else every time
    const float cycle = Time / Period + 0.2 * i + 0.071 * i * i;
    const float n = floor(cycle);
    const float age = (cycle - n) * Period;
    const float2 h = frac(sin(float2(n * 12.9898 + i * 78.233, n * 39.3467 + i * 11.135)) * 43758.5453);
    const float2 d = P - (h - 0.5) * 2.0 * Spread;
    const float r = length(d);
    const float wide = 7.0 + 3.5 * age + 0.0022 * dist;
    const float x = (r - 58.0 * age) / wide;
    const float wave = exp(-0.5 * x * x) + 0.45 * exp(-0.5 * (x + 3.4) * (x + 3.4)) * saturate(age);
    // The side of a ring that leans towards the viewer mirrors what is above, the other one the dark behind it
    const float side = 0.5 + 0.5 * dot(d / max(r, 1.0), V);
    glow += wave * exp(-0.62 * age) * saturate(5.0 * age) * lerp(0.12, 1.0, side * side);
}
const float rim = saturate(1.0 - dot(P, P) / (Half * Half));
return Color * glow * rim * rim;
'''


def rings_material(name, color=(0.045, 0.100, 0.105), spread=60.0, period=6.0):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,      # the only one that is drawn with MSAA
                             use_translucency_vertex_fog=False, used_with_instanced_static_meshes=True)

    def number(value, y):
        return node(unreal.MaterialExpressionConstant, -1000, y, r=value), ''

    glow = custom(node, RINGS, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                  UV=(node(unreal.MaterialExpressionTextureCoordinate, -1000, 0), ''), Time=(node(unreal.MaterialExpressionTime, -1000, 100), ''),
                  Color=(node(unreal.MaterialExpressionConstant3Vector, -1000, 200, constant=unreal.LinearColor(*color, 1)), ''),
                  Half=number(WET, 300), Spread=number(spread, 350), Period=number(period, 400))
    if not mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the glow was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


class Sheet:
    """One flat square with UVs, for static_mesh()."""

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        m = unreal.new_object(unreal.DynamicMesh)
        corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
        append_buffers(m, [((u - 0.5) * 2 * WET, (v - 0.5) * 2 * WET, 0.0) for u, v in corners], [(0.0, 0.0, 1.0)] * 4, [(0, 1, 2), (0, 2, 3)], corners)
        return m


def rings():
    mesh = static_mesh('SM_Drain_Rings', Sheet(), rings_material('M_Drain_Rings'), lods=False)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)         # not part of the distance map that darkens edges
    settings = sms.get_lod_build_settings(mesh, 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(mesh, 0, settings)
    lib.save_loaded_asset(mesh)
    return mesh


# --- The ramp in the leaning tank --------------------------------------------------------------------------------------------

BIG_WALL = wall(2500.0, True)                           # growing `t` of a ramp goes towards -Y, where the angles in the room grow
THICK, KERB = 46.0, 15.0


def bracket(s, top, kind):
    """Below the ramp, on the wall. `top`: height of what it carries, `kind`: 'whole', 'broken' or 'bent'."""
    line = Line((0, -15, 0), (0, 15, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations()
    if kind == 'whole':
        s.loft(line, [(-2, top + 2), (232, top + 2), (232, top - 20), (60, top - 105), (-2, top - 165)], 2, {0, 4}, size=30)
    elif kind == 'bent':
        with s.at(0, 0, top - 80, pitch=-11, yaw=9, roll=-6):
            s.loft(line, [(-4, 76), (230, 76), (230, 54), (58, -31), (-4, -91)], 2, {4}, size=30)
    else:
        s.loft(line, [(-2, top + 2), (46, top + 2), (31, top - 26), (36, top - 52), (13, top - 88), (-2, top - 117)], 2, {0, 5}, size=30)
        for y, z, long in ((-8, -14, 44), (7, -22, 27), (-3, -48, 33)):         # iron that sticks out of it
            s.path([(24, y, top + z), (34 + 0.5 * long, y, top + z - 1), (34 + long, y + 4, top + z - 0.35 * long)], 1.1, 6, size=3)


def ramp(brackets=('whole', 'whole', 'whole')):
    half, facets = rp.ARC / 2, 6
    s = Round()
    s.blocks(BIG_WALL, half, -half, 3, 2, rect(-12, RAMP_WIDE, -26, 0), 1.5, {LEFT}, ALWAYS, RAMP_RISE)
    s.loft(BIG_WALL.stations(half, -half, facets, RAMP_RISE), rect(-12, RAMP_WIDE - 16, -THICK, -25.4), 1.5, {LEFT, ABOVE}, size=60)
    s.blocks(BIG_WALL, half, -half, 6, 1, rect(RAMP_WIDE - 17, RAMP_WIDE + 3, -9, KERB), 2.0, {BELOW}, ALWAYS, RAMP_RISE)     # a kerb with joints
    s.loft(BIG_WALL.stations(half, -half, facets, RAMP_RISE), rect(40, 58, -1, 1.2), 0.6, {BELOW}, size=4)                 # the lid of a gutter along the wall
    for i, kind in enumerate(brackets):
        t = (i + 0.5) / 3
        with s.on(BIG_WALL, half - rp.ARC * t):
            bracket(s, RAMP_RISE * t - THICK, kind)
    s.loft(BIG_WALL.stations(half, -half, facets, RAMP_RISE), ngon(262, -THICK - 7, 6, 8), smooth=True)
    c = Hull().loft(BIG_WALL.stations(half, -half, 6, RAMP_RISE), rect(-12, RAMP_WIDE, -THICK, 0))
    return s, c.loft(BIG_WALL.stations(half, -half, 3, RAMP_RISE), rect(RAMP_WIDE - 17, RAMP_WIDE + 3, -9, KERB))


RAIL_AT = RAMP_WIDE - 7


def ramp_rail():
    half = rp.ARC / 2
    s = Round()
    for h in (110, 76, 44):
        s.loft(BIG_WALL.stations(half, -half, 6, RAMP_RISE), rect(RAIL_AT - 2.5, RAIL_AT + 2.5, h - 5, h), 0.7, size=5)
    for i in range(4):
        t = (i + 0.5) / 4
        with s.on(BIG_WALL, half - rp.ARC * t, RAIL_AT):
            up = RAMP_RISE * t
            s.box(0, 0, up + 60, 4.4, 4.4, 96, bevel=0.6, size=5).box(0, 0, up + KERB + 0.8, 13, 13, 1.8, bevel=0.5, skip=('-z',), size=3)
    return s


def ragged(seed, x):
    """Goes up and down between -1 and 1, one bend per unit of x."""
    i = math.floor(x)
    p, q = (random.Random(f'{seed} {k}').uniform(-1, 1) for k in (i, i + 1))
    t = x - i
    return p + (q - p) * t * t * (3 - 2 * t)


def ramp_end(last, seed):
    """Half a piece. `last`: the ramp comes up from below and stops here, else it goes on from here. Returns it, its collision and the iron that sticks out of the break.
    The concrete broke in two layers, the lower one further back. The edge moves in and out by 19 cm, the collision ends 8 cm before the furthest point."""
    r = random.Random(seed)
    half, rise = rp.ARC / 4, RAMP_RISE / 2
    deg = math.degrees(1 / 2350)                        # of one cm along the middle of the ramp
    s, iron, c = Round(), Round(), Hull()

    def height(angle):
        return rise * (half - angle) / (2 * half)

    def at(q, z, d):
        """`d`: cm before the end of the piece."""
        angle = -half + d * deg if last else half - d * deg
        return BIG_WALL.at(angle).point(q, height(angle) + z)

    out = tuple((-1 if last else 1) * v for v in BIG_WALL.at(-half if last else half).t)
    wide = BIG_WALL.at(0.0).u

    def strip(shape, a0, a1, b0, b1, cut, steps, bevel=0.0, size=ALWAYS):
        """Along the ramp, up to `cut` cm before the end. It stays open there."""
        first, stop = (half, -half + cut * deg) if last else (half - cut * deg, -half)
        base = height(first)
        curve = BIG_WALL.stations(first, stop, steps, height(stop) - base)
        shape.loft(curve, rect(a0, a1, base + b0, base + b1), bevel, {LEFT}, caps=(last, not last), size=size) if shape is s else shape.loft(curve, rect(a0, a1, base + b0, base + b1))

    def broken(a0, a1, b0, b1, cut, edge, bevel, sides=(False, False), size=ALWAYS):
        """From where a strip stays open to its broken edge."""
        def across(u):
            return a0 + (a1 - bevel - a0) * u / 0.88 if u < 0.88 else a1 - bevel * (1 - (u - 0.88) / 0.12)

        def top(q):
            return b1 - max(0.0, q - (a1 - bevel))      # the groove between two strips goes on

        def low(q):
            return b0 + max(0.0, q - (a1 - bevel))

        def face(q, v):
            """How far back the broken face is, v from 0 at its top to 1 below."""
            bump = 0.5 * (ragged(f'{seed} x', q / 8 + 2.3 * v) + ragged(f'{seed} y', q / 11 - 3.1 * v))
            return edge(q) + (7 * v + 5 * bump * math.sin(math.pi * v) ** 0.5 if 0 < v < 1 else 7 * v)
        n = max(3, round((a1 - a0) / 6))
        s.sheet(n, 2, lambda u, v: at(across(u), top(across(u)) - 0.8 * v * v, cut + (edge(across(u)) - cut) * v), size=size)
        s.sheet(n, 4, lambda u, v: at(across(u), (top(across(u)) - 0.8) * (1 - v) + low(across(u)) * v, face(across(u), v)), size=size, up=out)
        s.sheet(n, 2, lambda u, v: at(across(u), low(across(u)), cut + (edge(across(u)) + 7 - cut) * v), size=size, up=(0.0, 0.0, -1.0))
        for on, q, way in ((sides[0], a0, -1), (sides[1], a1, 1)):
            if on:
                s.sheet(2, 4, lambda u, v, q=q: at(q, (top(q) - 0.8 * u * u) * (1 - v) + low(q) * v, cut + (face(q, v) - cut) * u), size=size, up=tuple(way * k for k in wide))

    edge = lambda q: 9.5 + 6.5 * ragged(f'{seed} a', q / 37) + 3.0 * ragged(f'{seed} b', q / 9)
    lower = lambda q: edge(q) + 27 + 17 * ragged(f'{seed} c', q / 46) + 3.0 * ragged(f'{seed} d', q / 10)
    edges = [-12, 48, 96, 151, 199, 254, RAMP_WIDE]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        outer = i == len(edges) - 2
        strip(s, a, b, -26 - 0.7 * (i % 2), -0.5 * (i % 2), 26, 3, 2.5)
        broken(a, b, -26 - 0.7 * (i % 2), -0.5 * (i % 2), 26, edge, 2.5, (False, outer))
        b = min(b, RAMP_WIDE - 16)
        strip(s, a, b, -THICK + 0.7 * (i % 2), -25, 84, 3, 2.0, 50)
        broken(a, b, -THICK + 0.7 * (i % 2), -25, 84, lower, 2.0, (False, outer), 50)
        for z, line, count in ((-8, edge, 2), (-19, edge, 1), (-36, lower, 1)):                 # the iron in it, bent by what hung on it
            for k in range(count):
                q, long = a + (b - a) * (k + r.uniform(0.25, 0.75)) / count, r.uniform(12, 48)
                q = max(q, 4)
                side, down = r.uniform(-7, 7), r.uniform(1, 13) * long / 30
                iron.path(smooth_path([at(q, z, line(q) + 14), at(q, z, line(q) + 1), at(q + 0.25 * side, z - 0.12 * down, line(q) - 0.45 * long),
                                       at(q + side, z - down, line(q) - long)], 3), 0.95, 6, size=2.2)
    kerb = lambda q: 66 + 9 * ragged(f'{seed} e', q / 13) + 4 * ragged(f'{seed} f', q / 5)
    strip(s, RAMP_WIDE - 17, RAMP_WIDE + 3, -9, KERB, 90, 2, 2.0)
    broken(RAMP_WIDE - 17, RAMP_WIDE + 3, -9, KERB, 90, kerb, 2.0, (True, True))
    for q in (RAMP_WIDE - 12, RAMP_WIDE - 3):
        iron.path(smooth_path([at(q, 6, 80), at(q, 6, 67), at(q + 1, 5, 52), at(q + r.uniform(-5, 2), r.uniform(-2, 4), r.uniform(34, 44))], 3), 0.95, 6, size=2.2)
    strip(c, -12, RAMP_WIDE, -THICK, 0, 8, 3)
    with s.on(BIG_WALL, 0.0):
        bracket(s, rise / 2 - THICK, 'whole')
    return s, c, iron


def platform():
    """Everything a rider needs to feel safe: a kerb, railings on both sides, four rods that meet above. The ends stay open."""
    half = PLATFORM / 2
    s = Round().span(-half, half, -half, half, -7, 0, bevel=1.0, size=ALWAYS)
    for q in (-half + 14, -56, 56, half - 14):
        s.span(-half + 4, half - 4, q - 6, q + 6, -26, -6.6, bevel=1.2, size=16)
    for q in (-half + 7, half - 7):
        s.span(q - 7, q + 7, -half - 2, half + 2, -29, -7.4, bevel=1.5, size=18)
        s.span(q - 6, q + 6, -half + 10, half - 10, -0.4, 1.2, bevel=0.5, skip=('-z',), size=3)                      # a worn strip where one steps on
    for i in range(12):
        x = -half + PLATFORM * (i + 0.5) / 12
        s.span(x - 1, x + 1, -half + 14, half - 14, -0.4, 0.9, skip=('-z',), size=1.5)
    post = half - 10
    for y in (-post, post):
        for z in (110, 76, 44):
            s.span(-half + 6, half - 6, y - 2.5, y + 2.5, z - 5, z, bevel=0.7, size=5)
        out = math.copysign(1, y)
        s.span(-half + 2, half - 2, *sorted((y - 3 * out, y + 7 * out)), -0.4, 14, bevel=1.0, skip=('-z',), size=8)
        for x in (-half + 10, 0, half - 10):
            s.span(x - 3, x + 3, y - 3.4, y + 3.4, -8, 111, bevel=0.8, size=6)
    for x in (-half + 10, half - 10):                   # the rods lean inwards well above the head
        for y in (-post, post):
            s.path([(x, y, 100), (x, y, 235), (0.22 * x, 0.22 * y, 352)], 3.4, 8, size=7)
    s.span(-46, 46, -46, 46, 344, 362, bevel=2.0, size=16)
    s.tube(0, 0, 382, 9, 44, 12, size=18).tube(0, 0, TROLLEY - 14, 17, 34, 16, roll=90, size=20)
    for y in (-post + 4, post - 4):                     # from post to post, where the rods bend. Lower it would cut the view of a rider in two
        s.tube(0, y, 233, 2.2, 2 * (half - 10), 8, pitch=90, size=4)
    c = Hull().span(-half, half, -half, half, -28, 0)
    for y in (-post, post):
        c.span(-half + 4, half - 4, y - 5, y + 5, 0, 112)
    return s, c


FLOAT_OUT = 93.0                                        # how far its deck lies above the water
FLOAT_MAST = -132.0, 146.0, 318.0                       # where its lamp hangs, and how high


def float_():
    """Something large that swims: three drums below a deck of the size of the platforms, open at both ends like those. On the +Y side a board for a lever, and a mast with an arm."""
    half, drum = PLATFORM / 2, 47.0
    s = Round().span(-half, half, -half, half, -7, 0, bevel=1.0, size=ALWAYS)
    for q in (-half + 7, half - 7):
        s.span(q - 7, q + 7, -half - 2, half + 2, -24, -7.4, bevel=1.5, size=18)
        s.span(q - 6, q + 6, -half + 10, half - 10, -0.4, 1.2, bevel=0.5, skip=('-z',), size=3)
    for q in (-62, 62):
        s.span(q - 6, q + 6, -half + 2, half - 2, -24, -6.6, bevel=1.2, size=16)
    for i in range(12):
        x = -half + PLATFORM * (i + 0.5) / 12
        s.span(x - 1, x + 1, -half + 14, half - 14, -0.4, 0.9, skip=('-z',), size=1.5)
    for y in (-114, 0, 114):
        z = -24 - drum
        s.tube(0, y, z, drum, PLATFORM - 34, 22, pitch=90, size=60, bevel=5.0)
        for x in (-112, -38, 38, 112):                  # hoops, and two straps that hold it to the beams
            s.tube(x, y, z, drum + 2.2, 7, 22, pitch=90, size=5)
        for x in (-half + 7, half - 7):
            s.tube(x - math.copysign(9, x), y, z, 9, 14, 10, pitch=90, size=6)                                          # its bung
        for x in (-62, 62):
            for side in (-1, 1):
                s.span(x - 3, x + 3, y + side * (drum + 3) - 1.2, y + side * (drum + 3) + 1.2, z - 6, -22, size=3)
    post = half - 10
    for y in (-post, post):
        for z in (110, 76, 44):
            s.span(-half + 6, half - 6, y - 2.5, y + 2.5, z - 5, z, bevel=0.7, size=5)
        out = math.copysign(1, y)
        s.span(-half + 2, half - 2, *sorted((y - 3 * out, y + 7 * out)), -0.4, 14, bevel=1.0, skip=('-z',), size=8)
        for x in (-half + 10, 0, half - 10):
            s.span(x - 3, x + 3, y - 3.4, y + 3.4, -8, 111, bevel=0.8, size=6)
        for x in (-half + 30, half - 30):               # old tyres would be too round for this world: blocks of wood that keep it off the wall
            s.span(x - 16, x + 16, *sorted((out * (half + 1), out * (half + 13))), -34, 6, bevel=2.5, size=12)
    # The wall of the tank passes close by on the other side: closed there, moving things right in front of one make sick
    for i in range(6):
        x = -half + 10 + (PLATFORM - 20) * i / 6
        s.span(x + 1, x + (PLATFORM - 20) / 6 - 1, -post - 1.2, -post + 1.0, 14.5, 104, bevel=0.5, size=20)
    # The board for the lever, on two posts of its own
    s.span(-37, 37, post - 9, post - 4, 56, 178, bevel=1.0, size=30)
    for x in (-30, 30):
        s.span(x - 3, x + 3, post - 4.2, post + 2, -6, 172, bevel=0.8, size=6)
    x, y, high = FLOAT_MAST
    s.path([(x, post, -6), (x, post, high - 24), (x, post - 6, high + 4), (x, y - 14, high + 16)], 3.6, 10, size=7)
    s.path([(x, post, high - 86), (x, y - 2, high + 12)], 1.6, 6, size=3)
    s.tube(x, y, high + 8, 1.0, 16, 6, size=2)
    s.path([(x, post - 3, 12), (x + 8, post - 4, 60), (x + 60, post - 6, 96), (-37, post - 6, 118)], 1.3, 6, size=2)                            # from the lamp to the lever
    c = Hull().span(-half, half, -half, half, -28, 0)
    for y in (-post, post):
        c.span(-half + 4, half - 4, y - 5, y + 5, 0, 112)
    c.span(-37, 37, post - 9, post + 2, 110, 178)
    return s, c


# --- Build ---------------------------------------------------------------------------------------------------------------------

meshes = {}


def add(name, shape, material=None, **more):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, material or existing('M_Metal'), hull, **more)


if __name__ != 'build_kit_pipes':                       # the places import it for its numbers
    concrete = existing('M_Concrete')
    # Nearly black and without any shine: the own lamp hits it straight on, and the pipe around it only at a slant
    dark = material('M_Drain_Iron', (0.007, 0.0075, 0.0085), 0.95, texture='Paint', tile=200.0, bump=0.6, world=True)
    for name, (pipe, body, lining) in (('SM_Drain_Skylight', skylight()), ('SM_Drain_Side', side_mouth())):
        add(name, (pipe, body))
        add(f'{name}_Lining', lining, dark)
    add('SM_Drain_Duct', duct())
    add('SM_Drain_Collar', collar(BIG_OUT + 0.6, BIG_AXIS, 255.0))
    add('SM_Drain_Collar_Small', collar(SMALL_OUT + 0.6, SMALL_AXIS, 175.0))
    add('SM_Drain_Grate', grate(), thin=4.0)
    add('SM_Drain_Flap', flap(), lod_scale=1.0)
    add('SM_Drain_Flap_Frame', flap_frame())
    add('SM_Drain_Lid', lid(), lod_scale=1.0)
    add('SM_Drain_Cap', cap())
    add('SM_Drain_Column', column(), concrete)
    add('SM_Drain_Capital', capital(), concrete)
    meshes['SM_Drain_Rings'] = rings()
    add('SM_Spiral_Ramp', ramp(), concrete)
    add('SM_Spiral_Ramp_B', ramp(('whole', 'broken', 'whole')), concrete)
    add('SM_Spiral_Ramp_C', ramp(('broken', 'whole', 'whole')), concrete)
    add('SM_Spiral_Ramp_Bent', ramp(('bent', 'whole', 'whole')), concrete)
    add('SM_Spiral_Ramp_Rail', ramp_rail(), thin=5.0)
    for name, last, seed in (('Last', True, 11), ('First', False, 12)):
        shape, hull, iron = ramp_end(last, seed)
        add(f'SM_Spiral_Ramp_{name}', (shape, hull), concrete)
        add(f'SM_Spiral_Ramp_{name}_Iron', iron, existing('M_Metal'))
    add('SM_Spiral_Platform', platform(), thin=4.0, lod_scale=1.0)
    add('SM_Spiral_Float', float_(), thin=4.0, lod_scale=1.0)
    RESULT = report(meshes)
