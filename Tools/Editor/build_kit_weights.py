"""Builds the meshes of the hall of counterweights in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_textures.py and build_kit.py. build_weights.py places everything.

The origin of a weight is the middle of the deck the player stands on. The player walks over it along Y, between two posts that carry the ropes.
The ropes are part of the mesh: they reach through the ceiling of the hall, so nobody sees their end when the weight is at its top.
"""
import importlib
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, existing, report, static_mesh

HALF, TALL = 250, 1150              # half the side of the deck, height of the block below it
GATE_HIGH = 330                     # beam that carries the ropes, above the deck
ROPES = 5200                        # top of the ropes above the deck
RAIL_X = 330                        # guide rails beside the weight, from its middle


def slabs(s, rng, half_x, half_y, top, bottom, step, gap):
    """Cast iron slabs on top of each other, none exactly like the next."""
    z = top
    while z - step > bottom:
        inset = rng.choice((0, 0, 0, 6, 14))
        s.box(rng.uniform(-3, 3), rng.uniform(-3, 3), z - (step - gap) / 2, 2 * (half_x - inset), 2 * (half_y - inset), step - gap, bevel=2.5)
        z -= step
    s.box(0, 0, (top + z) / 2, 2 * half_x - 60, 2 * half_y - 60, top - z - 2 * gap)             # core, seen through the gaps
    return z


def weight(seed, ropes=True):
    """Returns the mesh and its collision."""
    rng = random.Random(seed)
    s, hull = Shape(), Shape()
    s.box(0, 0, -9, 2 * HALF, 2 * HALF, 18, bevel=2)                                            # deck
    bottom = slabs(s, rng, HALF - 14, HALF - 14, -22, -TALL, 96, 7)
    hull.box(0, 0, -TALL / 2, 2 * HALF, 2 * HALF, TALL)
    for x in (-1, 1):
        for y in (-1, 1):                                                                       # straps that hold the slabs
            s.box(x * (HALF - 5), y * 150, (bottom - 4) / 2, 12, 44, -bottom + 4 - 20, bevel=1.5)
        s.box(x * (HALF - 13), 0, GATE_HIGH / 2, 26, 60, GATE_HIGH, bevel=2)                    # posts of the gate
        hull.box(x * (HALF - 13), 0, GATE_HIGH / 2, 26, 60, GATE_HIGH)
        for y in (-1, 1):
            s.box(x * (HALF - 13), y * 58, 60, 10, 10, 150, roll=y * 28)                        # braces
            for z in (38, 74, 110):                                                             # railing at the sides, open along Y
                s.box(x * (HALF - 8), y * 134, z, 5, 208, 5)
            s.box(x * (HALF - 8), y * 236, 55, 6, 6, 110)
            hull.box(x * (HALF - 8), y * 140, 55, 10, 220, 110)
        for z in (-120, bottom + 160):                                                          # guide shoes that hold on to the rails
            s.box(x * (HALF + 26), 0, z, 52, 70, 90, bevel=2)
            for y in (-24, 24):
                s.box(x * (HALF + 62), y, z, 40, 14, 60)
    s.box(0, 0, GATE_HIGH + 24, 2 * HALF, 70, 48, bevel=3)                                      # beam
    hull.box(0, 0, GATE_HIGH + 24, 2 * HALF, 70, 48)
    s.box(0, 0, GATE_HIGH + 66, 190, 100, 40, bevel=3)
    if ropes:
        for i in range(6):
            x, y = -75 + 30 * i, 18 if i % 2 else -18
            s.tube(x, y, GATE_HIGH + 100, 7, 60, 8)
            s.tube(x, y, (GATE_HIGH + 80 + ROPES) / 2, 3.2, ROPES - GATE_HIGH - 80, 6)
    return s, hull


def far_weight(seed):
    """A larger one for the background: 9 x 7 m, 24 m tall, origin at its top, ropes of 90 m."""
    rng = random.Random(seed)
    s = Shape()
    slabs(s, rng, 450, 350, 0, -2400, 190, 14)
    for x in (-1, 1):
        s.box(x * 455, 0, -1200, 24, 130, 2430)
        for z in (-200, -2200):
            s.box(x * 505, 0, z, 110, 120, 180)
    s.box(0, 0, 60, 760, 120, 120)
    for i in range(8):
        s.tube(-280 + 80 * i, 25 if i % 2 else -25, 4600, 6, 9000, 6)
    return s


def rail():
    """10 m of a guide rail with a ladder of cross bars, so that its movement past the weight can be judged. Starts at the origin, going up."""
    s = Shape()
    for y in (-46, 46):
        s.box(24, y, 500, 14, 14, 999)
    s.box(0, 0, 500, 12, 20, 999)                                                               # the rail itself points to -X
    s.box(12, 0, 500, 14, 6, 999)
    for i in range(10):
        s.box(24, 0, 50 + 100 * i, 10, 92, 10)
        if i % 2:
            s.box(25, 0, 100 * i, 6, 6, 126, roll=47)
    return s, Shape().box(14, 0, 500, 40, 110, 1000)


def wheel():
    """Pulley wheel of 8 m, standing upright, turning around X. With its bearings."""
    s = Shape()
    s.tube(0, 0, 0, 400, 26, 32, pitch=90)
    for x in (-34, 34):
        s.tube(x, 0, 0, 424, 12, 32, pitch=90)
    s.tube(0, 0, 0, 60, 260, 12, pitch=90)
    for i in range(6):
        s.box(0, 0, 0, 96, 40, 780, roll=30 * i)
    for x in (-1, 1):
        s.box(x * 120, 0, 30, 60, 170, 150, bevel=3)
        s.box(x * 120, 0, 300, 50, 110, 420)
    return s


def plate():
    """Behind the lever of the maglev line. Origin at the wall, in the middle of the lower edge."""
    s = Shape().box(0, 4.5, 97, 156, 9, 194, bevel=1)
    for x in (-72, 72):
        s.box(x, 6, 97, 10, 12, 194, bevel=1)
        for z in (14, 70, 124, 180):
            s.box(x, 12.5, z, 5, 3, 5)
    for z in (5, 189):
        s.box(0, 6, z, 134, 11.6, 10, bevel=1)
    return s.box(0, 6, 97, 56, 12, 150, bevel=1)


metal = existing('M_Metal')
meshes = {}
# build_kit_fine.py makes SM_Weight_Wheel, wheel() is its first version
for name, shape, options in (
        ('SM_Weight_A', weight(3), {'lods': False}), ('SM_Weight_B', weight(8), {'lods': False}),
        ('SM_Weight_Far', (far_weight(5), None), {'lods': False}),
        ('SM_Weight_Rail', rail(), {}), ('SM_Weight_Plate', (plate(), None), {'lods': False})):
    meshes[name] = static_mesh(name, shape[0], metal, shape[1], **options)
RESULT = report(meshes)
