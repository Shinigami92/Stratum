"""Builds the meshes for the place `ring` in /Game/Stratum/Greybox: the dark tunnel, the pier at the end, what answers from the depth. Units are cm. Safe to run again.
Needs build_textures.py, build_kit.py, build_kit_demo.py (cloth), build_kit_maglev.py (the cabin). place_ring.py puts everything into the map and takes the numbers from here.

  In the coordinates of a standing train (middle of its cabin floor, +X is the way to station B, doors at -Y), see build_kit_maglev.py:
  SM_Ring_Tunnel      120 m of tunnel without openings, nearly dark. Unlit, a small warm lamp every 23 to 38 m
  SM_Ring_Tunnel_Fast the same where the train is so fast that the lamps are one line
  SM_Ring_Stub        the 52 m of it around a standing train, with the opening at its door
  SM_Ring_Station     the short passage from that opening to the door of the place. Solid, lit by lamps
  SM_Ring_Caps        two black plates that stand still in front of and behind the cabin: the tunnel is gone before it gets there

  SM_Ring_Gate        closes the hole of a panel that is left out in the pipe of the ring, with an opening for a door. Origin: middle of the opening, on the floor. Front at -Y
  SM_Ring_Deck_Pier   the pier into the shaft along +X. Its last part is narrow and has no railing: one looks down from it. Origin: its beginning, on the deck
  SM_Ring_Look        a grating that sticks out over a hole along +X, with thin railings. Origin: middle of the edge, on the floor
  SM_Ring_Bars        the thin bars of the oriel: low along +Y in front, higher along +X. Origin: their corner, on the floor
  SM_Ring_Pack        a backpack with a mat on it, stands on z 0 and leans towards -X. The first trace of a person
  SM_Ring_Scarf       a scarf tied to a railing along X, its top at z 0. The second one
  SM_Ring_Lamp_Teal, _Pale   large lamps like SM_Shaft_Lamp, in the colors of other strata
  SM_Ring_Glow_Teal, _Pale, _Arc   the light around them on the wall, like SM_Shaft_Glow

  The way home. Its numbers are HOME and ROUND below:
  SM_Ring_Lift        a platform of 4.9 x 4.9 m on a mast at +Y. Railings all around, with an opening of 1.6 m at -X and +X. Origin: its middle, on the floor
  SM_Ring_Mast        10 m of the two rails it climbs. Origin: the middle between them, +Z up
  SM_Ring_Mast_Arm    what holds the mast to a wall at +Y. SM_Ring_Mast_Foot, _Head: the lower and the upper end, each with a railing on the side where nothing is. Origin as the platform
  SM_Ring_Round_A, _B   the new way from the bridge down around the tank, straight and in an arc. Origin: the middle of the tank, z 0
  SM_Ring_Plank_60, _52   a gangplank along +X that rises 60 over 220 and 52 over 240. Origin: the lower edge
  SM_Ring_Lamp_Post   a post for one light strip on the left side of a way along +X
  SM_Ring_Flame       of a candle, z 0 is the top of the wick
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_maglev as kit
importlib.reload(kit)
from build_kit_maglev import Boxes, Painted, custom, existing, lib, line_lit_material, material, mel, new_material, report, static_mesh
import kit_lib
from kit_lib import Shape

# --- The train ------------------------------------------------------------------------------------------

PIECE = kit.PIECE
WIDE, LOW, HIGH, SKIN = 250, -300, 380, 18      # the tunnel inside: half width, floor, ceiling. The train is 168 wide to each side and 322 high
STUB = 2600                                     # half of the part around a standing train
DOOR = (125, 262)                               # its opening: half width, height
HALL = (150, -268, -700, 272)                   # the passage behind it: half width, from y, to y (there stands the wall of the place), height
CAPS = (-2200, 2450)                            # x of the black plates. The one behind stands closer: in the ring there is the wall of the shaft
# x and side of the lamps in a piece, and one more that only the stub has. The first and the last one are as far from the ends as from each other, more or less
LAMPS = ((1500, 1), (5300, -1), (8200, 1), (10500, -1))
STUB_LAMP = (-1900, -1)
LAMP_Y, LAMP_Z, LAMP_LIGHT = 236, 268, 26000

# --- The pier --------------------------------------------------------------------------------------------

PIER = (1160, 1500, 110, 80)                    # where the open part begins and ends, half width of the deck and of the open part
STAND = (1408, 82, 270)                         # the lever beside its tip: x, y and the direction in which it looks


# --- The way home ------------------------------------------------------------------------------------------

HOME = dict(half=245, gate=80, mast=285, rail=180, wall=730)       # the platform: half width, half of its openings, from its middle to the mast and to the wall. The rails of the mast stand at +-rail
# The way around the tank, seen from the middle of the tank: where it begins, its radius, half width, x where it ends, height at the beginning. It goes straight until it touches the circle
ROUND = dict(start=(555.0, 2850.0), radius=1570.0, half=85.0, end=360.0, high=481.5, low=1.5)
ROUND_LAMPS = (420, 1500, 2620, 3600, 4560)                         # where its lamps stand, along the way
POST = (22, 292)                                                    # the strip on a lamp post: to the right of the post, and how high


def round_way():
    """Length of the straight part, length of all, angle where the arc begins."""
    (x, y), r = ROUND['start'], ROUND['radius']
    far = math.hypot(x, y)
    touch = math.atan2(y, x) - math.acos(r / far)
    straight = math.sqrt(far * far - r * r)
    return straight, straight + r * (touch + math.acos(ROUND['end'] / r)), touch


def round_at(s, side=0.0, up=0.0):
    """A point of this way: `s` cm from its beginning, `side` cm to the right. Returns (x, y, z), and the direction in degrees."""
    straight, whole, touch = round_way()
    r = ROUND['radius']
    z = ROUND['high'] + (ROUND['low'] - ROUND['high']) * min(max(s / whole, 0.0), 1.0) + up
    if s <= straight:
        heading = touch - math.pi / 2
        x, y = ROUND['start'][0] + s * math.cos(heading), ROUND['start'][1] + s * math.sin(heading)
    else:
        a = touch - (s - straight) / r
        heading, x, y = a - math.pi / 2, r * math.cos(a), r * math.sin(a)
    return (x - side * math.sin(heading), y + side * math.cos(heading), z), math.degrees(heading)


def tunnel_shell(s, x0, x1, r, opening=None):
    """Walls, ceiling, floor and the beam that carries the train."""
    s.brush(0.60, Painted.LINING)
    s.span(x0, x1, WIDE, WIDE + SKIN, LOW - SKIN, HIGH + SKIN)
    if opening:
        half, high = opening
        s.span(x0, -half, -WIDE - SKIN, -WIDE, LOW - SKIN, HIGH + SKIN).span(half, x1, -WIDE - SKIN, -WIDE, LOW - SKIN, HIGH + SKIN)
        s.span(-half - 1, half + 1, -WIDE - SKIN + 0.4, -WIDE - 0.4, high, HIGH + SKIN).span(-half - 1, half + 1, -WIDE - SKIN + 0.4, -WIDE - 0.4, LOW - SKIN, -12)
    else:
        s.span(x0, x1, -WIDE - SKIN, -WIDE, LOW - SKIN, HIGH + SKIN)
    s.brush(0.52, Painted.LINING).span(x0, x1, -WIDE - 1, WIDE + 1, HIGH, HIGH + SKIN + 2)
    for side in (-1, 1):                                                                   # slants between wall and ceiling
        s.box((x0 + x1) / 2, side * (WIDE - 34), HIGH - 34, x1 - x0, 124, 16, roll=side * 45)
    s.brush(0.36).span(x0, x1, -WIDE - 1, WIDE + 1, LOW - SKIN - 2, LOW)
    s.brush(0.46).beam(x0, x1)
    for side in (-1, 1):                                                                   # a ledge along the foot of each wall, some covers on it are missing
        s.brush(0.42).span(x0, x1, side * 196, side * (WIDE + 1), LOW - 1, LOW + 118)
        x = x0
        while x < x1 - 1:
            b = min(x + r.uniform(300, 900), x1)
            if x1 - b < 200:
                b = x1
            if r.random() < 0.8 and not (opening and side < 0 and x < 300 and b > -300):
                s.brush(r.uniform(0.36, 0.50)).span(x + 4, b - 4, side * 200, side * (WIDE - 6), LOW + 116, LOW + 118 + r.uniform(5, 9))
            x = b


def lamp_box(s, x, side):
    s.brush(0.30).span(x - 36, x + 36, side * (LAMP_Y - 3), side * (WIDE + 1), LAMP_Z + 7, LAMP_Z + 13)
    s.brush(0.0, 1.0).span(x - 30, x + 30, side * (LAMP_Y + 2), side * (WIDE - 3), LAMP_Z - 5, LAMP_Z + 7.4)
    s.brush(0.34).path([(x - 34, side * (WIDE - 4), LAMP_Z + 2), (x - 70, side * (WIDE - 4), LAMP_Z - 8), (x - 84, side * (WIDE - 4), LAMP_Z - 90), (x - 84, side * (WIDE - 4), LOW + 116)], 2.2, 6)


def ribs(s, xs, opening=None):
    for x in xs:
        s.brush(0.50)
        for side in (-1, 1):
            if not (opening and side < 0 and abs(x) < opening[0] + 60):
                s.span(x - 32, x + 32, side * (WIDE - 20), side * (WIDE + 2), LOW + 117, HIGH - 60)
        s.span(x - 31, x + 31, -WIDE + 70, WIDE - 70, HIGH - 16, HIGH + 1)


def lines_through(s, x0, x1):
    """Cables and a pipe that go on in the next piece, so they are straight."""
    for y, z, radius, shade in ((WIDE - 13, 120, 6, 0.30), (WIDE - 11, 98, 4, 0.36), (-WIDE + 12, 330 - 60, 5, 0.30), (-WIDE + 24, LOW + 150, 13, 0.40)):
        if y < 0 and z < 200 and x0 < 0:         # not across the door of the station
            for a, b in ((x0, -330), (330, x1)):
                s.brush(shade).path([(a, y, z), (b, y, z)], radius, 8)
            continue
        s.brush(shade).path([(x0, y, z), (x1, y, z)], radius, 8)


def tunnel():
    r = random.Random(31)
    s = Painted()
    tunnel_shell(s, 0, PIECE, r)
    ribs(s, (60, 1010, 2300, 3120, 4380, 5820, 6900, 7460, 9240, 10060, 11180, 11940))
    lines_through(s, 0, PIECE)
    for x, side in LAMPS:
        lamp_box(s, x, side)
    # What was left here: a niche with a closed door, boxes on the wall, a bundle of pipes that comes in and goes out again
    s.brush(0.44).span(4500, 4760, WIDE - 26, WIDE + 1, LOW + 117, 60).brush(0.22).span(4530, 4730, WIDE - 27.5, WIDE - 20, LOW + 124, 34)
    for x, z, w, h in ((1620, 60, 90, 130), (1740, 90, 60, 70), (8330, 20, 120, 150), (10380, 70, 70, 110)):
        side = 1 if x < 9000 else -1
        s.brush(0.40).span(x, x + w, side * (WIDE - 22), side * (WIDE + 1), z, z + h).brush(0.30).span(x + 6, x + w - 6, side * (WIDE - 24), side * (WIDE - 20), z + 8, z + h - 8)
    for k, z in enumerate((176, 200, 224)):
        s.brush(0.36 + 0.05 * k)
        s.path(kit.rounded([(5900 + 30 * k, -WIDE - 6, z), (5900 + 30 * k, -WIDE + 18, z), (7300 - 24 * k, -WIDE + 18, z), (7300 - 24 * k, -WIDE - 6, z)], 16), 8, 8)
    return s


def tunnel_fast():
    """Nothing begins or ends along X, so nothing shows the speed. The lamps are a thin line, as dark as all of them together."""
    s = Painted()
    for side in (-1, 1):
        s.brush(0.60).span(0, PIECE, side * WIDE, side * (WIDE + SKIN), LOW - SKIN, HIGH + SKIN)
        s.brush(0.52).box(PIECE / 2, side * (WIDE - 34), HIGH - 34, PIECE, 124, 16, roll=side * 45)
        s.brush(0.42).span(0, PIECE, side * 196, side * (WIDE + 1), LOW - 1, LOW + 118)
        s.brush(0.0, 1.0).span(0, PIECE, side * (LAMP_Y + 2), side * (WIDE - 3), LAMP_Z - 1, LAMP_Z + 1)
    s.brush(0.52).span(0, PIECE, -WIDE - 1, WIDE + 1, HIGH, HIGH + SKIN + 2)
    s.brush(0.36).span(0, PIECE, -WIDE - 1, WIDE + 1, LOW - SKIN - 2, LOW)
    s.brush(0.46).beam(0, PIECE)
    lines_through(s, 0, PIECE)
    return s


def stub():
    s = Painted()
    tunnel_shell(s, -STUB, STUB, random.Random(5), DOOR)
    ribs(s, (-2560, -1500, -760, -190, 190, 820, 2060, 2560), DOOR)
    lines_through(s, -STUB, STUB)
    lamp_box(s, *LAMPS[0])
    lamp_box(s, *STUB_LAMP)
    # The frame of the opening, bright from the lamp in the passage
    half, high = DOOR
    s.brush(0.66).span(-half - 24, -half + 0.5, -WIDE - 2, -WIDE + 16, -30, high + 24).span(half - 0.5, half + 24, -WIDE - 2, -WIDE + 16, -30, high + 24)
    s.span(-half - 1, half + 1, -WIDE - 2, -WIDE + 15, high - 0.5, high + 24)
    return s


def caps():
    s = Painted().brush(0.0)
    for x in CAPS:
        s.span(x - 5, x + 5, -WIDE - 60, WIDE + 60, LOW - 60, HIGH + 60)
    return s


def station():
    """The passage between the train and the place. The wall with the door belongs to the place, it begins at HALL[2]."""
    half, y0, y1, high = HALL
    s, hull = Boxes(), Boxes()
    for t in (s, hull):
        t.span(-half - 30, half + 30, y1, y0 - 1, -34, 0)                                   # floor
        t.span(-124, 124, y0 - 2, kit.EDGE - 2, -11, -0.4)                                   # and the sill towards the train
        for side in (-1, 1):
            t.span(side * half, side * (half + 30), y1, y0 - 1, -1, high + 1)
            t.span(side * DOOR[0], side * (half + 1), y0 - 22, y0 - 1, -1, high + 1)
        t.span(-half - 30, half + 30, y1, y0 - 1.5, high, high + 30)
        t.span(-DOOR[0] - 1, DOOR[0] + 1, y0 - 21.5, y0 - 1.2, DOOR[1], high + 1)
    for y in (-392, -560):                                                                  # ribs
        for side in (-1, 1):
            s.span(side * (half - 13), side * (half + 1), y - 17, y + 17, -1, high + 1)
        s.span(-half + 12, half - 12, y - 16.5, y + 16.5, high - 15, high + 1)
    for side, z, w in ((-1, 236, 15), (1, 214, 9), (1, 238, 9)):                            # lines under the ceiling, and a rail for the hand
        s.span(side * (half - 13 - w), side * (half - 13), y1, y0 - 22, z - w / 2, z + w / 2)
    s.span(half - 9, half - 5, y1 + 20, y0 - 40, 96, 102).span(half - 5, half + 1, -640, -632, 94, 101).span(half - 5, half + 1, -330, -322, 94, 101)
    return s, hull


def gate():
    """10 m of flat wall with an opening of 240 x 260, for the place of one panel of the pipe."""
    s, hull = Shape(), Shape()
    w, low, top = 514, -30, 612

    def span(t, x0, x1, y0, y1, z0, z1, **more):
        t.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), **more)

    for t in (s, hull):
        for side in (-1, 1):
            span(t, side * 120, side * w, 0, 100, low, top, size=400)
        span(t, -121, 121, 0.6, 99.4, 260, top - 1, size=400)
        span(t, -121, 121, 0.6, 99.4, low + 1, -0.4, size=400)
    for side in (-1, 1):
        span(s, side * 119.2, side * 152, -26, 128, -1, 292, size=60)                        # frame
        for x, wide, deep in ((236, 26, 30), (372, 34, 44), (488, 26, 34)):                  # ribs
            span(s, side * (x - wide / 2), side * (x + wide / 2), -deep, 6, low + 1, top - 2, size=60)
        for z, tall in ((66, 130), (222, 150), (404, 170)):                                  # plates between them
            span(s, side * 254, side * 350, -9 - (z % 5), 4, z - tall / 2 + 6, z + tall / 2 - 6, size=16)
        span(s, side * 394, side * 470, -12, 4, 30, 350, size=16)
        s.box(side * 304, -16, 520, 14, 34, 40, size=12)
    span(s, -153, 153, -27, 129, 259.2, 294, size=60)
    span(s, -168, 168, -44, 5, 306, 330, size=40)                                            # hood above the door, a lamp fits below
    span(s, -w + 1, w - 1, -20, 6, 446, 470, size=40)
    for x0, x1, z, r in ((-w + 4, w - 4, 566, 9), (-w + 4, w - 4, 541, 6)):
        s.tube((x0 + x1) / 2, -24, z, r, x1 - x0, 10, pitch=90, size=30)
    return s, hull


def pier():
    start, end, half, tip = PIER
    s, hull = Boxes(), Boxes()
    hull.span(0, start + 1, -half, half, -14, 0).span(start, end, -tip, tip, -13, -0.2)
    # Deck: plates on two girders that get lower towards the end
    r = random.Random(8)
    x = 0.0
    while x < start - 1:
        b = x + r.choice((92, 118, 146))
        b = start if x < start < b + 80 else b
        s.span(x + 0.6, b - 0.6, -half, half, -5 - 0.5 * r.random(), -0.4 * r.random())
        x = b
    n = 17                                                                                  # the open part is a grating, one looks through it into the depth
    for i in range(n):
        y = -tip + 8 + (2 * tip - 16) * i / (n - 1)
        s.span(start, end - 5, y - 0.8, y + 0.8, -5, -0.3, size=4)
    for i in range(1, 7):
        x = start + (end - 5 - start) * i / 7
        s.span(x - 0.8, x + 0.8, -tip + 1, tip - 1, -4.4, -0.8, size=4)
    s.span(start - 0.5, start + 5, -tip, tip, -6, -0.2)
    for side in (-1, 1):
        s.solid(*([(x, side * a, -5.5), (x, side * (a + 14), -5.5), (x, side * (a + 14), -5.5 - h), (x, side * a, -5.5 - h)] for x, a, h in ((-30, 62, 96), (start - 60, 62, 40), (end - 4, 62, 14))), size=90)
        s.solid(*([(x, side * 56, z), (x, side * 84, z), (x, side * 84, z - 26), (x, side * 56, z - 26)] for x, z in ((-20, -690), (start - 230, -44))), size=90)        # strut
        s.solid(*([(x, side * 62, z), (x, side * 78, z), (x, side * 78, z - 14), (x, side * 62, z - 14)] for x, z in ((8, -330), (430, -330 - 50))), size=60)
        s.span(-24, 4, side * 40, side * 118, -760, -640).span(-24, 3, side * 50, side * 108, -372, -300)       # shoes on the wall
        s.span(start, end - 0.5, side * (tip - 5), side * (tip + 1), -9, 2.5)                   # a low edge along the open part
    s.span(end - 5.5, end + 0.5, -tip - 0.5, tip + 0.5, -9.4, 2)
    for x in (120, 390, 660, 930, start - 20, end - 60):
        s.span(x - 6, x + 6, -72, 72, -34 if x < start else -20, -7)
    for x, z in ((215, -520), (460, -345), (690, -200)):                                    # between the struts
        s.span(x - 5, x + 5, -58, 58, z - 10, z)
    for i, side in enumerate((-1, 1)):                                                      # railings, until the open part
        s.rail(0, side * (half - 5), start, side * (half - 5), 0, 160)
        s.box(start, side * (half - 5), 55, 9, 9, 120)
        hull.span(0, start + 4, side * (half - 8.1), side * (half - 1.9), -1.1 - 0.1 * i, 110 + 0.1 * i)
    # What the lever hangs on: a thin post. Its cable runs back below the deck
    x, y, yaw = STAND
    c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for t in (s, hull):
        t.box(x - 8 * c, y - 8 * d, 125, 14, 36, 62, yaw=yaw)
    s.tube(x - 8 * c, y - 8 * d, 40, 4.2, 110, 10, size=9).box(x - 7 * c, y - 7 * d, 158, 20, 42, 5, yaw=yaw)
    s.span(x - 16, x + 16, 58, y + 14, -17, -10)                                               # it stands on an arm beside the deck
    s.path(kit.rounded([(x - 6, y + 13, 100), (x - 6, y + 13, -24), (start - 40, 30, -26), (20, 30, -60)], 24), 2.6, 6, size=7)
    return s, hull


LOOK = (290, 80)                                # length, half width
BARS = (281, 295)                               # along X and along Y


def look():
    long, half = LOOK
    s, hull = Boxes(), Boxes()
    hull.span(-30, long, -half, half, 0, 8)
    for i in range(18):
        y = -half + 6 + (2 * half - 12) * i / 17
        s.span(-34, long - 1, y - 0.8, y + 0.8, 3, 8, size=4)
    for x in (-34, 60, 130, 200, 262):
        s.span(x - 0.8, x + 0.8, -half + 1, half - 1, 3.6, 7.4, size=4)
    for i, side in enumerate((-1, 1)):
        y = side * (half - 14)
        s.span(-36, long, side * half - 3 + 0.1 * i, side * half + 3, 0, 8.6)
        s.span(-1, long - 6, y - 6, y + 6, -18, 2.6)
        s.solid(*([(x, y - 5, z), (x, y + 5, z), (x, y + 5, z - 11), (x, y - 5, z - 11)] for x, z in ((-1, -250), (long - 40, -15))), size=60)       # strut
        s.span(-1, 5, y - 13, y + 13, -290, -226)
        for z in (56, 106):
            s.path([(-18, side * half, z), (long - 2, side * half, z)], 1.7, 8, size=9)
        for x in (-18, long * 0.45, long - 2):
            s.path([(x, side * half, 4), (x, side * half, 106)], 1.9, 8, size=9)
        hull.span(-20, long, *sorted((side * half - 2, side * half + 2)), 7, 108)
    s.span(long - 3, long + 3, -half + 1, half - 1, 0.4, 8.2)
    for z in (56, 106):
        s.path([(long - 2, -half, z), (long - 2, half, z)], 1.7, 8, size=9)
    hull.span(long - 4, long, -half, half, 7.5, 107.5)
    return s, hull


def oriel_bars():
    x1, y1 = BARS
    s, hull = Boxes(), Boxes()
    s.path([(8, 4, 60), (8, y1, 60)], 1.8, 8, size=9)                       # low, so that one looks over it straight down
    for z in (58, 106):
        s.path([(8, 4, z), (x1, 4, z)], 1.8, 8, size=9)
    s.path([(8, 4, 10), (8, 4, 106)], 2.1, 8, size=9)
    hull.span(6, 10, 2, y1, 10, 62).span(6, x1, 2, 6, 10.5, 108)
    return s, hull


def pack():
    """A backpack against a wall at -X, with a mat rolled up on it."""
    s = Boxes()
    s.box(15, 0, 25, 22, 34, 47, pitch=6, bevel=5)
    s.box(28, 0, 17, 9, 27, 24, pitch=6, bevel=3)                                             # pocket
    s.box(16, 0, 49, 25, 35, 7, pitch=9, bevel=3).box(29, 0, 43, 3, 33, 13, pitch=10, bevel=1)      # flap
    for y in (-9, 9):
        s.path([(30.4, y, 47), (31.4, y, 38), (33.5, y, 28), (34.4, y, 17), (33.5, y, 7)], 1.1, 5, size=2)
        s.path([(4, y, 46), (-2, y * 1.25, 40), (-3, y * 1.5, 26), (2, y * 1.6, 9)], 1.6, 6, size=3)
    for side in (-1, 1):
        s.box(15, side * 19, 15, 15, 8, 24, pitch=6, bevel=2.5)
    s.path([(12, -31, 60), (12, 31, 60)], 8.5, 14, size=17)
    for y in (-13, 13):
        s.path([(12 + 9.2 * math.cos(a), y, 60 + 9.2 * math.sin(a)) for a in (math.tau * i / 10 for i in range(11))], 0.9, 5, size=2)
    s.path([(31, 14, 47), (36, 16, 46), (40, 17, 38), (43, 15, 20), (46, 18, 1.2), (52, 20, 0.9)], 0.8, 5, size=1.6)       # an open strap that lies on the floor
    return s


def scarf():
    """Tied around the bar of a railing that runs along X, both ends hang down at -Y."""
    s = Boxes()
    s.tube(0, 0, -2.5, 5.0, 13, 10, pitch=90, size=10).box(1, -5.4, -4, 11, 7, 9, yaw=12, pitch=20, bevel=2)
    for x, long, lean, turn in ((-3.5, 74, -7, 0.0), (4.5, 52, 10, 1.7)):
        def cloth(u, v, face):
            down = long * v
            wide = 9 + 9 * min(1, v * 2.2)
            fold = 2.2 * math.sin(u * 9 + turn + 2 * v) * min(1, 0.3 + v)
            return x + lean * v ** 1.4 + (u - 0.5) * wide, -7 - 5 * v + fold + face * 0.35 - 3 * math.sin(3 * v + turn), -6 - down
        for face in (-1, 1):
            s.parts.append((30.0, cloth_sheet(lambda u, v, f=face, c=cloth: c(u, v, f), face)))
    return s


def cloth_sheet(point, face):
    """Shape.sheet() always looks up. Hanging cloth needs both sides."""
    def build(m, error):
        nu, nv = (8, 14) if error < 1 else (3, 5)
        grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
        vertices, normals, triangles = [], [], []
        for i in range(nu + 1):
            for j in range(nv + 1):
                n = kit.unit(kit.cross(kit.sub(grid[min(i + 1, nu)][j], grid[max(i - 1, 0)][j]), kit.sub(grid[i][min(j + 1, nv)], grid[i][max(j - 1, 0)])))
                k = 1 if n[1] * face > 0 else -1
                vertices.append(grid[i][j])
                normals.append(tuple(k * v for v in n))
                if i and j:
                    d = i * (nv + 1) + j
                    triangles += [(d - nv - 2, d - nv - 1, d), (d - nv - 2, d, d - 1)]
        kit.append_buffers(m, vertices, normals, triangles)
    return build


# --- The way home ------------------------------------------------------------------------------------------

def bars(s, points, radius=2.3, sides=8, size=60):
    """The three bars of a railing over the points (x, y, z) on the floor."""
    for h, r in ((38, radius * 0.8), (74, radius * 0.8), (108, radius)):
        s.path([(x, y, z + h) for x, y, z in points], r, sides, size=size)


def fence(s, hull, x0, y0, x1, y1, posts=2, z=0.0):
    bars(s, [(x0, y0, z), (x1, y1, z)])
    for i in range(posts):
        k = i / (posts - 1)
        s.box(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, z + 50, 7, 7, 104, size=30)
    hull.span(min(x0, x1) - 3, max(x0, x1) + 3, min(y0, y1) - 3, max(y0, y1) + 3, z - 1, z + 110)


def home_lift():
    half, gate, mast, rail = HOME['half'], HOME['gate'], HOME['mast'], HOME['rail']
    s, hull = Boxes(), Boxes()
    hull.span(-half, half, -half, half, -22, 0)
    for side in (-1, 1):                                                                    # its frame
        s.span(side * (half - 12), side * half, -half, half, -22, 1.2)
        s.span(-half + 11.5, half - 11.5, side * (half - 12), side * (half - 0.4), -21.6, 0.9)
        s.span(side * 118, side * 134, -half + 11, half + 16, -46, -21)                      # girders, they carry it out from the mast
        s.solid(*([(side * 119, y, -45), (side * 133, y, -45), (side * 133, y, low), (side * 119, y, low)] for y, low in ((half + 14, -138), (-60, -58))), size=60)
    r = random.Random(12)
    y = -92.0                                                                               # plates, and in front a grating: there one looks through the floor
    s.span(-half + 11, half - 11, -98, -92, -18, 0.4)
    for y1 in (18.0, 126.0, half - 11.5):
        x = -half + 11.5
        while x < half - 12:
            b = min(x + r.choice((104, 131, 157)), half - 11.5)
            b = half - 11.5 if half - 11.5 - b < 50 else b
            s.span(x + 0.5, b - 0.5, y + 0.5, y1 - 0.5, -5.5, -0.5 * r.random(), size=40)
            x = b
        y = y1
    n = 74
    for i in range(n):
        x = -half + 15 + (2 * half - 30) * i / (n - 1)
        s.span(x - 0.8, x + 0.8, -half + 11, -97, -5, -0.3, size=4)
    for y in (-206, -178, -150, -122):
        s.span(-half + 11, half - 11, y - 0.8, y + 0.8, -4.4, -0.8, size=4)
    e = half - 7
    fence(s, hull, -e, -e, e, -e, 4)
    for side in (-1, 1):
        fence(s, hull, side * e, -e + 0.6, side * e, -gate, 2)
        fence(s, hull, side * e, gate, side * e, e, 2)
        s.span(side * (e - 2), side * (e + 2), -e, -gate - 2, 0, 12).span(side * (e - 2), side * (e + 2), gate + 2, e, 0, 12)
    s.span(-e, e, -e - 2, -e + 2, 0, 12)
    bars(s, [(-e, e, 0), (e, e, 0)])
    hull.span(-e, e, e - 4, e + 4, -1, 110)
    for side in (-1, 1):                                                                    # what climbs: a frame with rollers on both rails
        s.span(side * rail - 11, side * rail + 11, half + 2, half + 18, -150, 332)
        for z in (-128, 304):
            s.span(side * rail - 20, side * rail + 20, half + 17, mast - 12, z - 17, z + 17)
            for q in (-1, 1):
                s.tube(side * rail + q * 19, mast - 8, z, 8, 26, 12, roll=90, size=16)
    for z in (-146, 326):
        s.span(-rail - 10, rail + 10, half + 3, half + 17, z - 8, z + 8)
    s.span(-86, 86, half + 1, mast - 18, 196, 262).span(-80, 80, half - 3, half + 2, 202, 256)            # its motor
    s.tube(116, half + 14, 229, 18, 62, 14, pitch=90, size=30)
    # The lamp on an arm. Its glass is dark, the light comes from place_ring.py
    for x in (-62, 62):
        s.solid(*([(x - 4, y, z), (x + 4, y, z), (x + 4, y, z - 8), (x - 4, y, z - 8)] for y, z in ((half + 4, 331), (62, 318))), size=40)
    s.span(-78, 78, 46, 78, 309, 315).span(-78, -73, 48, 76, 296, 310).span(73, 78, 48, 76, 296, 310)
    # The board for its button
    s.span(-22, 22, 219, 232, 92, 160).span(-24, 24, 217, 233, 159, 163).span(-6, 6, 226, 234, 0, 93)
    hull.span(-24, 24, 219, 233, 0, 163)
    s.path(kit.rounded([(14, 231, 96), (14, 231, 30), (14, half + 8, 30), (60, half + 8, 196)], 14), 1.6, 6, size=8)
    return s, hull


def mast():
    s = Boxes()
    for side in (-1, 1):
        x = side * HOME['rail']
        s.span(x - 9, x + 9, -8, 8, 0, 1000, size=90).span(x - 16, x + 16, 7, 11, 0, 1000, size=20)
        for i in range(4):
            s.span(x - 13, x + 13, -10, 9, 250 * i + 3, 250 * i + 17, size=14)
    for i in range(4):
        z = 10 + 250 * i
        s.span(-172, 172, -4, 4, z - 5, z + 5, size=60)
        slope = 0.69 if i % 2 else -0.69
        s.solid(*([(x, -2, slope * x + z + 129), (x, 3, slope * x + z + 129), (x, 3, slope * x + z + 121), (x, -2, slope * x + z + 121)] for x in (-172, 172)), size=60)
    return s


def mast_arm(long=None):
    s = Boxes()
    long = long or HOME['wall'] - HOME['mast']
    for side in (-1, 1):
        x = side * HOME['rail']
        s.span(x - 10, x + 10, 9, long, -10, 10, size=60)
        s.solid(*([(x - 6, y, z), (x + 6, y, z), (x + 6, y, z - 12), (x - 6, y, z - 12)] for y, z in ((40, -9), (long, -300))), size=60)
        s.span(x - 34, x + 34, long - 12, long + 4, -46, 34).span(x - 30, x + 30, long - 12, long + 4, -350, -270)
    s.span(-HOME['rail'], HOME['rail'], 60, 76, -8, 8, size=60)
    return s


def guard(s, hull, x, low):
    """The railing on that side of a stop where nothing is. It doesn't move, so the platform needs no gates."""
    y = HOME['gate'] + 14
    fence(s, hull, x, -y, x, y)
    for q in (-y, y):
        s.box(x, q, (low - 2) / 2, 10, 10, abs(low) + 2, size=60)


def mast_foot():
    s, hull = Boxes(), Boxes()
    rail, wall = HOME['rail'], HOME['wall']
    for side in (-1, 1):
        x = side * rail
        s.span(x - 14, x + 14, -HOME['half'], wall, -192, -160, size=90)
        s.solid(*([(x - 9, y, z), (x + 9, y, z), (x + 9, y, z - 20), (x - 9, y, z - 20)] for y, z in ((-120, -190), (wall, -640))), size=90)
        s.span(x - 40, x + 40, wall - 12, wall + 4, -240, -120).span(x - 34, x + 34, wall - 12, wall + 4, -720, -600)
        for y in (-150, 150):                                                                # it rests on these
            s.span(side * 126 - 13, side * 126 + 13, y - 13, y + 13, -161, -56, size=60).span(side * 126 - 16, side * 126 + 16, y - 16, y + 16, -58, -47.5, size=60)
    for y in (-HOME['gate'] - 14, HOME['gate'] + 14, -150, 150):
        s.span(-rail - 13, HOME['half'] + 28 if abs(y) < 120 else rail + 13, y - 9, y + 9, -186, -166, size=60)
    guard(s, hull, HOME['half'] + 20, -167)
    return s, hull


def mast_head():
    s, hull = Boxes(), Boxes()
    x, wall, mast, rail = -HOME['half'] - 16, HOME['wall'], HOME['mast'], HOME['rail']
    guard(s, hull, x, -30)
    s.span(x - 9, x + 9, -HOME['gate'] - 24, wall, -52, -29, size=90)
    s.solid(*([(x - 6, y, z), (x + 6, y, z), (x + 6, y, z - 14), (x - 6, y, z - 14)] for y, z in ((60, -51), (wall, -420))), size=90)
    s.span(x - 34, x + 34, wall - 12, wall + 4, -90, 0).span(x - 28, x + 28, wall - 12, wall + 4, -470, -390)
    s.span(-rail - 26, rail + 26, mast - 14, mast + 16, 396, 424, size=90)                    # the end of the mast, with two wheels for a rope that is gone
    for side in (-1, 1):
        s.tube(side * 60, mast + 1, 452, 34, 9, 18, pitch=90, size=60).span(side * 60 - 9, side * 60 + 9, mast - 7, mast + 9, 420, 456)
    return s, hull


def round_part(first, last, seed, deep):
    """A part of the way around the tank, from `first` to `last` cm. `deep`: (along, depth of its girders)"""
    s, hull = Boxes(), Boxes()
    straight, whole, touch = round_way()
    half = ROUND['half']
    r = random.Random(seed)

    def depth(a):
        for (a0, d0), (a1, d1) in zip(deep, deep[1:]):
            if a <= a1:
                return d0 + (d1 - d0) * max(a - a0, 0) / (a1 - a0)
        return deep[-1][1]

    def beam(offset, wide, top, low, stops, size):
        s.solid(*([round_at(a, offset - wide / 2, top)[0], round_at(a, offset + wide / 2, top)[0], round_at(a, offset + wide / 2, low(a))[0], round_at(a, offset - wide / 2, low(a))[0]] for a in stops), size=size)

    a0, a1 = max(first, 0), min(last, whole)
    n = max(1, round((a1 - a0) / 165))
    stops = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    at = first
    while at < last - 1:                                                                    # the deck: plates of different length, some are gratings
        b = at + r.choice((104, 122, 148))
        b = last if last - b < 60 else b
        up = -0.6 * r.random()
        if a0 < at and b < a1 and r.random() < 0.30:
            for i in range(26):
                y = -half + 8 + (2 * half - 16) * i / 25
                beam(y, 1.6, up, lambda a: -5, (at + 1, b - 1), 4)
            for k in (0.03, 0.35, 0.67, 0.97):
                beam(0, 2 * half - 8, up - 0.7, lambda a: -4.4, (at + (b - at) * k - 0.9, at + (b - at) * k + 0.9), 4)
        else:
            beam(0, 2 * half - 5, up, lambda a: -5, (at + 0.6, b - 0.6), 60)
        at = b
    for side in (-1, 1):
        beam(side * half, 6, 4.0 + 0.2 * side, lambda a: -13, stops, 60)                      # edges
        beam(side * 52, 13, -5.5, lambda a: -5.5 - depth(a), stops, 90)                       # girders
        bars(s, [round_at(a, side * (half - 1))[0] for a in [max(first, 12), *stops[1:-1], min(last, whole - 6)]])
        m = max(1, round((min(last, whole - 6) - max(first, 12)) / 190))
        for i in range(m + 1):
            a = max(first, 12) + (min(last, whole - 6) - max(first, 12)) * i / m
            if first <= 0 or i:                                                             # the first post of a part belongs to the one before
                (x, y, z), yaw = round_at(a, side * (half - 1))
                s.box(x, y, z + 50, 7, 7, 106, yaw=yaw, size=30)
    n = max(1, round((a1 - a0) / 330))
    for i in range(n):                                                                      # between the girders
        a = a0 + (a1 - a0) * (i + 0.5) / n
        beam(0, 100, -9, lambda q: -9 - min(depth(q), 26), (a - 5, a + 5), 30)
    if first >= straight - 1:                                                               # from the tank reach arms below it
        for i in range(8):
            a = straight + 120 + (whole - straight - 330) * i / 7
            (x, y, z), yaw = round_at(a)
            c, d = x / math.hypot(x, y), y / math.hypot(x, y)
            for wide, high, ends in ((13, 15, ((1344, -34), (ROUND['radius'] + half - 6, -34))), (10, 12, ((1344, -212), (ROUND['radius'] + 40, -47)))):
                s.solid(*([(q * c - k * d, q * d + k * c, z + h - e) for k, e in ((-wide / 2, 0), (wide / 2, 0), (wide / 2, high), (-wide / 2, high))] for q, h in ends), size=60)
            s.box(1348 * c, 1348 * d, z - 130, 12, 46, 220, yaw=math.degrees(math.atan2(d, c)), size=60)
    # What one stands on and leans on
    n = 1 if last <= straight + 1 else round((last - first) / 220)
    marks = [first + (last - first) * i / n for i in range(n + 1)]
    if first < 0:
        marks.insert(1, 0.0)
    if last > whole:
        marks.insert(-1, whole)
    for a, b in zip(marks, marks[1:]):
        for offset, wide, high, base in ((0, 2 * half + 6, 14, -14), *((side * (half - 1), 8, 111, -1) for side in (-1, 1))):
            if base == -1 and (b <= 0 or a >= whole):
                continue
            p, q = round_at(a, offset)[0], round_at(b, offset)[0]
            flat = math.dist(p[:2], q[:2])
            hull.box((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 + base + high / 2, math.dist(p, q) + 3, wide, high,
                     pitch=math.degrees(math.atan2(q[2] - p[2], flat)), yaw=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    return s, hull


def plank(run, rise):
    s, hull = Boxes(), Boxes()
    x0, x1 = -26, run + 9
    turn = math.degrees(math.atan2(rise, run))

    def at(x):
        return 2.5 + rise * x / run

    def slab(a, b, y0, y1, up, down, size=30):
        s.solid(*([(x, y0, at(x) + up), (x, y1, at(x) + up), (x, y1, at(x) - down), (x, y0, at(x) - down)] for x in (a, b)), size=size)

    for i, (y0, y1) in enumerate(((-72, -25), (-23.5, 24), (25.5, 72))):
        slab(x0 + (6, 0, 9)[i], x1 - (0, 5, 2)[i], y0, y1, (0, 0.4, -0.2)[i], 4)
    for i in range(7):
        x = 18 + (run - 34) * i / 6
        slab(x - 2, x + 2, -66, 66, 2.2, 1, 6)
    for y in (-58, 58):
        slab(-6, run + 4, y - 5, y + 5, -3.5, 15)
    for y in (-73, 73):
        slab(x0 + 4, x1 - 3, y - 1, y + 1, 5, 6, 12)
    long = math.hypot(x1 - x0, at(x1) - at(x0))
    hull.box((x0 + x1) / 2, 0, (at(x0) + at(x1)) / 2 - 6, long, 146, 12, pitch=turn)
    return s, hull


def lamp_post():
    y, z = POST
    s = Boxes().span(-3.5, 3.5, -3.5, 3.5, -30, z + 16).span(-7, 7, -6, 6, -34, 14)
    s.span(-64, 64, -2.5, 2.5, z + 8, z + 14)
    for x in (-60, 60):
        s.span(x - 2, x + 2, 2, y + 3, z + 9, z + 13).span(x - 2, x + 2, y - 3, y + 3, z - 14, z + 9.5)
    return s


def flame():
    return Shape().lathe(0, 0, -0.4, [(0, 0), (0.42, 0.35), (0.62, 1.1), (0.55, 1.9), (0.32, 2.9), (0.12, 3.8), (0, 4.3)], 12, smooth=True, size=5)


GLOWS = {'Teal': (0.022, 0.125, 0.122), 'Pale': (0.150, 0.146, 0.132), 'Arc': (0.105, 0.135, 0.190)}       # light of the lamps on the wall, also in build_wall_lights.py


def nearest_lamp():
    """HLSL for the closest lamp. Its border lies in the middle between two of them, where hardly any light is left."""
    lamps = [STUB_LAMP, *LAMPS]
    code = ''
    for (a, side), (b, _) in zip(lamps, lamps[1:]):
        code += f'Pos.x < {(a + b) / 2:.1f} ? float4({a}.0, {side * (LAMP_Y - 12)}.0, {LAMP_Z}.0, {LAMP_LIGHT}.0) : '
    a, side = lamps[-1]
    return f'({code}float4({a}.0, {side * (LAMP_Y - 12)}.0, {LAMP_Z}.0, {LAMP_LIGHT}.0))'


def build():
    concrete, metal, deck, cloth = (existing(name) for name in ('M_Concrete', 'M_Metal', 'M_Deck', 'M_Cloth'))
    # No air at all: a lamp comes out of the black, passes, and is gone again
    dark = line_lit_material('M_Ring_Tunnel', [], 0.0, 1.0, (0.0016, 0.0021, 0.0030), (0.0, 0.0, 0.0), 640.0, nearest_lamp(), segment=(PIECE / 12, 12), row=(100000.0, 96.0),
                             run='saturate((Pos.z - lerp(-60.0, 200.0, zones.g)) / 120.0)', grime=f'lerp(0.55, 1.0, saturate((Pos.z - ({LOW + 118}.0)) / 90.0))')
    # As bright as the lamps are on average: one of them every 30 m, seen from the wall below it
    fast = line_lit_material('M_Ring_Tunnel_Fast', [], 0.0, 1.0, (0.0016, 0.0021, 0.0030), (0.0, 0.0, 0.0), 640.0,
                             f'float4(Pos.x, Pos.y > 0.0 ? {LAMP_Y - 12}.0 : {12 - LAMP_Y}.0, {LAMP_Z}.0, {LAMP_LIGHT * 0.13:.0f}.0)', run='0.0',
                             grime=f'lerp(0.55, 1.0, saturate((Pos.z - ({LOW + 118}.0)) / 90.0))', still=True)
    wool = material('M_Ring_Scarf', (0.20, 0.030, 0.022), 0.95)
    teal = material('M_Ring_Lamp_Teal', (0.0, 0.0, 0.0), 1.0, emissive=(1.6, 8.4, 8.0))
    pale = material('M_Ring_Lamp_Pale', (0.0, 0.0, 0.0), 1.0, emissive=(12.0, 11.2, 9.6))
    meshes = {}

    def add(name, shape, mat, collision=None, **more):
        meshes[name] = static_mesh(name, shape, mat, collision=collision, **more)

    add('SM_Ring_Tunnel', tunnel(), dark, lods=False)
    add('SM_Ring_Tunnel_Fast', tunnel_fast(), fast, lods=False)
    add('SM_Ring_Stub', stub(), dark, lods=False)
    add('SM_Ring_Caps', caps(), dark, lods=False)
    shape, hull = station()
    add('SM_Ring_Station', shape, concrete, hull, lods=False)
    shape, hull = gate()
    add('SM_Ring_Gate', shape, concrete, hull)
    shape, hull = pier()
    add('SM_Ring_Deck_Pier', shape, deck, hull, thin=6.0, lod_scale=1.0)
    shape, hull = look()
    add('SM_Ring_Look', shape, deck, hull, thin=4.0, lod_scale=1.0)
    shape, hull = oriel_bars()
    add('SM_Ring_Bars', shape, deck, hull, thin=4.0, lod_scale=1.0)
    add('SM_Ring_Pack', pack(), cloth, Boxes().span(2, 34, -23, 23, 0, 68), lod_scale=1.0)
    add('SM_Ring_Scarf', scarf(), wool, lod_scale=1.0)
    # The way home
    shape, hull = home_lift()
    add('SM_Ring_Lift', shape, deck, hull, thin=6.0, lod_scale=1.0)
    add('SM_Ring_Mast', mast(), metal, thin=10.0)
    add('SM_Ring_Mast_Arm', mast_arm(), metal, thin=10.0)
    shape, hull = mast_foot()
    add('SM_Ring_Mast_Foot', shape, metal, hull, thin=6.0, lod_scale=1.0)
    shape, hull = mast_head()
    add('SM_Ring_Mast_Head', shape, metal, hull, thin=6.0, lod_scale=1.0)
    straight, whole, _ = round_way()
    shape, hull = round_part(-58, straight, 41, ((0, 22), (straight * 0.5, 74), (straight, 26)))
    add('SM_Ring_Round_A', shape, deck, hull, thin=6.0, lod_scale=1.0)
    shape, hull = round_part(straight, whole + 46, 42, ((straight, 26), (whole, 24)))
    add('SM_Ring_Round_B', shape, deck, hull, thin=6.0, lod_scale=1.0)
    for run, rise in ((220, 60), (240, 52)):
        shape, hull = plank(run, rise)
        add(f'SM_Ring_Plank_{rise}', shape, deck, hull, thin=3.0, lod_scale=1.0)
    add('SM_Ring_Lamp_Post', lamp_post(), metal, thin=6.0)
    add('SM_Ring_Flame', flame(), material('M_Ring_Flame', (0.0, 0.0, 0.0), 1.0, emissive=(26.0, 11.0, 2.6)), lods=False)
    for name, mat, color in (('Teal', teal, GLOWS['Teal']), ('Pale', pale, GLOWS['Pale']), ('Arc', None, GLOWS['Arc'])):
        if mat:
            add(f'SM_Ring_Lamp_{name}', Shape().box(11, 0, 0, 22, 1090, 60, size=60).box(9, 0, -62, 16, 1000, 12, size=12), mat, lod_scale=1.0)
        add(f'SM_Ring_Glow_{name}', Shape().sheet(4, 4, lambda u, v: (0, (u - 0.5) * 3400, -1900 + 3000 * v)), kit_lib.wall_light_material(f'M_Ring_Glow_{name}', color), lods=False)
    return report(meshes)


if __name__ != 'build_kit_ring':        # place_ring.py only wants the numbers
    RESULT = build()
