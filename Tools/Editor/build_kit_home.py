"""Builds the string of bulbs around the model in the first corridor, see AStratumPlaceLights and place_cell.py: one bulb for every place of the way, it burns once the player got there.
Units are cm. Safe to run again. Needs build_kit.py, build_kit_lamps.py (M_Lamp_Trail_Cage) and build_kit_cell.py (M_Cell_Thread).

Both in the space of the room: X along the corridor from the wall one comes through at first, Y to the right of its middle, Z 0 at the galleries
  SM_Home_String        the cable from the model up to the beams and once around, with its hooks and the sockets
  SM_Home_Thread        the red thread, wound around the first part of the cable
  SM_Home_Bulb          a bulb, hangs down from its origin at the socket. It reads from custom data 0 of the instance how bright it is
"""
import importlib
import math
import os
import sys

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import existing, report, static_mesh
from round_lib import Round

ALWAYS = 99999                  # as `size`: a part that no LOD leaves out
BEAMS, UNDER = (220.0, 470.0, 730.0, 980.0), 348.0            # as in place_cell.py: where the beams are, and their lower edge. No hand gets up there
SIDE = 300.0                    # of the middle, between the model and the pipes along the walls
HOOK = UNDER - 5.0
CORNER = (792.0, -28.0, 214.0)  # the post of the model where the cable begins
SAG = 21.0
SOCKET = 7.6                    # from the cable down to where a bulb begins

# It begins over the way out and leads once around the model
HOOKS = [(BEAMS[3], 0.0), *((a, SIDE) for a in reversed(BEAMS)), (BEAMS[0], 0.0), *((a, -SIDE) for a in BEAMS), (BEAMS[3], 0.0)]


def hanging(p, q, sag, n=14):
    """Points of a cable between two hooks."""
    return [tuple(p[k] + (q[k] - p[k]) * t - (4 * sag * t * (1 - t) if k == 2 else 0) for k in range(3)) for t in (i / n for i in range(n + 1))]


def lead():
    return hanging(CORNER, (*HOOKS[0], HOOK), 16.0, 16)


def loop():
    points = [(*HOOKS[0], HOOK)]
    for p, q in zip(HOOKS, HOOKS[1:]):
        points += hanging((*p, HOOK), (*q, HOOK), SAG * math.dist(p, q) / 260)[1:]
    return points


def sockets(count):
    """Where the `count` bulbs hang on the cable, all as far from each other, and which way the cable runs there."""
    points = loop()
    reach = [0.0]
    for p, q in zip(points, points[1:]):
        reach.append(reach[-1] + math.dist(p, q))
    found = []
    for i in range(count):
        at = reach[-1] * (i + 0.5) / count
        k = next(k for k in range(len(points) - 1) if reach[k + 1] >= at)
        t = (at - reach[k]) / (reach[k + 1] - reach[k])
        p, q = points[k], points[k + 1]
        found.append((*(p[j] + (q[j] - p[j]) * t for j in range(3)), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    return found


def bulbs(count):
    """Origins of SM_Home_Bulb."""
    return [(x, y, z - SOCKET, yaw) for x, y, z, yaw in sockets(count)]


def string(count):
    s = Round()
    s.path(lead(), 0.55, 6, size=ALWAYS)
    s.path(loop(), 0.55, 6, size=ALWAYS)
    for a, b in HOOKS[:-1]:                     # screwed into the beam from below
        s.path([(a, b, UNDER + 1), (a, b, UNDER - 2), (a + 1.5, b, UNDER - 3.6), (a + 1.5, b, UNDER - 5.4), (a, b, UNDER - 6.6), (a - 1.5, b, UNDER - 5.6)], 0.32, 5, size=6)
        s.lathe(a, b, UNDER - 0.6, [(1.8, 0), (1.8, 0.7)], 10, size=6)
    for x, y, z, yaw in sockets(count):
        with s.at(x, y, z, yaw=yaw):
            s.lathe(0, 0, -SOCKET, [(1.9, 0), (2.25, 0.3), (2.25, 3.6), (1.8, 4.4), (1.1, 5.6), (0.9, 7.2), (1.0, 8.2), (0.0, 8.4)], 14, smooth=True, size=ALWAYS)
            s.tube(0, 0, 0, 0.95, 4.6, 8, pitch=90, size=6)             # the tape around the splice
    x, y, z = CORNER
    for k in range(3):                          # tied to the post
        s.tube(x, y, z - 3.2 - 1.3 * k, 0.5, 0.01 + 9.0, 6, roll=90, yaw=30, size=6)
    return s


def thread():
    """Around the cable, tight at first and then looser."""
    points, way = lead(), []
    steps, turns = 260, 26
    for i in range(steps + 1):
        t = (i / steps) ** 1.4 * 0.62
        k = min(int(t * (len(points) - 1)), len(points) - 2)
        f = t * (len(points) - 1) - k
        p, q = points[k], points[k + 1]
        x, y, z = (p[j] + (q[j] - p[j]) * f for j in range(3))
        along = math.atan2(q[1] - p[1], q[0] - p[0])
        a = math.tau * turns * i / steps
        side, up = 0.85 * math.cos(a), 0.85 * math.sin(a)
        way.append((x - side * math.sin(along), y + side * math.cos(along), z + up))
    s = Round()
    s.path(way, 0.32, 5, size=ALWAYS)
    x, y, z = way[-1]
    s.path([way[-1], (x + 0.8, y + 0.6, z - 3), (x - 0.4, y + 0.9, z - 7), (x + 0.5, y + 0.2, z - 11)], 0.3, 5, size=ALWAYS)         # its end hangs down
    return s


def bulb():
    s = Round()
    s.lathe(0, 0, 0, [(0.0, -10.4), (1.5, -10.0), (2.8, -8.9), (3.45, -7.1), (3.4, -5.4), (2.7, -3.6), (1.95, -2.1), (1.7, -0.6), (1.7, 0.4)], 18, smooth=True, size=ALWAYS)
    return s


def build(count=21):
    black = existing('M_Cable')
    meshes = {name: static_mesh(name, shape, mat, None, lods=False) for name, shape, mat in (
        ('SM_Home_String', string(count), black), ('SM_Home_Thread', thread(), existing('M_Cell_Thread')), ('SM_Home_Bulb', bulb(), existing('M_Lamp_Trail_Cage')))}
    return report(meshes)


if __name__ != 'build_kit_home':        # place_cell.py only wants the places of the bulbs
    RESULT = build()
