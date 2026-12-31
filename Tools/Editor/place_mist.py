"""`mist`, place 17 of L_Strata: a platform as large as a house hangs from a girder and glides through the mist. See docs/spoilers/WORLD_PLAN.md.
Needs build_kit_dawn.py, build_kit_mist.py and build_kit_builders.py (paint), and the shared kits. Comes out of the roofs of `dawn` without a door, both share one horizon (Area_horizon in place_dawn.py).

The line (cm, own coordinates): along +X at y = 0, the platform stops at START (first dock), in the middle (third dock, y > 0) and at the outpost, 240 m away.
  First dock     the platform comes out of the mist as soon as somebody gets close. Stairs lead up to the girder for whoever doesn't want to wait
  The ride       240 m past pylons, and past a dock that stays dark. Nobody has to press anything: it leaves when somebody stands on it
  The outpost    around the building on its edge, up two stairs. Somebody waited here with a suitcase. Sphere_Outpost, Lever_Beacons, and the train
  The way back   the platform now also stops at the third dock. Or over the girder, with four gaps
  The layers     through the gate over three roofs, one of them deep in the mist, around a wall and over its top down to `stacks`
  A side way     from the second roof up a builders' hoist: a flat that is only drawn on the bare floor. Nobody has to go there
  The ropeway    loop L7, from the roof of `stacks` over all of this down to the last roof of `dawn`. The two ends are in place_stacks.py and place_dawn.py

How the platform knows what to do: it is a mover with three stops (start, end, rest_part) without a cycle, so it can never be missed. Triggers send it:
  someone at the first dock    -> start       on its deck there    -> end, once Lever_Beacons was used: the third dock
  someone at the outpost       -> end         on its deck there    -> only with the lever: the third dock
  someone at the third dock    -> only with the lever: the third dock
A dock calls twice, the second time after the deck has sent it away, or it would leave without a player who jumped off again at once.
"""
import importlib
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
import build_kit_dawn as roofs
import build_kit_mist as kit
import build_kit_builders as builders
import build_kit_cable as ropeway
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(roofs)
importlib.reload(kit)
importlib.reload(builders)
importlib.reload(ropeway)
from place_lib import ACT, CLIP, COLD, L, WARM

p = place_lib.Place('mist')
r = p.rng

# --- To tune ------------------------------------------------------------------------------------

START, WAY = 2720.0, 24000.0            # middle of the platform at the first dock, and its whole way
THIRD = 0.5                             # where on it the third dock is
SPEED, SOFT = 300.0, 55.0               # as fast as a walk. More than 5 s until it is at full speed
LEAVES, CALLS = 2.5, 3.3                # seconds on deck until it goes, and the second call of a dock (has to be later)
G = kit.GIRDER
HX, HY = kit.DECK[0] / 2, kit.DECK[1] / 2
MID = START + WAY * THIRD
WIDE = kit.PLATE[1] / 2                 # of the walkway on the girder, to each side
GIRDER_X = (1500.0, 28000.0)            # ten pieces
PYLONS = (0, 2, 4, 6, 8, 10)            # at these joints
GAPS = (92, 84, 82, 66, 48, 36, 34, 14)  # missing plates of its walkway, counted from the first dock. A gap is as wide as a plate, 265
BLOCKED = ((20020.0, 20520.0), (9420.0, 9920.0))        # winches that stand on the walkway, one goes around them
CATWALK = 16500.0                       # from the girder to the third dock

DOCK_1 = (0.0, 1514.0, -700.0, 860.0)
DOCK_2 = (27926.0, 29400.0, -900.0, 860.0)
RIM = (27926.0, 33360.0, -1560.0, 1500.0)               # the whole outpost at the height of the dock
HOUSE = (29400.0, 33000.0, -1300.0, 1500.0)             # the building on it, its roof at the height of the girder
LEVER = (32456.0, -1127.0)              # the front of the desk it sits in. It looks back at the player, who looks at the train
FACE = 125.0
PORTAL = (32036.0, -1225.0)             # the frame with the insulators beside it
DOCK_3 = (13300.0, 16900.0, 1020.0, 3800.0)
GATE = (14700.0, 2650.0)
ROOF_A = (12600.0, 19000.0, 3800.0, 6800.0)
ROOF_B = (19280.0, 22600.0, 4200.0, 7600.0)
ROOF_C = (19800.0, 24500.0, 8400.0, 10400.0)            # 5 m lower, in the thick mist
HOLE = (20060.0, 21006.0, 5300.0, 5770.0)               # where its floor isn't laid yet
LOW, HIGH = -500.0, 500.0
LAST_RIM = (24500.0, 28120.0, 8800.0, 13000.0)          # around the last wall, as low as roof C
LAST = (24500.0, 27800.0, 9000.0, 13000.0)              # its top is HIGH
EXIT_X, EXIT_Y = 26000.0, 13000.0

# The train stands on its viaduct beside the outpost and leaves into the depth, right of the shaft
TRAIN_YAW = -93.0
NOSE = (42270.0, -33000.0, 300.0)
TRAIN_SPEED, TRAIN_PUSH = 8000.0, 170.0                 # 1.7 m/s2: 340 m after 20 s, 1.3 km after 40 s
LAMPS_WAIT = 15.0                       # until the way back lights up. By then the train is under way, and one hears them behind oneself
TRAIN_WAITS = 6.0                       # seconds after the lever: first the line that is there already wakes up, as far as the drum on its last wagon

# What the plain boxes are made of where it isn't the pale panel of this stratum, see paint() in build_kit_builders.py
PAINT = (('Roof_A/Tar', 'M_Mist_Tar', 'SM_Block'), ('Roof_A/Glass', 'M_Mist_Glass', 'SM_Block'), ('Roof_A/Pane', 'M_Mist_Pane', 'SM_Block'), ('Roof_B/Raw', 'M_Builders_Raw_Box', 'SM_Block'),
         ('Roof_B/Glass', 'M_Mist_Glass', 'SM_Block'), ('Roof_B/Pane', 'M_Mist_Pane', 'SM_Block'), ('Roof_B/Bare', 'M_Builders_Raw_Box', 'SM_Block'), ('Dock_3/Stone', 'M_Mist_Brick', 'SM_Bar'),
         *((f'{group}/Wood', 'M_Wood', mesh) for group in ('Dock_3', 'Roof_A', 'Roof_B', 'Flat', 'Last') for mesh in ('SM_Block', 'SM_Bar')))          # thin ones become steel, see steel() in map_lib.py

# The air is that of `dawn`, a little paler, and the sea of mist lies higher: near the docks everything 100 m away is a silhouette, up on the girder and on the outpost
# one sees far. See OPEN_AIR in place_dawn.py: colors and light have to fit, the horizon is the same
# Thicker upwards, see OPEN_AIR in place_dawn.py
AIR = dict(fog_density=0.0050, fog_height_falloff=-0.0350, fog_color=(0.070, 0.085, 0.101), fog_glow=(0.214, 0.172, 0.125),
           second_fog_density=0.085, second_fog_height_falloff=1.3, second_fog_height_offset=0.0,
           ambient_intensity=0.15, ambient_color=(200, 214, 228), sun_intensity=0.9, sun_color=(255, 240, 220), sun_pitch=-roofs.GLOW_PITCH, sun_yaw=roofs.GLOW_YAW + 180, exposure=1.6)


def wall(group, x0, x1, y0, y1, z0, z1, collide=True):
    p.block(group, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, collide)


def rows(a, b, step):
    """Even pieces between a and b"""
    n = max(1, round((b - a) / step))
    return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]


def deck(group, box, z, thick=100, plate=1000.0, uneven=1.0):
    for i, (a, b) in enumerate(rows(box[0], box[1], plate)):
        for j, (c, d) in enumerate(rows(box[2], box[3], plate * 1.15)):
            wall(group, a, b, c, d, z - thick - 0.4 * ((i + j) % 2), z - uneven * r.choice((0.0, 0.6, 1.1)))


COUNT = [0]


def mass(group, box, z, sides, deep=14000.0, hole=None):
    """A roof with a kerb and fronts that go down into the mist. `sides`: where one can see it from. The body behind the fronts is hollow for whoever is inside of it.
    `hole`: x from, to, y from, to, where its floor is missing."""
    x0, x1, y0, y1 = box
    if hole:
        a, b, c, d = hole
        for part in ((x0, a, y0, y1), (b, x1, y0, y1), (a, b, y0, c), (a, b, d, y1)):
            deck(group, part, z)
    else:
        deck(group, box, z)
    ends = {'-x': (x0, y0, y1, 180), '+x': (x1, y0, y1, 0), '-y': (y0, x0, x1, -90), '+y': (y1, x0, x1, 90)}
    for side in sides:
        plane, a, b, yaw = ends[side]
        out = 1 if side[0] == '+' else -1
        for c, d in rows(a, b, 3000):
            COUNT[0] += 1
            x, y = (plane - 60 * out, (c + d) / 2) if side[1] == 'x' else ((c + d) / 2, plane - 60 * out)
            for part in ('A', 'A_Lamps', 'Low') if COUNT[0] % 2 == 0 else ('B', 'B_Lamps', 'Low'):
                p.add(f'{group}/Fronts', f'SM_Dawn_Face_{part}', x, y, z - 101, yaw=yaw, scale=(1, (d - c) / 3000, 1))
    for i, (low, high) in enumerate(rows(z - deep, z - 400, 1000)):         # pieces, for the mist
        wall(f'{group}/Body', x0 + 170 + 9 * (i % 2), x1 - 170 - 9 * (i % 2), y0 + 170 + 9 * (i % 2), y1 - 170 - 9 * (i % 2), low, high, False)


def kerb(group, x0, y0, x1, y1, z, high=16):
    """The low edge of a roof. Along X or Y"""
    if abs(x1 - x0) > abs(y1 - y0):
        for i, (a, b) in enumerate(rows(x0, x1, 820)):
            wall(f'{group}/Edge', a, b - 4, y0 - 20, y0 + 20, z - 60, z + high + 1.5 * (i % 2))
    else:
        for i, (a, b) in enumerate(rows(y0, y1, 820)):
            wall(f'{group}/Edge', x0 - 20, x0 + 20, a, b - 4, z - 60, z + high + 1.5 * (i % 2))


def stairs(group, x, y, z, yaw, posts=True):
    """5 m up from here along `yaw`, and what carries them"""
    p.add(f'{group}/Stairs', 'SM_Stair', x, y, z - 0.5, yaw=yaw, collide=True)
    if posts:
        c, s = round(math.cos(math.radians(yaw))), round(math.sin(math.radians(yaw)))
        for way in (290, 610):
            for side in (-1, 1):
                a, b = x + way * c - side * 120 * s, y + way * s + side * 120 * c
                wall(f'{group}/Stairs', a - 11, a + 11, b - 11, b + 11, z, z + way * 0.625 - 24)


def ribs(group, side, plane, a, b, z0, z1, step=330.0, wide=70.0, out=22.0):
    """Structure on a wall that is close to the way: ribs up and down, plates between them that are not all alike"""
    for i, (c, d) in enumerate(rows(a, b, step)):
        s = 1 if side[0] == '+' else -1
        lie = lambda u0, u1, o, z2, z3: wall(f'{group}/Ribs', *((plane - 6 * s, plane + o * s, u0, u1) if side[1] == 'x' else (u0, u1, plane - 6 * s, plane + o * s)), z2, z3, False)
        lie(c - wide / 2, c + wide / 2, out, z0, z1)
        if i % 4 != 2:
            lie(c + wide / 2 + 14, d - wide / 2 - 14, out * 0.35 + 2 * (i % 3), z0 + 30 + 60 * (i % 3), z0 + (z1 - z0) * (0.42, 0.55, 0.36)[i % 3])
            lie(c + wide / 2 + 14, d - wide / 2 - 14, out * 0.3 + 2 * ((i + 1) % 3), z0 + (z1 - z0) * (0.46, 0.6, 0.4)[i % 3], z1 - 30 - 50 * (i % 2))


# --- The first dock ---------------------------------------------------------------------------------

D = 'Dock_1'
x0, x1, y0, y1 = DOCK_1
deck(D, DOCK_1, 0)
deck(D, (0, 700, y1, 1190), 0)                  # below the upper stairs
for y in (y0, y1):
    p.rail(f'{D}/Rail', 14, y - math.copysign(12, y), x1 - 8, y - math.copysign(12, y), 0)
for a, b in ((y0 + 12, -kit.DOOR - 20), (kit.DOOR + 20, y1 - 12)):
    p.rail(f'{D}/Rail', x1 - 10, a, x1 - 10, b, 0)
kerb(D, 0, y0 + 2, x1, y0 + 2, -1, 8)
for x in (420, 1240):                           # it stands on two walls that go down into the mist
    for i, (low, high) in enumerate(rows(-14500, -100, 1000)):
        wall(f'{D}/Legs', x - 60 - 4 * (i % 2), x + 60 + 4 * (i % 2), y0 + 90 - 4 * (i % 2), y1 - 90 + 4 * (i % 2), low, high, False)
for y in (-500, 0, 560):
    wall(f'{D}/Beams', 0, x1 - 6, y - 40, y + 40, -190, -99, False)
wall(f'{D}/Beams', x1 - 60, x1 - 4, y0, y1, -150, -99, False)
stairs(D, 1050, 560, 0, 180)                    # up to the girder: to -X, then back
wall(f'{D}/Stairs', 6, 250, 405, 1125, G / 2 - 30, G / 2)
stairs(D, 250, 970, G / 2, 0, False)
for x, y, z in ((30, 430, G / 2), (30, 1100, G / 2), (226, 1100, G / 2), (540, 850, 680), (540, 1090, 680), (860, 850, 880), (860, 1090, 880)):
    wall(f'{D}/Stairs', x - 12, x + 12, y - 12, y + 12, 0, z - 28)
p.rail(f'{D}/Rail', 18, 418, 18, 1112, G / 2)
p.rail(f'{D}/Rail', 18, 1112, 250, 1112, G / 2)
wall(f'{D}/Catwalk', 1050, 1290, -100, 1125, G - 30, G)
p.rail(f'{D}/Rail', 1062, -88, 1062, 812, G)
p.rail(f'{D}/Rail', 1062, 1113, 1278, 1113, G)
p.rail(f'{D}/Rail', 1278, 100, 1278, 1113, G)
p.rail(f'{D}/Rail', 1062, -88, 1278, -88, G)
for x, y in ((1074, 330), (1266, 330), (1074, 790), (1266, 1080)):          # not on the line: one looks along it from the dock
    wall(f'{D}/Catwalk', x - 12, x + 12, y - 12, y + 12, 0, G - 28)
for y in (330, 790):
    wall(f'{D}/Catwalk', 1062, 1278, y - 10, y + 10, G - 60, G - 29, False)
for x in (1062, 1278):
    wall(f'{D}/Catwalk', x - 7, x + 7, -96, 1080, G - 62, G - 29.5, False)
wall(f'{D}/Catwalk', 1290, GIRDER_X[0], -WIDE, WIDE, G - 30, G)
for side in (-1, 1):
    p.rail(f'{D}/Rail', 1284, side * (WIDE + 6), GIRDER_X[0], side * (WIDE + 6), G)
wall(f'{D}/Cabin', 470, 860, -690, -560, 0, 262)
wall(f'{D}/Cabin', 456, 874, -694, -530, 262, 280)
wall(f'{D}/Cabin', 462, 868, -692, -552, 0, 18)
p.sphere('Sphere_Mist', 640, -560, 0, 90, 2, touch=420)
for x, y, s in ((300, -560, 1.0), (240, -440, 0.7)):
    p.add(D, 'SM_Dawn_Vent', x, y, 0, yaw=r.uniform(0, 360), scale=(s, s, s), collide=True)

# --- The line ----------------------------------------------------------------------------------------

for i in range(10):
    p.add('Line/Girder', 'SM_Mist_Girder', GIRDER_X[0] + kit.PIECE * i, 0, G)
for i in PYLONS:
    x = GIRDER_X[0] + kit.PIECE * i
    p.add('Line/Pylons', 'SM_Mist_Pylon', x, 0, 0, collide=True)
    p.add('Line/Pylons', 'SM_Mist_Pylon_Metal', x, 0, 0)
plates = [GIRDER_X[0] + kit.PLATE[0] * i for i in range(100)]
for i, x in enumerate(plates):
    if i in GAPS:
        for k in range(4):                      # so everything after it stays as it was
            r.random()
        for end, yaw in ((x, 0), (x + kit.PLATE[0], 180)):          # what is left of it hangs on the edge of its neighbours
            if i + (1 if yaw else -1) not in GAPS:
                p.add('Line/Broken', 'SM_Mist_Torn', end, 0, G - 0.9, yaw=yaw, scale=(1, 1 if i % 4 else -1, 1))
        continue
    p.add('Line/Plates', 'SM_Mist_Plate', x + kit.PLATE[0] / 2, 0, G - r.choice((0, 0.4, 0.9)), collide=True)
# On the lonely one between two gaps lies a second one that nobody screwed down. It hangs over the second gap, so the jump from it is short, and when one is off it falls. Without it both gaps are as
# wide as all the others
p.loose('Mist_Plate_Loose', plates[83] + 22, 4, G + 6, 180, 22, width=150, askew=-6, lean=0.6, tremble=0.6)
for i, x in enumerate(plates):                  # railings: on both sides close to the docks, further out only what is left of them
    end = x + kit.PLATE[0]
    if i in GAPS or any(a - 420 < end and x < b + 420 for a, b in BLOCKED):
        continue
    for side in (-1, 1):
        if side > 0 and abs(x + 132 - CATWALK) < 250:
            continue
        near = i < 6 or i > 94 or abs(x - CATWALK) < 700
        if near or (i // 7 + (side > 0)) % 2 and r.random() < 0.86:
            p.rail('Line/Rail', x + 4, side * (WIDE + 6), end - 4, side * (WIDE + 6), G)
for a, b in BLOCKED:                            # a winch on the walkway, and a balcony around it on the side of the horizon
    wall('Line/Winch', a, b, -92, 150, G + 1, G + 190)
    wall('Line/Winch', a - 14, b + 14, -98, 160, G + 190, G + 204)
    wall('Line/Winch', a + 60, a + 210, -40, 100, G + 204, G + 262, False)
    p.add('Line/Winch', 'SM_Pipe', b - 130, 150, G + 236, yaw=0, roll=90, scale=(0.42, 0.42, 0.24))
    for y in (-90, 146):
        wall('Line/Winch', b - 160, b - 100, y - 8, y + 8, G + 200, G + 300, False)
    wall('Line/Balcony', a - 330, b + 330, -262, -WIDE - 1, G - 14, G - 0.5)
    for x in range(int(a) - 300, int(b) + 330, 220):
        wall('Line/Balcony', x - 8, x + 8, -262, -150, G - 34, G - 13, False)
        p.turned('Line/Balcony', x, -214, G - 60, 118, 10, 10, 90, 46, collide=False)
    p.rail('Line/Rail', a - 324, -254, b + 324, -254, G)
    for x in (a - 324, b + 324):
        p.rail('Line/Rail', x, -254, x, -WIDE - 8, G)

# The platform. Everything on it hangs on the mover
SOUND = dict(loop_sound='Weight_Loop', start_sound='Weight_Start', stop_sound='Weight_Stop', sound_radius=9000.0)
ferry = p.mover('Mist_Platform', 'SM_Mist_Platform', START, 0, 0, (WAY, 0, 0), SPEED, sounds=None, acceleration=SOFT, rest_part=THIRD, loop_volume=0.8, **SOUND)
p.attach(p.single('Mist_Load', 'SM_Mist_Load', START, 0, 0, only_seen=False, folder='Line'), ferry)
p.attach(p.single('Mist_Cargo', 'SM_Mist_Cargo', START, 0, 0, only_seen=False, folder='Line'), ferry)
for name in ('Cargo_Clay', 'Deck_Marks'):
    p.attach(p.single(f'Mist_{name}', f'SM_Mist_{name}', START, 0, 0, folder='Line'), ferry)
for name in ('Drum', 'Drum_Cable'):
    p.attach(p.single(f'Mist_Cargo_{name}', f'SM_Mist_{name}', START + 960, 400, 0, 62, only_seen=False, folder='Line'), ferry)
for i, (x, y, z) in enumerate(((-kit.FRAME, -300, G - 398), (kit.FRAME, 260, G - 398))):
    p.attach(p.single(f'Mist_Strip_{i}', 'SM_LightStrip_Warm', START + x, y, z, 0, scale=(1, 0.55, 0.7), folder='Line'), ferry)
    p.attach(p.lamp(f'Mist_Platform_Light_{i}', START + x, y, z - 40, 22, 1500, strip=0), ferry)

# --- The outpost ---------------------------------------------------------------------------------------

O = 'Outpost'
mass(O, RIM, 0, ('-y', '+x', '-x'))
x0, x1, y0, y1 = HOUSE
NICHE = (30700.0, 31460.0, -940.0, 262.0)       # x from, to, its back wall, height
wall(f'{O}/House', x0, NICHE[0], y0, y1, 0, G - 100)
wall(f'{O}/House', NICHE[1], x1, y0, y1, 0, G - 100)
wall(f'{O}/House', NICHE[0], NICHE[1], NICHE[2], y1, 0, G - 100)
wall(f'{O}/House', NICHE[0], NICHE[1], y0, NICHE[2], NICHE[3], G - 100)
deck(f'{O}/Roof', HOUSE, G, uneven=0.0)
ribs(O, '-y', y0, x0 + 60, NICHE[0] - 80, 0, G - 110)
ribs(O, '-y', y0, NICHE[1] + 80, x1 - 40, 0, G - 110)
ribs(O, '+x', x1, y0 + 60, -330, 0, G - 110)
ribs(O, '-x', x0, y0 + 60, -260, 0, G - 330)
ribs(O, '-x', x0, 260, y1 - 60, 0, G - 330)
for a, b, z in ((x0 - 26, x1 + 26, G - 108), (x0 - 18, x1 + 18, 470)):          # ledges around it
    wall(f'{O}/House', a, b, y0 - 26, y0 + 10, z - 34, z, False)
    wall(f'{O}/House', x1 - 10, x1 + 26, y0 - 26, -330, z - 34.5, z - 0.5, False)
    wall(f'{O}/House', x0 - 26, x0 + 10, y0 - 26, y1, z - 34.5, z - 0.5, False)
for k, (y, z, thick) in enumerate(((y0 - 40, 690, 0.32), (y0 - 34, 640, 0.18), (y0 - 34, 605, 0.14))):
    p.add(f'{O}/Pipes', 'SM_Pipe', x0 + 40, y, z, pitch=-90, scale=(thick, thick, 3.5))
p.rail(f'{O}/Rail', DOCK_2[0] + 1300, RIM[2] + 14, x1 - 700, RIM[2] + 14, 0)            # one piece of it is gone
p.rail(f'{O}/Rail', x1 - 300, RIM[2] + 14, RIM[1] - 14, RIM[2] + 14, 0)
p.rail(f'{O}/Rail', RIM[1] - 14, RIM[2] + 14, RIM[1] - 14, 1100, 0)
p.rail(f'{O}/Rail', RIM[0] + 12, -kit.DOOR - 20, RIM[0] + 12, RIM[2] + 14, 0)
p.rail(f'{O}/Rail', RIM[0] + 12, kit.DOOR + 20, RIM[0] + 12, 840, 0)
p.rail(f'{O}/Rail', RIM[0] + 12, 840, x0, 840, 0)
p.rail(f'{O}/Rail', RIM[0] + 12, RIM[2] + 14, RIM[0] + 900, RIM[2] + 14, 0)
kerb(O, RIM[0], RIM[2] + 4, RIM[1], RIM[2] + 4, 0)
kerb(O, RIM[1] - 4, RIM[2], RIM[1] - 4, RIM[3], 0)
S = 33180.0                                     # two stairs up behind the house
stairs(O, S, -1100, 0, 90)
wall(f'{O}/Stairs', x1, S + 165, -300, -60, G / 2 - 30, G / 2)
stairs(O, S, -60, G / 2, 90, False)
for y, z in ((-280, G / 2), (-80, G / 2), (300, 720), (560, 880)):
    wall(f'{O}/Stairs', S + 130, S + 154, y - 12, y + 12, 0, z - 28)
wall(f'{O}/Stairs', x1, S + 165, 740, 1100, G - 40, G)
wall(f'{O}/Stairs', S + 120, S + 165, 1060, 1100, 0, G - 40)
wall(f'{O}/Stairs', S + 120, S + 165, 745, 780, 0, G - 40)
p.rail(f'{O}/Rail', S + 153, -300, S + 153, -60, G / 2)
p.rail(f'{O}/Rail', S + 153, 745, S + 153, 1088, G)
p.rail(f'{O}/Rail', x1, 1088, S + 153, 1088, G)
p.rail(f'{O}/Rail', x1 - 12, y0 + 12, x1 - 12, 735, G)
p.rail(f'{O}/Rail', x0 + 12, y0 + 12, x1 - 12, y0 + 12, G)
p.rail(f'{O}/Rail', x0 + 12, y0 + 12, x0 + 12, -WIDE - 20, G)
p.rail(f'{O}/Rail', x0 + 12, WIDE + 20, x0 + 12, y1 - 12, G)
p.rail(f'{O}/Rail', x0 + 12, y1 - 12, x1 - 12, y1 - 12, G)
p.rail(f'{O}/Rail', x1 - 12, 1110, x1 - 12, y1 - 12, G)
for i, (a, b) in enumerate(rows(GIRDER_X[1], x0, kit.PLATE[0])):                # from the girder to the roof
    p.add('Line/Plates', 'SM_Mist_Plate', (a + b) / 2, 0, G - 0.5 * (i % 2), scale=((b - a) / kit.PLATE[0], 1, 1), collide=True)
    for side in (-1, 1):
        p.rail('Line/Rail', a + 4, side * (WIDE + 6), b - 4, side * (WIDE + 6), G)
for side in (-1, 1):
    wall('Line/End', GIRDER_X[1] - 10, x0 + 20, side * 74 - 9, side * 74 + 9, G - 44, G - 11, False)
# The niche: a bench. Somebody waited here for a train, and went without their things
a, b, back, high = NICHE
wall(f'{O}/Niche', a + 120, b - 200, back - 66, back - 20, 38, 46)
for x in (a + 160, (a + b) / 2 - 40, b - 240):
    wall(f'{O}/Niche', x - 14, x + 14, back - 60, back - 24, 0, 38)
wall(f'{O}/Niche', a - 10, b + 10, y0 - 40, y0 + 6, high, high + 34, False)
p.single('Mist_Suitcase', 'SM_Mist_Suitcase', b - 130, back - 50, -1.2, 12, only_seen=False, folder='Things')
p.single('Mist_Umbrella', 'SM_Mist_Umbrella', b - 141, back - 70, 0, 102, folder='Things')
for name in ('Board', 'Board_Frame', 'Board_Line'):      # where the train goes, above the bench
    p.add(f'{O}/Waiting', f'SM_Mist_{name}', b - 232, back, 154)
# On the roof: a small house with the sphere, the lever at the corner that looks at the train
HUT = (31650.0, -250.0)
wall(f'{O}/Hut', HUT[0] - 280, HUT[0] + 40, HUT[1] - 170, HUT[1] + 170, G, G + 262)
wall(f'{O}/Hut', HUT[0] - 300, HUT[0] + 70, HUT[1] - 192, HUT[1] + 192, G + 262, G + 280)
wall(f'{O}/Hut', HUT[0] - 288, HUT[0] + 48, HUT[1] - 178, HUT[1] + 178, G, G + 18)
p.sphere('Sphere_Outpost', HUT[0] + 40, HUT[1], G, 0, -50, later=[(L('Lever_Beacons'), 180)], touch=520)
p.add(f'{O}/Things', 'SM_Dawn_Mast', 30150, 900, G, yaw=20, collide=True)
p.add(f'{O}/Things', 'SM_Dawn_Mast_Lamps', 30150, 900, G, yaw=20)
for x, y, s in ((30300, -700, 1.1), (30480, -820, 0.8), (32650, 1220, 1.0)):
    p.add(f'{O}/Things', 'SM_Dawn_Vent', x, y, G, yaw=r.uniform(0, 360), scale=(s, s, s), collide=True)
wall(f'{O}/Things', 30900, 32300, 700, 1300, G, G + 120)
wall(f'{O}/Things', 30880, 32320, 680, 1320, G + 100, G + 118)
ribs(O, '-y', 700, 30960, 32240, G, G + 98, step=320)
lx, ly = LEVER                                  # the desk, its roof and the frame with the insulators. The cables come from the roof of the small house, over the head of the player, and show where to go


def at_desk(x, y, z=0.0):
    """A place seen from the front of the desk, +X points to who stands there"""
    c, s = math.cos(math.radians(FACE)), math.sin(math.radians(FACE))
    return LEVER[0] + x * c - y * s, LEVER[1] + x * s + y * c, G + z


for name, solid in (('Desk', True), ('Desk_Dials', False), ('Desk_Hands', False), ('Desk_Roof', True), ('Desk_Boards', False)):
    p.add(f'{O}/Desk', f'SM_Mist_{name}', *at_desk(0, 0), yaw=FACE, collide=solid)
p.add(f'{O}/Desk', 'SM_Mist_Portal', *PORTAL, G, collide=True)
p.add(f'{O}/Desk', 'SM_Mist_Dive', *PORTAL, G)
hx, hy, hz = PORTAL[0] - kit.OVERHEAD[0], PORTAL[1] - kit.OVERHEAD[1], G + kit.PORTAL + 5.5 - kit.OVERHEAD[2]
wall(f'{O}/Hut', hx - 126, hx + 126, hy - 13, hy + 13, G + 279, hz, False)
for i in (-1, 0, 1):
    for x, y, z in ((hx, hy, hz), (*PORTAL, G + kit.PORTAL + 5.5)):
        for part in ('Insulator', 'Insulator_Iron'):
            p.add(f'{O}/Desk', f'SM_Mist_{part}', x + kit.GLAZED * i, y, z)
    p.add(f'{O}/Desk', 'SM_Mist_Overhead', hx + kit.GLAZED * i, hy, hz + kit.CLAMP)

# --- The train and its lamps --------------------------------------------------------------------------------

t = math.radians(TRAIN_YAW)
AHEAD = math.cos(t), math.sin(t)                # the way it goes
ACROSS = -math.sin(t), math.cos(t)


def track(along, side=0.0, up=0.0):
    """A place on its line, `along` from its nose"""
    return NOSE[0] + along * AHEAD[0] + side * ACROSS[0], NOSE[1] + along * AHEAD[1] + side * ACROSS[1], NOSE[2] + up


for i in range(-5, 23):
    p.add('Far/Viaduct', 'SM_Mist_Viaduct', *track(kit.SPAN * i), yaw=TRAIN_YAW)
train = p.leaver('Mist_Train', 'SM_Mist_Train', *track(0), TRAIN_YAW, (AHEAD[0] * 520000, AHEAD[1] * 520000, 0), TRAIN_SPEED, TRAIN_PUSH, powered=False,
                 start_sound='Train_Leave', loop_sound='Maglev_Loop', loop_volume=4.0, loop_radius=170000.0)
NEAR = [(GIRDER_X[0] + 660 + 1325 * i, 128, G) for i in range(20)]
for i, (x, y, z) in enumerate(NEAR):
    p.add('Line/Beacons', 'SM_Mist_Beacon', x, y, z - 8, yaw=0)
# From the outpost towards the docks: they begin right behind the player and run away along the way back
p.light_row('Mist_Beacons', [(x, y, z + 254, 0) for x, y, z in reversed(NEAR)], fix=None, length=44, high=1.0, dead=False, interval=0.34, thud=True,
            max_lights=4, light_intensity=9.0, light_radius=900.0, cold=True)
# What the train is for (docs/spoilers/REASON.md): it lays the new line. A drum as high as a house stands on its last wagon, behind it the line hangs from mast to mast, and in front of it the masts are empty
line = p.spawn(unreal.StratumLaidLine, 'Mist_Line', f'{p.tag}/Mechanisms', *track(0), TRAIN_YAW)
p.put(line, drum=unreal.Vector(kit.REEL, 0, kit.REEL_Z), drum_radius=kit.WOUND, first_mast=unreal.Vector(-19.5 * kit.LINE_SPAN, -430, 0), spacing=kit.LINE_SPAN, num_masts=62, broken_every=0)      # the first ones stand 190 m beside `chain`, in front of the hall of the planet
for part, name in (('masts', 'Line_Mast'), ('spans', 'Line'), ('lamps', 'Line_Lamp'), ('drum_mesh', 'Reel'), ('loose_part', 'Line_Loose')):
    line.get_editor_property(part).set_static_mesh(p.mesh(f'SM_Mist_{name}'))
p.link(line, train=L('Mist_Train'))
p.light_row('Mist_Dock_Lamps', [(GATE[0] - 210, 2594, 330, -90), (GATE[0] + 210, 2594, 330, -90), (MID - 330, DOCK_3[2] + 40, 262, 90)], fix=None, length=130, dead=False, housed=True, interval=0.5,
            max_lights=2, light_intensity=16.0, light_radius=1300.0)
for u in (-40, 40):                             # the third one stands on two posts at the edge of the dock
    p.block('Dock_3/Rail', MID - 330 + u - 4, MID - 330 + u + 4, DOCK_3[2] + 30, DOCK_3[2] + 38, -1, 290, False)
row = p.light_row('Mist_Desk_Row', [(*at_desk(x - 8, y, z), FACE) for x, y, z in kit.BULBS], fix=None, length=396, high=0.94, dead=False)          # on the desk the same lamps come on, one by one
p.put(row, lamp_mesh=p.mesh('SM_Mist_Desk_Bulb'), interval=0.34, thud=False, power_sound='None', max_lights=0)
p.lever('Lever_Beacons', lx, ly, G + 125, FACE,
        [(L('Mist_Line'), ACT.POWER_ON, 0.6), (L('Mist_Beacons'), ACT.POWER_ON, LAMPS_WAIT), (L('Mist_Desk_Row'), ACT.POWER_ON, LAMPS_WAIT), (L('Mist_Train'), ACT.POWER_ON, TRAIN_WAITS), (L('Mist_Dock_Lamps'), ACT.POWER_ON, 3.0),
         (L('Mist_Gangway'), ACT.MOVE_TO_END, 3.5), (L('Mist_Gate'), ACT.MOVE_TO_END, 4.0),
         (L('Horizon_Load'), ACT.MOVE_TO_END, 8.0)])           # of place_dawn.py: right of where the train goes, 2.8 km away, the next piece of the horizon comes down

# --- The third dock -------------------------------------------------------------------------------------------

D = 'Dock_3'
x0, x1, y0, y1 = DOCK_3
mass(D, DOCK_3, 0, ('-y', '-x', '+x'))
kerb(D, x0, y0 + 2, MID - 190, y0 + 2, 0)
kerb(D, MID + 190, y0 + 2, x1, y0 + 2, 0)
p.rail(f'{D}/Rail', x0 + 12, y0 + 12, MID - 200, y0 + 12, 0)
p.rail(f'{D}/Rail', MID + 200, y0 + 12, x1 - 12, y0 + 12, 0)
p.rail(f'{D}/Rail', x0 + 12, y0 + 12, x0 + 12, 2590, 0)
p.rail(f'{D}/Rail', x1 - 12, y0 + 12, x1 - 12, 2590, 0)
p.mover('Mist_Gangway', 'SM_Mist_Gangway', MID, y0 + 24, 1, (0, -(y0 + 24 - HY - 5), 0), 60, sounds=None, acceleration=30.0, loop_sound='Door_Loop', start_sound='None', stop_sound='Door_Stop',
        sound_radius=2500.0)
gx, gy = GATE                                   # the gatehouse, as wide as the dock
for a, b in ((x0, gx - 170), (gx + 170, x1)):
    wall(f'{D}/Gate', a, b, 2600, y1, 0, 540)
    ribs(D, '-y', 2600, a + 60, b - 60, 0, 520)
wall(f'{D}/Gate', gx - 170, gx + 170, 2700, y1, 300, 540)
wall(f'{D}/Gate', gx - 170, gx - 120, 2600, 2700, 0, 540)
wall(f'{D}/Gate', gx + 120, gx + 170, 2600, 2700, 0, 540)
wall(f'{D}/Gate', gx - 120, gx + 120, 2600, 2700, 260, 540)
wall(f'{D}/Gate', x0 - 20, x1 + 20, 2570, y1 + 20, 540, 562)
wall(f'{D}/Gate', gx - 200, gx + 200, 2560, 2610, 268, 300, False)
for i in range(3):                              # inside: frames, and a bundle of pipes above
    for side in (-1, 1):
        wall(f'{D}/Gate', gx + side * 150, gx + side * 172, 2840 + 330 * i, 2890 + 330 * i, 0, 300, False)
for k, (x, thick) in enumerate(((-110, 0.2), (-72, 0.13), (-44, 0.13))):
    p.add(f'{D}/Pipes', 'SM_Pipe', gx + x, 2700, 270 + 6 * k, pitch=-90, yaw=90, scale=(thick, thick, 1.1))
p.door('Mist_Gate', gx, gy, 0, 90, opens='control')
wall(f'{D}/Catwalk', CATWALK - 100, CATWALK + 100, WIDE + 4, 1080, G - 24, G - 1)
for x in (CATWALK - 90, CATWALK + 90):
    wall(f'{D}/Catwalk', x - 8, x + 8, 160, 1080, G - 60, G - 23, False)
    p.rail(f'{D}/Rail', x, WIDE + 8, x, 1076, G)
wall(f'{D}/Stairs', 16350, 16650, 1080, 1400, G - 30, G)
stairs(D, 15550, 1230, G / 2, 0, False)
wall(f'{D}/Stairs', 15300, 15550, 1075, 1705, G / 2 - 30, G / 2)
stairs(D, 16350, 1550, 0, 180)
for x, y, z in ((16366, 1096, G), (16634, 1096, G), (16634, 1384, G), (15316, 1091, G / 2), (15316, 1689, G / 2), (15534, 1091, G / 2), (15800, 1110, 630), (16100, 1110, 820)):
    wall(f'{D}/Stairs', x - 13, x + 13, y - 13, y + 13, 0, z - 28)
p.rail(f'{D}/Rail', 16638, 1092, 16638, 1388, G)
p.rail(f'{D}/Rail', 16350, 1388, 16638, 1388, G)
p.rail(f'{D}/Rail', 15312, 1087, 15312, 1693, G / 2)
p.rail(f'{D}/Rail', 15312, 1693, 15550, 1693, G / 2)
p.rail(f'{D}/Rail', 15312, 1087, 15550, 1087, G / 2)

# --- The layers -------------------------------------------------------------------------------------------------

D = 'Roof_A'
mass(D, ROOF_A, 0, ('-x', '+x', '+y'))
x0, x1, y0, y1 = ROOF_A
for a, b in ((x0, DOCK_3[0] - 20), (DOCK_3[1] + 20, x1)):
    kerb(D, a, y0 + 4, b, y0 + 4, 0)
kerb(D, x1 - 4, y0, x1 - 4, 4600, 0)
kerb(D, x1 - 4, 5900, x1 - 4, y1, 0)
kerb(D, x0, y1 - 4, x1, y1 - 4, 0)
p.rail(f'{D}/Rail', x1 - 14, y0 + 20, x1 - 14, 4560, 0)
p.add(f'{D}/Things', 'SM_Dawn_House', 16900, 5900, 0, yaw=180, collide=True)
p.add(f'{D}/Things', 'SM_Dawn_House_Lamps', 16900, 5900, 0, yaw=180)
p.add(f'{D}/Things', 'SM_Dawn_Mast', 13300, 6100, 0, yaw=70, collide=True)
p.add(f'{D}/Things', 'SM_Dawn_Mast_Lamps', 13300, 6100, 0, yaw=70)
wall(f'{D}/Things', 15500, 16300, 4050, 4900, 0, 170)           # upper floors begin here
wall(f'{D}/Things', 15480, 16320, 4030, 4920, 150, 168)
wall(f'{D}/Things', 12900, 14100, 4300, 5300, 0, 330)
wall(f'{D}/Things', 12880, 14120, 4280, 5320, 300, 326)
for i in range(4):                                              # skylights
    wall(f'{D}/Things', 14700 + 420 * i, 15010 + 420 * i, 6000, 6560, 0, 74)
wall(f'{D}/Things', 17650, 17770, 3900, 6700, 26, 116)          # a duct across the way, a step lies over it
for y in range(4000, 6700, 440):
    wall(f'{D}/Things', 17630, 17790, y, y + 24, 0, 122, False)
for i, (a, b, z) in enumerate(((17340, 17440, 34), (17440, 17540, 68), (17540, 17650, 102), (17650, 17770, 124), (17770, 17880, 102), (17880, 17980, 68), (17980, 18080, 34))):
    wall(f'{D}/Step', a, b, 5090, 5290, z - 34 if i != 3 else 116, z)
for x, y, s in ((18400, 4300, 1.0), (18560, 4420, 0.8), (18330, 6350, 1.1)):
    p.add(f'{D}/Things', 'SM_Dawn_Vent', x, y, 0, yaw=r.uniform(0, 360), scale=(s, s, s), collide=True)

D = 'Roof_B'
mass(D, ROOF_B, 0, ('-x', '+x', '-y', '+y'), hole=HOLE)
x0, x1, y0, y1 = ROOF_B
kerb(D, x0, y0 + 4, x1, y0 + 4, 0)
kerb(D, x1 - 4, y0, x1 - 4, y1, 0)
kerb(D, x0 + 4, y0, x0 + 4, 4700, 0)
kerb(D, x0 + 4, 5800, x0 + 4, y1, 0)
p.rail(f'{D}/Rail', x0 + 14, y1 - 14, 20840, y1 - 14, 0)
p.rail(f'{D}/Rail', 21160, y1 - 14, x1 - 14, y1 - 14, 0)
p.rail(f'{D}/Rail', x1 - 14, y0 + 20, x1 - 14, y1 - 14, 0)
FRONT, SHOP = 21300.0, (5810.0, 6110.0, 250.0)                  # a tower that isn't finished: its core and bare floors. The front of its ground floor has real openings
ROOM = (FRONT + 40, 21820.0, 5190.0, 5570.0, 236.0)            # behind the door of the front: from, to, from, to, height
for box in ((ROOM[1], 22300, 4500, 6200, 0, 620), (FRONT + 180, ROOM[1], 4500, ROOM[2], 0, 620), (FRONT + 180, ROOM[1], ROOM[3], 6200, 0, 620), (*ROOM[:4], ROOM[4], 620),
            (FRONT + 40, FRONT + 180, 4500, ROOM[2], 0, 620), (FRONT + 40, FRONT + 180, ROOM[3], SHOP[0], 0, 620), (FRONT + 40, FRONT + 180, SHOP[1], 6200, 0, 620), (FRONT + 40, FRONT + 180, *SHOP[:2], SHOP[2], 620)):
    wall(f'{D}/Things', *box)
last = 4500.0
for a, b, low, high in ((4605, 4755, 87, 217), (4825, 4975, 87, 217), (5406, 5534, 0, 224), (5595, 5745, 87, 217), (*SHOP[:2], 0, SHOP[2])):
    wall(f'{D}/Things', FRONT, FRONT + 40, last, a, 0, 620)
    if low:
        wall(f'{D}/Things', FRONT, FRONT + 40, a, b, 0, low)
    wall(f'{D}/Things', FRONT, FRONT + 40, a, b, high, 620)
    last = b
wall(f'{D}/Things', FRONT, FRONT + 40, last, 6200, 0, 620)
for k in range(4):
    wall(f'{D}/Bare', 21200 - 20 * k, 22420, 4400, 6320, 300 + 420 * k, 326 + 420 * k)
    for x, y in ((21240, 4440), (22380, 4440), (21240, 6280), (22380, 6280)):
        wall(f'{D}/Bare', x - 22, x + 22, y - 22, y + 22, 420 * k - 94 * (k > 0), 300 + 420 * k)
wall(f'{D}/Bare', 21500, 22100, 4900, 5800, 620, 2100)
ribs(D, '+y', 6200, 21340, 22260, 0, 294, step=310)
for side, y in ((-1, 4640), (1, 6060)):                         # scaffold and stacks: they were at work here
    p.add(f'{D}/Things', 'SM_Pipe', 21120, y, 9, pitch=-90, scale=(0.16, 0.16, 0.5))
    wall(f'{D}/Things', 21010, 21180, y + side * 90 - 55, y + side * 90 + 55, 0, 44)
    wall(f'{D}/Things', 21000, 21170, y + side * 90 - 50, y + side * 90 + 58, 45, 86)
for y in range(4460, 6300, 230):
    wall(f'{D}/Things', 21236, 21246, y, y + 10, 1586, 1800, False)
p.add(f'{D}/Things', 'SM_Truss', 21400, 5300, 2180, scale=(1.4, 0.4, 0.4))
for x, y, s in ((19700, 7200, 1.0), (19860, 7050, 0.75), (20350, 4500, 1.1)):
    p.add(f'{D}/Things', 'SM_Dawn_Vent', x, y, 0, yaw=r.uniform(0, 360), scale=(s, s, s), collide=True)

D = 'Roof_C'
mass(D, ROOF_C, LOW, ('-x', '-y', '+y'))
x0, x1, y0, y1 = ROOF_C
stairs(D, 21000, y0, LOW, -90, False)
for side in (-1, 1):
    wall(f'{D}/Stairs', 21000 + side * 120 - 14, 21000 + side * 120 + 14, y0 - 24, y0 + 4, LOW - 260, LOW - 4, False)
    p.turned(f'{D}/Stairs', 21000 + side * 120, 7950, -278, 860, 18, 40, -90, 32, collide=False)
kerb(D, x0, y0 + 4, 20820, y0 + 4, LOW)
kerb(D, 21180, y0 + 4, x1, y0 + 4, LOW)
kerb(D, x0 + 4, y0, x0 + 4, y1, LOW)
kerb(D, x0, y1 - 4, x1, y1 - 4, LOW)
p.rail(f'{D}/Rail', 21190, y0 + 14, 23300, y0 + 14, LOW)
for i, (x, y, k) in enumerate(((22100, 9350, 1.0), (22750, 9700, 0.8), (23300, 9250, 1.1), (23750, 9900, 0.7), (21500, 10000, 0.9), (20400, 9600, 1.0))):         # masts, their lamps are the only thing one sees of them
    p.add(f'{D}/Masts', 'SM_Dawn_Mast', x, y, LOW, yaw=r.uniform(0, 360), scale=(1, 1, k), collide=True)
    if i not in (2, 4):
        p.add(f'{D}/Masts', 'SM_Dawn_Mast_Lamps', x, y, LOW + roofs.MAST * (k - 1))
wall(f'{D}/Things', 22250, 22950, 10050, 10320, LOW, LOW + 90)
wall(f'{D}/Things', 22230, 22970, 10030, 10340, LOW + 74, LOW + 92)

D = 'Last'
mass(D, LAST_RIM, LOW, ('-y', '+x'))
x0, x1, y0, y1 = LAST
PIT = (EXIT_X - 170, EXIT_X + 170, 11700.0, 12500.0)            # the last stairs, down to the exit
wall(f'{D}/Block', x0, PIT[0], y0, y1, LOW, HIGH - 100)
wall(f'{D}/Block', PIT[1], x1, y0, y1, LOW, HIGH - 100)
wall(f'{D}/Block', PIT[0], PIT[1], y0, PIT[2], LOW, HIGH - 100)
wall(f'{D}/Block', PIT[0], PIT[1], PIT[2], y1, LOW, 0)
wall(f'{D}/Block', PIT[0], PIT[1], PIT[3], y1, 290, HIGH - 100)
for box in ((x0, x1, y0, PIT[2]), (x0, PIT[0], PIT[2], y1), (PIT[1], x1, PIT[2], y1), (PIT[0], PIT[1], PIT[3], y1)):
    deck(f'{D}/Top', box, HIGH)
p.add(f'{D}/Stairs', 'SM_Stair', EXIT_X, PIT[3], -0.5, yaw=-90, collide=True)
for side in (-1, 1):                                            # the doorway of 240 x 260 in the last meter
    wall(f'{D}/Exit', EXIT_X + side * 120, EXIT_X + side * 172, y1 - 100, y1, 0, 292)
wall(f'{D}/Exit', EXIT_X - 121, EXIT_X + 121, y1 - 100, y1, 260, 292)
wall(f'{D}/Exit', EXIT_X - 260, EXIT_X + 260, y1 - 110, y1, HIGH - 2, HIGH + 60)
p.door('Mist_Door', EXIT_X, y1 - 50, 0, 90, areas=['mist', 'stacks'], stays=True)
ribs(D, '-y', y0, x0 + 60, x1 - 40, LOW, HIGH - 110)
ribs(D, '+x', x1, y0 + 60, 10060, LOW, HIGH - 110)
ribs(D, '-x', x0, 10460, y1 - 60, LOW, HIGH - 110)
for z in (HIGH - 104, -40):
    wall(f'{D}/Block', x0 - 20, x1 + 26, y0 - 26, y0 + 10, z - 30, z, False)
    wall(f'{D}/Block', x1 - 10, x1 + 26, y0 - 26, 10060, z - 30.5, z - 0.5, False)
S = 27960.0
stairs(D, S, 9300, LOW, 90)
wall(f'{D}/Stairs', x1, S + 155, 10100, 10340, -30, 0)
stairs(D, S, 10340, 0, 90, False)
for y, z in ((10120, 0), (10320, 0), (10700, 200), (11000, 380)):
    wall(f'{D}/Stairs', S + 126, S + 150, y - 12, y + 12, LOW, z - 28)
wall(f'{D}/Stairs', x1, S + 155, 11140, 11500, HIGH - 40, HIGH)
for y in (11160, 11480):
    wall(f'{D}/Stairs', S + 120, S + 155, y - 18, y + 18, LOW, HIGH - 40)
p.rail(f'{D}/Rail', S + 144, 10100, S + 144, 10340, 0)
p.rail(f'{D}/Rail', S + 144, 11145, S + 144, 11488, HIGH)
p.rail(f'{D}/Rail', x1, 11488, S + 144, 11488, HIGH)
kerb(D, LAST_RIM[0], LAST_RIM[2] + 4, LAST_RIM[1], LAST_RIM[2] + 4, LOW)
kerb(D, LAST_RIM[1] - 4, LAST_RIM[2], LAST_RIM[1] - 4, 11600, LOW)
p.rail(f'{D}/Rail', 25400, LAST_RIM[2] + 14, 26300, LAST_RIM[2] + 14, LOW)
p.rail(f'{D}/Rail', LAST_RIM[1] - 14, LAST_RIM[2] + 14, LAST_RIM[1] - 14, 9300, LOW)
p.rail(f'{D}/Rail', x1 - 12, y0 + 12, x1 - 12, 11140, HIGH)
p.rail(f'{D}/Rail', x0 + 12, y0 + 12, x1 - 12, y0 + 12, HIGH)
p.rail(f'{D}/Rail', x0 + 12, y0 + 12, x0 + 12, y1 - 12, HIGH)
for x in (PIT[0] - 12, PIT[1] + 12):
    p.rail(f'{D}/Rail', x, PIT[2], x, PIT[3] + 12, HIGH)
p.rail(f'{D}/Rail', PIT[0] - 12, PIT[3] + 12, PIT[1] + 12, PIT[3] + 12, HIGH)
for x, y, s in ((25100, 9600, 1.1), (25260, 9750, 0.8), (27200, 12300, 1.0)):
    p.add(f'{D}/Things', 'SM_Dawn_Vent', x, y, HIGH, yaw=r.uniform(0, 360), scale=(s, s, s), collide=True)
wall(f'{D}/Things', 24900, 25500, 11000, 12600, HIGH, HIGH + 190)
wall(f'{D}/Things', 24880, 25520, 10980, 12620, HIGH + 170, HIGH + 188)

# --- Somebody lived here and worked here -----------------------------------------------------------------------------------
# A family stayed on these roofs: one looked after the lamps, one built, one was a child. They left with the train, their things are where they were. One trace on each
# dock, and rails for hand carts that show how everything came from the first dock to the last building site.

COUNTS = {}


def named(name):
    COUNTS[name] = COUNTS.get(name, 0) + 1
    return f'Mist_{name}_{COUNTS[name]}'


# Water mirrors the reflection capture that is nearest to it. See place_drain.py for the mover: something that moves by half a millimeter lets the engine look it up again
breath = p.mover('Mist_Breath', 'SM_Water_Disc', 1200, -600, 60, (0, 0, 0.05), 10, sounds=None, cycle_pause=1.0, cycle_ramp=0.05, loop_sound='None', start_sound='None', stop_sound='None')
breath.get_editor_property('moving_mesh').set_static_mesh(None)
for label, x, y, z, radius in (('Dock_1', 760, -60, 330, 2300), ('Outpost', 28900, -700, 330, 2400), ('Dock_3', 15000, 1850, 300, 2300), ('Roof_A', 15900, 5250, 420, 3600), ('Roof_B', 20000, 6600, 360, 2300),
                               ('Roof_C', 22300, 9000, LOW + 330, 2900), ('Last', 25900, 10400, HIGH + 330, 3000)):
    p.reflection(f'Mist_{label}', x, y, z, radius)


laid = random.Random('floors')          # an own one, or every plate here would move things elsewhere


def puddle(x, y, z, long, wide, yaw=0.0, streak=False):
    """`long` and `wide`: half its size, its outline is another one every time. `streak`: long and thin and broken up, what stays along a joint"""
    name = named('Puddle')
    a = p.single(name, 'SM_Mist_Puddle', x, y, z + 1.4 + 0.07 * (COUNTS['Puddle'] % 6), yaw, scale=((long + 34) / 100, (wide + 26) / 100, 1), data=(long + 34, wide + 26, 0.37 * COUNTS['Puddle'], float(streak), 1.0),
                 folder='Water')
    p.attach(a, breath)


def trench(group, x, y, z, yaw, n, lids=(), lit=()):
    """A channel with a grating from (x, y) on, `n` pieces of 5 m. `lids`: those with plates of steel over them, `lit`: those with a lamp below"""
    t = math.radians(yaw)
    for i in range(n):
        a, b = x + (500 * i + 250) * math.cos(t), y + (500 * i + 250) * math.sin(t)
        put(group, 'Trench_Lids' if i in lids else 'Trench', a, b, z, yaw)
        if i not in lids:
            put(group, 'Trench_Pit', a, b, z, yaw)
        if i in lit:
            put(group, 'Trench_Glow', a, b, z, yaw)


def renewed(group, x, y, z, yaw, across, deep, left_out=()):
    """Where the floor was laid anew: paler plates, not quite level, one or two never came. (x, y): the middle"""
    t = math.radians(yaw)
    for i in range(across):
        for k in range(deep):
            if (i, k) not in left_out:
                u, v = (i - (across - 1) / 2) * (kit.SLAB[0] + 3), (k - (deep - 1) / 2) * (kit.SLAB[1] + 3)
                put(group, 'Slab', x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t), z + laid.uniform(0.7, 1.6), yaw + laid.uniform(-0.3, 0.3))


def rails(group, z, *points):
    """The narrow rails along these corners, a round plate at every corner between two legs"""
    for k, (a, b) in enumerate(zip(points, points[1:])):
        yaw, long = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.dist(a, b)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        start, end = 82.0 if k else 0.0, long - (82.0 if k < len(points) - 2 else 0.0)
        for u, v in rows(start, end, 500):
            for mesh in ('SM_Mist_Track', 'SM_Mist_Track_Shine'):
                p.add(f'{group}/Use', mesh, a[0] + u * c, a[1] + u * s, z, yaw=yaw, scale=((v - u) / 500, 1, 1))
        if k:
            p.add(f'{group}/Use', 'SM_Mist_Turntable', *a, z)


def cable(group, z, a, b, kind='A'):
    """Lies on the floor from a to b, in pieces of up to 10 m"""
    yaw, long = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.dist(a, b)
    n = max(1, math.ceil(long / 1050))
    for i in range(n):
        p.add(f'{group}/Use', f'SM_Mist_Cable_{kind}', a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, z, yaw=yaw, scale=(long / n / 1000, 1, 1))


def put(group, name, x, y, z, yaw=0.0, solid=False, scale=(1, 1, 1), pitch=0.0):
    """Something of this place. Those that are always seen together share a group"""
    p.add(f'{group}/Use', f'SM_Mist_{name}', x, y, z, yaw=yaw, pitch=pitch, scale=scale, collide=solid)


def have(group, name, x, y, z, yaw=0.0, k=1.0):
    """One of the things of everybody, with all its parts"""
    p.rows(f'{group}/Use', rp.thing(name, x, y, z, yaw, scale=(k, k, k)))


def seat(group, x, y, z, yaw=0.0):
    """A crate upside down"""
    p.rows(f'{group}/Use', rp.thing('SM_Crate_Wood', x, y, z + 38, yaw, 180))


def goods(group, x, y, z, yaw=0.0):
    """Under a tarp, tied down"""
    put(group, 'Tarp', x, y, z, yaw, True)
    put(group, 'Tarp_Ropes', x, y, z, yaw)


def slabs(group, x, y, z, yaw, n):
    """A stack of plates for floors on two pieces of wood"""
    t = math.radians(yaw)
    for side in (-1, 1):
        p.turned(f'{group}/Wood', x + side * 78 * math.cos(t), y + side * 78 * math.sin(t), z + 9, 10, 146, 9, yaw)
    for i in range(n):
        put(group, 'Slab', x + r.uniform(-3, 3), y + r.uniform(-3, 3), z + 9.4 + 12.3 * (i + 1), yaw + r.uniform(-1.4, 1.4), True)


def reel(group, x, y, z, yaw=0.0, full=True):
    put(group, 'Drum', x, y, z, yaw, True)
    if full:
        put(group, 'Drum_Cable', x, y, z, yaw)


# The first dock. Trace: a toy train on a string, its nose towards the line. The large one is on the horizon
D = 'Dock_1'
rails(D, 0, (8, 70), (1508, 70))
put(D, 'Wagon', 960, 70, 0, 0, True)
have(D, 'SM_Crate_Wood', 988, 62, 34, -6)
seat(D, 935, 72, 34, 5)
have(D, 'SM_Crate_Plastic', 933, 71, 72, 8)
goods(D, 1310, -585, 0, 4)
put(D, 'Cabinet', 985, -655, 0, 180, True)
put(D, 'Cabinet_Glow', 985, -655, 0, 180)
cable(D, 0, (1106, -646), (1424, -352), 'B')
reel(D, 960, 330, 0, 28)
put(D, 'Pipes', 610, 330, 0, 6, True)
have(D, 'SM_Jerrycan', 800, 395, 0, 40)
put(D, 'Toy', 905, -238, 0, 14)
put(D, 'Toy_String', 905, -238, 0, 14)
put(D, 'Drain', 660, -390, 0)
puddle(700, -375, 0, 215, 115, 32)
puddle(1200, 118, 0, 210, 24, 0, True)          # along the rail
puddle(330, 210, 0, 80, 48, 40)
put(D, 'Covers', 410, -470, 0, 90)
# On the platform the rails go on
for i, (u, v) in enumerate(rows(-HX + 6, HX - 6, 600)):
    for name, mesh in (('', 'SM_Mist_Track'), ('Shine_', 'SM_Mist_Track_Shine')):
        p.attach(p.single(f'Mist_Platform_Track_{name}{i}', mesh, START + u, 70, 0, scale=((v - u) / 500, 1, 1), folder='Line'), ferry)

# The outpost. Its trace is the suitcase, so there is only what was unloaded and never went on
D = 'Outpost'
rails(D, 0, (RIM[0] + 8, 70), (29160, 70))
put(D, 'Wagon', 29060, 70, 0, 180, True)
put(D, 'Pipes', 29290, 480, 0, 91, True)
have(D, 'SM_Crate_Wood', 29270, 180, 0, 8)
have(D, 'SM_Crate_Plastic', 29285, 118, 0, -12)
reel(D, 29210, -560, 0, 78, False)
puddle(28560, -470, 0, 230, 105, -30)
puddle(30080, -1440, 0, 260, 26, 0, True)
reel(D, 31780, -1010, G, 24)                    # on the roof: what was left over when the desk was built, between the small house and the edge
reel(D, 31655, -915, G, 71, False)
put(D, 'Pipes', 31330, -1135, G, 3, True)
goods(D, 30760, -1040, G, 12)
cable(D, G, (31835, -1010), (32110, -1218), 'B')
have(D, 'SM_Stool', *at_desk(88, 62), 20)
have(D, 'SM_Toolbox_Open', *at_desk(26, -152), 40)
seat(D, *at_desk(22, 106), FACE + 4)
p.thing_to_take('Loose_Mist_Mug', 'SM_Loose_Mug', *at_desk(20, 104, 38), 250)
p.add(f'{O}/Things', 'SM_Coat', *at_desk(12, kit.SHED[0] / 2 - 11.6, 151), yaw=FACE - 90)           # on the hook above the seat. They went without it
for x in (31300, 31900):
    put(D, 'Louver', x, 699, G + 52, -90, scale=(1, 1, 0.8))

# The third dock. Trace: somebody drew fields on the floor with a piece of brick and jumped through them. The way leads right over it
D = 'Dock_3'
rails(D, 0, (GATE[0], DOCK_3[2] + 26), (GATE[0], 5450), (17640, 5450))
rails('Roof_A', 0, (17782, 5450), (ROOF_A[1] - 26, 5450))                       # somebody laid the duct right across them
put(D, 'Hopscotch', 16060, 2132, 0, 180)
p.turned(f'{D}/Stone', 16060 - 42 * 3.5, 2132 + 20, 4, 11, 6, 4, 31, collide=False)
put(D, 'Patch', 15230, 2140, 0, 3)
slabs(D, 14010, 1330, 0, 91, 9)
slabs(D, 13770, 1330, 0, 88, 5)
slabs(D, 13890, 1690, 0, 2, 3)
put(D, 'Wagon', 14390, 1490, 0, 101, True)
put(D, 'Bricks', 14392, 1486, 34, 101, True, scale=(1, 1, 0.75))
reel(D, 15060, 1230, 0, 72)
reel(D, 15010, 1395, 0, 81, False)
put(D, 'Pipes', 13760, 2480, 0, 1, True)
goods(D, 13520, 2090, 0, 93)
put(D, 'Bricks', 15390, 2470, 0, 4, True)
put(D, 'Bricks', 15510, 2462, 0, -3, True)
cable(D, 0, (14905, 2570), (16870, 2560), 'B')
put(D, 'Drain', 14330, 1900, 0)
trench(D, 14090, 1800, 0, 0, 5, lids=(2,), lit=(1, 3))
renewed(D, 15720, 1975, 0, 0, 5, 1, ((3, 0),))
put(D, 'Covers', 14960, 2330, 0, 0)
puddle(14290, 1960, 0, 210, 95, 14)
puddle(15140, 1753, 0, 290, 26, 0, True)
puddle(16390, 2400, 0, 105, 62, -20)
puddle(14790, 2270, 0, 170, 22, 90, True)
puddle(17200, 2300, 0, 240, 130, 25)

# The first roof. It has a floor of its own, sheets of tar. The house was theirs: washing on the line, a child's height beside the door, boots that got too small
D = 'Roof_A'
x0, x1, y0, y1 = ROOF_A
for i, (a, b) in enumerate(rows(y0 + 28, y1 - 28, 100)):
    first = x0 + 26 + 1.7 * (i % 3)              # no two ends in one plane
    cut = first + (260, 700, 480, 920)[i % 4] + 3 * i
    ends = [first]
    while cut < x1 - 200:
        ends.append(cut)
        cut += 1000
    for k, (u, v) in enumerate(zip(ends, ends[1:] + [x1 - 28])):
        wall(f'{D}/Tar', u, v + (4 if v < x1 - 30 else -1.7 * (i % 3)), a - 3, b + 3, -3 - 1.0 * (i % 2) - 0.4 * (k % 2), 0.4 + 0.56 * (i % 2) + 0.26 * (k % 2), False)
hx, hy = 16900, 5900                            # the house, its door on -X
front = hx - roofs.HOUSE[0] / 2
put(D, 'Marks', front + 6, hy + 156, 0, 180)
have(D, 'SM_Boots', front - 46, hy + 24, 18.1, 194)
have(D, 'SM_Boots', front - 50, hy + 58, 18.1, 174, 0.62)
have(D, 'SM_Broom', front - 6, hy - 120, 0.8, 180)
have(D, 'SM_Bucket_Tall', front - 46, hy - roofs.HOUSE[1] / 2 - 14, 0.8, 30)    # below the drain of its roof
for part, solid in (('Tank', False), ('Tank_Iron', True)):       # their water stands above the roof of the house, one sees it from the first roof on
    put(D, part, 18030, 6235, 0, 0, solid)
puddle(18090, 6330, 0, 170, 90, 24)
lx, ly = 16420, 5560                            # the washing line across the view, in front of the door
for y in (ly, ly + kit.LINE):
    p.turned(f'{D}/Wood', lx, y, 214, 9, 9, 214, 3)
    p.turned(f'{D}/Wood', lx, y, 9, 60, 12, 9, 3, collide=False)
put(D, 'Washing_Line', lx, ly, 206, 90)
for name, at in (('Bed_Sheet', 64), ('Shirt', 318), ('Shirt_Small', 445), ('Trousers', 540)):
    middle = at + (91 if name == 'Bed_Sheet' else 0)
    p.single(f'Mist_{name}', f'SM_Mist_{name}', lx, ly + at, 206 + kit.rope_at(middle) - 1, 90, folder='Things')
for i in range(4):                              # skylights, one still has light below it
    p.add(f'{D}/Use', 'SM_Mist_Skylight', 14855 + 420 * i, 6280, 76)
    wall(f'{D}/{"Pane" if i == 2 else "Glass"}', 14712 + 420 * i, 14998 + 420 * i, 6012, 6548, 70, 75.4, False)
put(D, 'Door', 14130, 4620, 0, 0, True)         # the blank houses get what a house has
put(D, 'Louver', 14101, 4980, 215, 0)
put(D, 'Louver', 15499, 4470, 100, 180)
put(D, 'Louver', 15900, 4921, 92, 90)
have(D, 'SM_Crate_Wood', 15620, 4800, 170, 20)
put(D, 'Wagon', 17480, 5450, 0, 0, True)      # this is as far as one gets with it
have(D, 'SM_Crate_Wood', 17500, 5440, 34, -2)
have(D, 'SM_Crate_Wood', 17448, 5462, 34, 3)
have(D, 'SM_Crate_Wood', 17575, 5600, 0.8, 31)
have(D, 'SM_Crate_Plastic', 17580, 5670, 0.8, 5)
goods(D, 16840, 4420, 0.6, 96)
put(D, 'Wagon', 18210, 5450, 0, 180, True)
reel(D, 18560, 5800, 0.6, 115)
put(D, 'Patch', 16560, 5185, 0.9, 182)
put(D, 'Drain', 15330, 5075, 0.9)
cable(D, 0.9, (13420, 6190), (16590, 6700), 'A')
cable(D, 0.9, (17180, 5790), (18735, 4935), 'B')
for x, y, long, wide, yaw, *streak in ((15330, 5060, 270, 135, 8), (16010, 5328, 330, 24, 0, True), (14920, 5740, 150, 90, 60), (14330, 4720, 75, 46, 15), (17060, 5028, 260, 22, 0, True),
                                       (18420, 5130, 230, 115, -6), (16250, 6700, 95, 44, 4), (17330, 6328, 220, 26, 0, True)):          # the streaks lie where two sheets meet
    puddle(x, y, 0.4, long, wide, yaw, *streak)

# The second roof. They were building here. A machine still tries to lay a plate into a gap that is a hand too narrow: it brings it, tries, takes it back and thinks again.
# It stops for whoever comes close
D = 'Roof_B'
wall(f'{D}/Raw', HOLE[0] - 40, HOLE[1] + 40, HOLE[2] - 40, HOLE[3] + 40, -99, -14)
PITCH_X, PITCH_Y = kit.SLAB[0] + 4, kit.SLAB[1] + 4
GAP_X, GAP_Y = HOLE[0] + 2 + 116 + 2 * PITCH_X, HOLE[2] + 2 + 76 + PITCH_Y
for i in range(4):
    for j in range(3):
        if (i, j) in ((2, 1), (3, 2)):
            continue
        put(D, 'Slab', HOLE[0] + 118 + PITCH_X * i + (13 if (i, j) == (1, 1) else 0), HOLE[2] + 78 + PITCH_Y * j, r.choice((-0.6, -0.2, 0.2)), 0, True)
p.add(f'{D}/Use', 'SM_Rebar', HOLE[1] - 120, HOLE[3] - 78, -11, yaw=0, scale=(1.4, 1.4, 1))
WAY_X, TRY, RAMP = 720.0, 14.0, 2.0             # how far the plate comes, cm/s down, and how soft
GO = WAY_X / 60 + RAMP                          # seconds for the way, and as long the plate stays up or down
SINK = kit.LIFTS / TRY + 1.4
QUIET = dict(sounds=None, loop_volume=0.35, sound_radius=1900.0, start_sound='None')
machine = p.mover('Mist_Machine', 'SM_Mist_Gantry', GAP_X - WAY_X, GAP_Y, 0, (WAY_X, 0, 0), 60.0, cycle_pause=GO + 2 * SINK, cycle_ramp=RAMP, powered=False, loop_sound='Crank_Loop', stop_sound='None', **QUIET)
# Twice as often as the gantry: up while that goes, down in the middle of each of its two stops
plate_mover = p.mover('Mist_Machine_Plate', 'SM_Mist_Gripper', GAP_X - WAY_X, GAP_Y, kit.SLAB[2] + 0.4 + kit.LIFTS, (0, 0, -kit.LIFTS), TRY, cycle_pause=GO, cycle_ramp=1.4, cycle_shift=GO / (2 * (GO + SINK)),
                      powered=False, loop_sound='Lift_Loop', stop_sound='Bolt_Stop', **QUIET)
p.attach(p.single('Mist_Machine_Load', 'SM_Mist_Slab', GAP_X - WAY_X, GAP_Y, kit.SLAB[2] + 0.4 + kit.LIFTS, folder='Mechanisms'), plate_mover)
p.attach(p.single('Mist_Machine_Glow', 'SM_Mist_Gantry_Glow', GAP_X - WAY_X, GAP_Y, 0, folder='Mechanisms'), machine)
p.attach(plate_mover, machine)
for side in (-1, 1):
    wall(f'{D}/Iron', GAP_X - WAY_X - 130, GAP_X + 130, GAP_Y + side * kit.GANTRY[0] - 4, GAP_Y + side * kit.GANTRY[0] + 4, -3, 4, False)
BOTH = [L('Mist_Machine'), L('Mist_Machine_Plate')]
p.trigger('Mist_Machine_Seen', 12600, 28200, 3800, 13000, LOW - 60, 2200, [(m, ACT.POWER_ON, 0) for m in BOTH], leave=[(m, ACT.POWER_OFF, 0) for m in BOTH], once=False)
p.trigger('Mist_Machine_Near', GAP_X - WAY_X - 290, GAP_X + 270, GAP_Y - 480, GAP_Y + 440, -60, 330, [(m, ACT.POWER_OFF, 0) for m in BOTH], leave=[(m, ACT.POWER_ON, 0) for m in BOTH], once=False)

rails(D, 0, (ROOF_B[0] + 26, 5450), (19640, 5450))
slabs(D, 19662, 5255, 0, 2, 7)
slabs(D, 19830, 4960, 0, 3, 4)
goods(D, 20350, 4860, 0, 2)
reel(D, 19470, 6950, 0, 35)
put(D, 'Pipes', 20230, 7390, 0, -2, True)
put(D, 'Formwork', 21950, 7060, 0, 178, True)
put(D, 'Bricks', 21640, 6430, 0, 6, True)
put(D, 'Bricks', 21770, 6438, 0, -5, True)
have(D, 'SM_Bucket_Tall', 21530, 6420, 0, 70)
cable(D, 0, (20712, 7436), (21290, 6236), 'B')
put(D, 'Cable_Bridge', 20836, 7169, 0, 26)
for x, y, long, wide, yaw, *streak in ((20240, 6320, 260, 125, -28), (19600, 5760, 210, 24, 90, True), (20520, 6860, 110, 72, 36), (21600, 7330, 260, 26, 0, True), (19950, 4560, 115, 60, 0)):
    puddle(x, y, 0, long, wide, yaw, *streak)
put(D, 'Covers', 21080, 6900, 0, 0)

# Its ground floor towards the way: a real front. Openings in a wall of 40 cm, see FRONT above
for y, k, lit in ((4680, 1, False), (4900, 0, True), (5670, 1, False)):
    put(D, 'Window', FRONT, y, 152, 180)
    wall(f'{D}/{"Pane" if lit else "Glass"}', FRONT + 26, FRONT + 29, y - 74, y + 74, 88, 214, False)
    if lit or k:
        put(D, 'Curtain', FRONT + 24, y, 152, 180, scale=(0.6, 1 if lit else -1, 1))
put(D, 'Door_Frame', FRONT, 5470, 0, 180, True)               # its leaf turns, see below
put(D, 'Shutter', FRONT, 5960, 0, 180, True)
p.add(f'{D}/Use', 'SM_LightStrip_Warm', FRONT + 172, 5960, 60, yaw=180, scale=(1, 0.5, 0.35))
have(D, 'SM_Stool', FRONT + 110, 5890, 0, 20)
have(D, 'SM_Crate_Wood', FRONT + 120, 6040, 0, 78)
for y, thick in ((4560, 0.13), (5790, 0.09), (6165, 0.13)):
    p.add(f'{D}/Pipes', 'SM_Pipe', FRONT - 9, y, 0, scale=(thick, thick, 0.3))
wall(f'{D}/Front', FRONT - 9, FRONT + 6, 4520, 6180, 232, 246, False)
# The bare floors: every one a little less finished than the one below
TOPS = [326 + 420 * k for k in range(4)]
for y in (4760, 5080, 5400, 5720, 6040):
    put(D, 'Prop', 21222, y, TOPS[0] + 1, 0)
for x, y, yaw, name in ((21196, 4420, 90, 'Masonry_C'), (21196, 4625, 90, 'Masonry_A'), (21196, 4830, 90, 'Masonry_B'), (21206, 4414, 0, 'Masonry_C'), (21410, 4414, 0, 'Masonry_A'), (21640, 4414, 0, 'Masonry_B')):
    put(D, name, x, y, TOPS[1], yaw, True)
put(D, 'Formwork', 21222, 5990, TOPS[1], -90, True, scale=(1, 1, 1.1))
put(D, 'Bricks', 21330, 4720, TOPS[1], 6, True)
for y in (5120, 5330, 5560):
    put(D, 'Prop', 21210, y, TOPS[1] + 1, 0)
p.single('Mist_Bare_Cloth', 'SM_Mist_Cover', 21178, 5180, TOPS[2] - 36, 90, folder='Things')
p.single('Mist_Bare_Rope', 'SM_Mist_Cover_Rope', 21178, 5180, TOPS[2] - 36, 90, folder='Things')
for y in (6010, 6220):
    put(D, 'Prop', 21190, y, TOPS[2] + 1, 0)
slabs(D, 21330, 6050, TOPS[2], 90, 4)
slabs(D, 21420, 4650, TOPS[3], 88, 5)
goods(D, 21330, 6040, TOPS[3], 91)

# A side way: the builders' hoist up to the third floor. The flat they wanted to build, drawn on the bare floor in its real size. Three plates on the table, and what they saw from there
FLAT, PLAN = TOPS[2], (21480.0, 4458.0)
LIFT = (21045.0, 5150.0)
CALL = (20922.0, 4984.0)                # beside the mast. It was beside the closed door once, and everybody took it for the button of that door
hoist = p.lift('Mist_Hoist', *LIFT, 2, FLAT, speed=190, acceleration=45.0, mesh='SM_Mist_Hoist', inside=(52, 14 - kit.HOIST / 2, 180), calls=[(*CALL, 180, 'start'), (21500, LIFT[1], 180, 'end')], sound_radius=2200.0)      # 2 above the roof, its boards would lie in the same plane
p.stand(f'{D}/Hoist', *CALL, 0, 180, cable=(-150, 92))
for i in range(3):
    put(D, 'Hoist_Mast', LIFT[0], LIFT[1] - kit.HOIST / 2 - 32, 500 * i, 0, i == 0)
for z, x in ((TOPS[1] - 13, 21184), (TOPS[2] - 13, 21164), (1488, 21150)):
    wall(f'{D}/Iron', LIFT[0] + 16, x, LIFT[1] - kit.HOIST / 2 - 38, LIFT[1] - kit.HOIST / 2 - 30, z - 6, z + 6, False)
wall(f'{D}/Iron', 21142, 21150, LIFT[1] - kit.HOIST / 2 - 38, LIFT[1] - kit.HOIST / 2 - 30, 1482, 1562, False)
D = 'Flat'
px, py = PLAN
put(D, 'Home_Plan', px, py, FLAT)
for x, y, yaw, name in ((px + 2, py - 8, 0, 'Masonry_C'), (px + 206, py - 8, 0, 'Masonry_C'), (px + 440, py - 8, 0, 'Masonry_A'), (px + 648, py - 8, 0, 'Masonry_B'), (px + 330, py + 6, 90, 'Masonry_A'), (px + 868, py, 90, 'Masonry_B')):
    put(D, name, x, y, FLAT, yaw, True)
put(D, 'Bricks', px + 742, py + 300, FLAT, 8, True)
for x in (px + 446, px + 634):                  # a window that is only two posts, a pole and a cloth
    p.turned(f'{D}/Wood', x, py + 6, FLAT + 212, 8, 8, 212, 2)
p.turned(f'{D}/Wood', px + 540, py + 6, FLAT + 219, 226, 5, 5, 1, collide=False)
p.single('Mist_Curtain', 'SM_Mist_Hanging', px + 453, py + 6, FLAT + 214, 0, scale=(0.42, 1.2, 1.02), folder='Things')
tx, ty = px + 585, py + 172
have(D, 'SM_Table_Folding', tx, ty, FLAT, 90)
have(D, 'SM_Stool', tx - 78, ty + 6, FLAT, 15)
have(D, 'SM_Stool', tx + 80, ty - 8, FLAT, 50)
seat(D, tx + 4, ty + 62, FLAT, 86)
for dx, dy, yaw, k in ((-34, 2, 180, 1.0), (35, -3, 0, 1.0), (4, 17, 92, 0.72)):
    have(D, 'SM_Plate', tx + dx, ty + dy, FLAT + 74.1, yaw, k)
p.add(f'{D}/Use', 'SM_Paper_Boat', tx - 9, ty - 12, FLAT + 74.1, yaw=-64)
have(D, 'SM_Blankets', px + 268, py + 118, FLAT, 4, 0.8)
put(D, 'Brick', px + 402, py + 392, FLAT, 25)
put(D, 'Brick', px + 806, py + 84, FLAT, 88)
put(D, 'Brick', px + 822, py + 84, FLAT, 92)
have(D, 'SM_Kettle', px + 814, py + 84, FLAT + 7.8, 200)
for name in ('Pendant', 'Pendant_Glow'):
    p.single(f'Mist_Flat_{name}', f'SM_Mist_{name}', tx, ty, TOPS[3] - 26.2, 0, folder='Things')
p.lamp('Mist_Flat_Light', tx, ty, TOPS[3] - 26 - kit.SHADE - 12, 13, 950, strip=0)
# What the house is good for (docs/spoilers/WORLD_ROUTE.md): a lever up here gives it power again. Its floors light up one after another, down to a lamp above the closed door, and that door opens.
# Behind it the child built the line. The house stays lit, so one sees it again from the last roof
LEVER_HOUSE = (21500.0, 5330.0)
for z in (FLAT + 160, FLAT + 268):
    wall(f'{D}/Iron', 21488, 21501, LEVER_HOUSE[1] - 16, LEVER_HOUSE[1] + 16, z, z + 5, False)
for y in (-7, 0, 7):
    wall(f'{D}/Iron', 21494, 21498, LEVER_HOUSE[1] + y - 2, LEVER_HOUSE[1] + y + 2, FLAT + 150, TOPS[3] - 26, False)
lamps = [(21500, 5640, TOPS[2] + 268, 180), (21700, 5800, TOPS[2] + 268, 90), (21500, 5010, TOPS[2] + 268, 180),
         (21500, 5060, TOPS[3] + 250, 180), (21950, 5800, TOPS[3] + 250, 90), (21500, 5700, TOPS[3] + 250, 180),
         (21500, 5620, TOPS[1] + 262, 180), (21760, 5800, TOPS[1] + 262, 90), (21500, 4980, TOPS[1] + 262, 180),
         (FRONT, 4990, TOPS[0] + 232, 180), (21900, 6200, TOPS[0] + 232, 90), (FRONT, 5740, TOPS[0] + 232, 180), (FRONT, 5470, 272, 180)]
p.light_row('Mist_House_Row', lamps, length=130, high=0.6, cold=True, interval=0.45, max_lights=2, light_intensity=9.0, light_radius=900.0)
p.light_row('Mist_House_Room', [((ROOM[0] + ROOM[1]) / 2, 5380, 120, 90)], fix='ceiling', length=130, high=0.7, cold=True, thud=False, max_lights=1, light_intensity=7.0, light_radius=620.0)
p.lever('Lever_House', *LEVER_HOUSE, FLAT + 125, 180, [(L('Mist_House_Row'), ACT.POWER_ON, 0.7), (L('Mist_House_Room'), ACT.POWER_ON, 6.6), (L('Mist_House_Door'), ACT.MOVE_TO_END, 7.4)])
hinge = (FRONT - kit.HINGE[0], 5470 - kit.HINGE[1])             # the frame looks along -X
p.turntable('Mist_House_Door', 'SM_Mist_Door_Leaf', *hinge, 0, (0, 97), yaw=180, speed=38, ramp_time=1.1, loop_sound='None', start_sound='Door_Start', stop_sound='Door_Stop', sound_radius=1800.0)
D = 'Room'
cx, cy = 21592, 5380
for name in ('Toy_Track', 'Toy_Masts', 'Toy_Line', 'Toy_Town'):
    put(D, name, cx, cy, 0)
toy = p.drifter('Mist_Toy_Train', 'SM_Mist_Toy_Train', cx, cy, 0, turn=21.0)
if toy in p.scenery:
    p.scenery.remove(toy)                           # always loaded, like Mist_Toy_Seen, which starts it
p.put(toy, powered=False, start_time=3.0, loop_sound='Crank_Loop', loop_volume=0.22, loop_radius=700.0)
bulbs = []
for a in kit.MAST_AT[::-1]:                     # against the train, as if it had just come past them
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    bulbs.append((cx + (kit.MASTS - 14.6) * c, cy + (kit.MASTS - 14.6) * s, 21.6, a))
row = p.light_row('Mist_Toy_Lamps', bulbs, fix=None, length=396, high=0.94, dead=False)
p.put(row, lamp_mesh=p.mesh('SM_Mist_Toy_Bulb'), interval=0.42, thud=False, power_sound='None', max_lights=0)
p.trigger('Mist_Toy_Seen', ROOM[0] - 10, ROOM[1], ROOM[2], ROOM[3], -20, 220, [(L('Mist_Toy_Train'), ACT.POWER_ON, 0.5), (L('Mist_Toy_Lamps'), ACT.POWER_ON, 2.2)], after=['Lever_House'])
put(D, 'Drawing', ROOM[1] - 0.05, 5316, 0, 180)
have(D, 'SM_Blankets', 21770, 5236, 0, 92, 0.72)
seat(D, 21784, 5532, 0, 4)
have(D, 'SM_Boots', 21392, 5222, 0, 100, 0.62)
p.add(f'{D}/Use', 'SM_Paper_Boat', 21780, 5530, 38, yaw=30)
put(D, 'Brick', 21800, 5400, 0, 80, scale=(0.4, 0.5, 0.5))



def catcher(group, x, y, z, yaw):
    """Cloth on a tall frame takes water out of the mist, see build_kit_mist.py. It needs 3.6 m to every side for its ropes"""
    t = math.radians(yaw)
    p.add(f'{group}/Catcher', 'SM_Mist_Sail_Frame', x, y, z, yaw=yaw, collide=True)
    w, _, high = kit.SAIL
    p.single(named('Sail'), 'SM_Mist_Sail', x - w / 2 * math.cos(t), y - w / 2 * math.sin(t), z + high, yaw, folder='Things')
    u = -w / 2 - 76
    for part, solid in (('Barrel', True), ('Barrel_Iron', False)):
        p.add(f'{group}/Catcher', f'SM_Mist_{part}', x + u * math.cos(t) - 4 * math.sin(t), y + u * math.sin(t) + 4 * math.cos(t), z, yaw=yaw + 9, collide=solid)
    puddle(x + (u + 30) * math.cos(t) + 40 * math.sin(t), y + (u + 30) * math.sin(t) - 40 * math.cos(t), z, 120, 66, yaw + 20)


catcher('Roof_A', 17760, 4330, 0.6, 86)           # theirs, it stands against the pale air and fills the tank


# The third roof, deep in the mist. Whoever looked after the lamps was about to change one: the steps still stand at the only dark mast
D = 'Roof_C'
cx, cy = 22540, 9420
put(D, 'Cabinet', cx, cy, LOW, 0, True)
put(D, 'Cabinet_Glow', cx, cy, LOW, 0)
for (x, y), kind in zip(((22100, 9350), (22750, 9700), (23300, 9250), (23750, 9900), (21500, 10000), (20400, 9600)), 'BABAAB'):
    cable(D, LOW, (cx - 118, cy - 6) if x < cx else (cx + 40, cy - 20), (x, y), kind)
x, y = 23300, 9250
put(D, 'Steps', x - 52, y - 96, LOW, 62, True)
have(D, 'SM_Toolbox_Open', x + 62, y - 104, LOW, 120)
p.add(f'{D}/Use', 'SM_Lamp_Cage_Dead', x - 6, y - 138, LOW + 7, yaw=40, pitch=0)
put(D, 'Lamp_Post', 22600, 9060, LOW, -90, True)
for name in ('Pendant', 'Pendant_Glow'):
    p.single(f'Mist_Work_{name}', f'SM_Mist_{name}', 22600, 9060 - kit.ARM[0], LOW + kit.ARM[1], 90, folder='Things')
p.lamp('Mist_Work_Light', 22600, 9060 - kit.ARM[0], LOW + kit.ARM[1] - kit.SHADE - 12, 15, 1100, strip=0)
put(D, 'Pipes', 21780, 9010, LOW, 12, True)
reel(D, 21590, 9230, LOW, 118)
goods(D, 23560, 8620, LOW, 3)
trench(D, 21080, 8570, LOW, 0, 4, lids=(1,), lit=(0, 2))
for x, y, long, wide, yaw, *streak in ((22560, 8850, 290, 135, 10), (21750, 8720, 115, 64, -14), (23560, 9060, 250, 26, 90, True), (24050, 9500, 230, 125, 70), (21250, 9400, 150, 105, 0)):
    puddle(x, y, LOW, long, wide, yaw, *streak)
puddle(26900, 8905, LOW, 260, 30, 0, True)
for x, y, yaw in ((20800, 9965, 4), (21840, 9975, -3), (23345, 10000, 3)):
    catcher(D, x, y, LOW, yaw)

# The last roof. A crate at the railing, so that somebody small could look over it. And a flag for whoever comes back over the line
D = 'Last'
put(D, 'Flag_Pole', 25180, 10330, HIGH, 0, True)
wall(f'{D}/Things', 25140, 25220, 10290, 10370, HIGH, HIGH + 14)
catcher(D, 24900, 10480, HIGH, 88)
p.single('Mist_Flag', 'SM_Mist_Flag', 25184, 10330, HIGH + 450, -38, folder='Things')
seat(D, 25930, LAST[2] + 44, HIGH, 2)
have(D, 'SM_Stool', 25850, LAST[2] + 62, HIGH, 10)
slabs(D, 24760, 9950, HIGH, 91, 6)
goods(D, 24720, 11290, HIGH, 88)
put(D, 'Pipes', 26640, 9290, HIGH, 3, True)
put(D, 'Louver', 25501, 11500, HIGH + 95, 0)
put(D, 'Louver', 25501, 11900, HIGH + 95, 0)
put(D, 'Drain', 25560, 10560, HIGH)
cable(D, HIGH, (25230, 10320), (26900, 11640), 'A')
p.duct(f'{D}/Use', 26060, 9240, 26060, 11240, HIGH)
renewed(D, 26800, 10060, HIGH, 0, 3, 3, ((0, 2), (2, 0)))
put(D, 'Covers', 25560, 9900, HIGH, 90)
for x, y, long, wide, yaw, *streak in ((25540, 10560, 300, 150, 38), (25180, 9890, 95, 58, 10), (26113, 10420, 330, 28, 90, True), (25640, 9390, 180, 76, -4), (26980, 11380, 105, 66, 20), (26620, 10720, 230, 22, 0, True)):
    puddle(x, y, HIGH, long, wide, yaw, *streak)

# --- What the platform does. See the beginning of this file ---------------------------------------------------------

P, BEACONS = L('Mist_Platform'), ['Lever_Beacons']
p.trigger('Call_1', -1900, START - HX - 16, -2900, 1190, -60, 420, [(P, ACT.MOVE_TO_START, 0), (P, ACT.MOVE_TO_START, CALLS)], once=False)          # begins on the bridge in `dawn`
p.trigger('Call_2', RIM[0] + 14, RIM[1], RIM[2], 860, -60, 420, [(P, ACT.MOVE_TO_END, 0), (P, ACT.MOVE_TO_END, CALLS)], once=False)
p.trigger('Call_3', DOCK_3[0], DOCK_3[1], DOCK_3[2] + 5, 2590, -60, 420, [(P, ACT.MOVE_TO_REST, 0), (P, ACT.MOVE_TO_REST, CALLS)], once=False, after=BEACONS)
p.trigger('Leave_1', START - HX + 30, START + HX - 30, -HY, HY, 0, 330, [(P, ACT.MOVE_TO_END, LEAVES)], once=False)
p.trigger('Leave_1_Later', START - HX + 30, START + HX - 30, -HY, HY, 0, 330, [(P, ACT.MOVE_TO_REST, LEAVES + 0.2)], once=False, after=BEACONS)
p.trigger('Leave_2', START + WAY - HX + 30, START + WAY + HX - 30, -HY, HY, 0, 330, [(P, ACT.MOVE_TO_REST, LEAVES)], once=False, after=BEACONS)

# --- The mountain of `stacks` before it is loaded -------------------------------------------------------------------------

m = p.single('Horizon_Mountain', 'SM_Mist_Mountain', EXIT_X, EXIT_Y, 0, 90, data=(0.9,), folder='Horizon')
m.tags = [*m.tags, 'Far_Mountain']
p.scenery.remove(m)
p.zone_box(unreal.StratumZone, 'Zone_Mountain', 'Zones', -6500, 3600, -9000, 9000, -2100, 9000).set_editor_property('zone_name', 'dawn')        # `dawn` from its last room on, and the first dock
area = p.spawn(unreal.StratumLoadArea, 'Area_mountain', f'{p.tag}/Mechanisms')
p.put(area, far_tag='Far_Mountain')
p.link(area, zones=[L('Zone_Mountain')])

# --- The ropeway of loop L7 -------------------------------------------------------------------------------------------------

# Where it goes and what it is made of: build_kit_cable.py. Here is what lies between the two stations, and the cars. While one goes down the other one comes up, so a car always hangs
# at each end and nobody has to call one. Both stand until a control at either end sends them (on_call)


def on_line(u, v=0.0, z=0.0):
    return ropeway.on_line('mist', u, v, z)


LINE = ropeway.yaw_in('mist')
p.add('Cable/Ropes', 'SM_Cable_Line', *on_line(0), yaw=LINE)
p.add('Cable/Mast', 'SM_Cable_Saddle', *on_line(ropeway.MAST, 0, ropeway.MAST_Z), yaw=LINE)
high = ropeway.floor(ropeway.MAST) + ropeway.HANG - 49
p.turned('Cable/Mast', *on_line(ropeway.MAST)[:2], high, 56, 56, high - ropeway.MAST_FOOT + 6, LINE, collide=False)
p.turned('Cable/Mast', *on_line(ropeway.MAST)[:2], ropeway.MAST_FOOT + 46, 112, 112, 50, LINE, collide=False)
for i in range(round((high - 150 - ropeway.MAST_FOOT - 46) / 100)):
    p.add('Cable/Mast', 'SM_Ladder', *on_line(ropeway.MAST - 48, 0, ropeway.MAST_FOOT + 46 + 100 * i), yaw=LINE + 180)
# Beside it is the last roof of the mountain. The two from both ends met here, half way for nobody
SHOULDER = 4801.0
for mesh, u, v, h, yaw in (('SM_Stool', 13585, 352, 0, 20), ('SM_Stool', 13694, 384, 0, 65), ('SM_Crate_Wood', 13641, 372, 38, 104), ('SM_Crate_Wood_Bands', 13641, 372, 38, 104),
                           ('SM_Cup', 13630, 362, 38, 200), ('SM_Cup', 13652, 385, 38, 15), ('SM_Cable_Basket', 13600, 428, 0, 40),
                           ('SM_Cable_Signal', 13560, 246, 0, 0), ('SM_Cable_Signal', 13340, 376, 0, 180)):
    p.add('Cable/Things', mesh, *on_line(u, v, SHOULDER + h), yaw=LINE + yaw, pitch=180 if 'Crate' in mesh else 0)       # the crate is their table, upside down
out, up = ropeway.SIGNAL_LENS
row = p.light_row('Mist_Row_Cable', [(*on_line(13340 - out + 8, 376, SHOULDER + up), LINE + 180), (*on_line(13560 + out - 8, 246, SHOULDER + up), LINE)], fix=None, length=396, high=0.94, dead=False)
p.put(row, lamp_mesh=p.mesh('SM_Cable_Signal_Glow'), interval=0.6, thud=False, power_sound='None', max_lights=0)

TRACK, TRACK_LONG = ropeway.way(), ropeway.way_long()
SILENT = dict(loop_sound='None', start_sound='None', stop_sound='None')
for number, side, points, turn, load, cargo in ((1, -1, TRACK, 0, 'B', 'Plant'), (2, 1, TRACK[::-1], 180, 'A', 'Cloth')):
    u0, z0 = points[0]
    path = [unreal.Vector((u - u0) * (-1 if turn else 1), 0, z - z0) for u, z in points]
    slow = []
    for values in ropeway.slow_parts(turned=bool(turn)):
        slow.append(unreal.StratumSlowPart())
        for key, value in zip(('from', 'to', 'speed'), values):
            slow[-1].set_editor_property(key, float(value))
    for part, mesh, more in (('Car', 'SM_Cable_Car', dict(lamp_mesh=p.mesh('SM_Cable_Car_Glow'), loop_sound='Cable_Car_Loop', start_sound='Lift_Start', stop_sound='Lift_Stop',
                                                         pass_sound='Rope_Roller', pass_at=ropeway.rollers(turned=bool(turn)), pass_offset=unreal.Vector(0, 0, ropeway.HANG))),
                             ('Floor', f'SM_Cable_Floor_{load}', SILENT), ('Load', f'SM_Cable_{cargo}', SILENT)):
        a = p.spawn(unreal.StratumCarrierLine, f'Cable_{part}_{number}', f'{p.tag}/Mechanisms', *on_line(u0, side * ropeway.SIDE, z0), LINE + turn)
        p.put(a, carrier_mesh=p.mesh(mesh), path=path + path[-2:0:-1], num_carriers=1, speed=ropeway.SPEED, corner_radius=60000.0, pause_at=[0.0, TRACK_LONG], pause_time=1.0, pause_ramp=ropeway.RAMP,
              start_time=ropeway.RAMP, on_call=True, slow_parts=slow, powered=False, sound_radius=2500.0, loop_volume=0.9, **more)

# --- Light -------------------------------------------------------------------------------------------------------------------

p.post_lamp('Dock_1', 1430, -330, 0, 180, 20, 1500, 270, trail=True, reach=800)
p.wall_lamp('Dock_1_Cabin', 780, -560, 205, 90, 8, 900, 90, trail=True)
p.post_lamp('Outpost_Dock', 28120, -380, 0, 0, 20, 1500, 270, trail=True, reach=1800)
p.wall_lamp('Outpost_Ledge', 29950, HOUSE[2], 240, -90, 10, 1200, 130, trail=True, reach=900)
p.wall_lamp('Outpost_Ledge_2', 31900, HOUSE[2], 240, -90, length=130, light=False, trail=True, reach=900)
p.lamp('Mist_Niche', (NICHE[0] + NICHE[1]) / 2 - 60, NICHE[2] - 130, 205, 7, 800, strip=0)
p.wall_lamp('', (NICHE[0] + NICHE[1]) / 2 - 60, NICHE[2] - 60, 232, -90, length=130, high=0.6)
p.wall_lamp('Outpost_Stairs', HOUSE[1], -430, 330, 0, 10, 1200, 120, trail=True, reach=900)
x, y, _ = at_desk(46, 0)
p.on_trail('Desk', 'SM_Lamp_Trail', (x, y, G + 268), (x, y, G + 243), 11, 900, FACE, -90.0, scale=(1.2, 0.35, 0.5), reach=1500)            # comes on when one steps out of the shadow of the small house
p.wall_lamp('Outpost_Hut', HUT[0] - 120, HUT[1] - 170, G + 215, -90, 9, 1100, 90, trail=True, reach=800)
p.post_lamp('Girder_End', HOUSE[0] + 430, 330, G, 180, 15, 1300, 250, trail=True, reach=1400)
p.post_lamp('Catwalk', 16602, 1322, G, 180, 13, 1200, 240, trail=True, reach=1200)          # in the corner of the landing
p.wall_lamp('Gate_Inside', gx + 170, 3250, 215, 180, 9, 900, 90, trail=True)
p.lamp('Mist_House_Light', 16900 - 330, 5970, 225, 12, 900, strip=0)
p.post_lamp('Roof_A', 18760, 4900, 0, 180, 7.7, 1400, 270, color=COLD)
p.post_lamp('Roof_B', 20700, 7450, 0, -90, 6.8, 1300, 260, color=COLD)
p.post_lamp('Roof_C', 24150, 8560, LOW, 120, 7.2, 1300, 250, color=COLD)
p.wall_lamp('Last_Rim', 27300, LAST[2], LOW + 235, -90, 11, 1200, 120, trail=True, reach=1000)
p.wall_lamp('Last_Stairs', LAST[1], 10220, 235, 0, 10, 1200, 110, trail=True, reach=900)
p.wall_lamp('Exit', EXIT_X - 170, 12720, 215, 0, 12, 1000, 100, trail=True, reach=900)
for x, y, z in ((1430, -330, 0), (28120, -380, 0), (HOUSE[0] + 430, 330, G), (16602, 1322, G), (18760, 4900, 0.6), (20700, 7450, 0), (24150, 8560, LOW)):       # what their posts are bolted to
    p.turned('Light/Feet', x, y, z + 1.6, 27, 27, 5, 0, collide=False)
    for dx in (-9.5, 9.5):
        for dy in (-9.5, 9.5):
            p.turned('Light/Feet', x + dx, y + dy, z + 3.4, 2.6, 2.6, 2.4, 30, collide=False)
for x, y, z, rx, ry, rz, k in ((9000, -5200, -1500, 5200, 2600, 1300, 1.0), (21500, -6200, -1700, 6200, 3000, 1500, 1.0), (22200, 9300, -1250, 3600, 2200, 520, 0.8)):         # banks of mist below, thicker than the air
    p.haze(f'Bank_{round(x)}', x, y, z, rx, ry, rz, [0.020 * k, 0.023 * k, 0.026 * k], top=0.5, noise=1.0, size=9.0)

# Deeper in the mist there is a town too: the tops of towers, each one fainter than the one above it, with the lines of light on their edges. Whoever looks down feels how far it goes.
# (kind, x and y in meters of the map, height of its tip, direction, size)


def deep_town():
    """(kind, x and y in meters of the map, height of its tip, direction, size)"""
    o = place_lib.strata.PLACES['mist']
    back, turned = o['at'], math.radians(-o['yaw'])
    for kind, x, y, tip, turn, size in (('F', 9986, -742, -406, 20, 0.50), ('B', 9940, -704, -424, 75, 0.42), ('H', 9994, -806, -438, -30, 0.45), ('D', 9926, -786, -420, 130, 0.40), ('G', 10040, -768, -430, 10, 0.55),
                                        ('J', 10078, -742, -446, 60, 0.42), ('A', 9890, -742, -414, -10, 0.45), ('E', 10128, -820, -424, 35, 0.45), ('I', 10192, -748, -432, 80, 0.45), ('F', 10250, -640, -440, 0, 0.5)):
        tall = {'A': 283, 'B': 352, 'D': 337, 'E': 299, 'F': 355, 'G': 296, 'H': 325, 'I': 360, 'J': 294}[kind] * size
        dx, dy = x - back[0], y - back[1]
        p.add('Far/Deep', f'SM_Dawn_Tower_{kind}', 100 * (dx * math.cos(turned) - dy * math.sin(turned)), 100 * (dx * math.sin(turned) + dy * math.cos(turned)), 100 * (tip - tall - back[2]), yaw=turn, scale=(size,) * 3)


deep_town()

# --- Sound ----------------------------------------------------------------------------------------------------------------------

for label, name, x, y, z, volume, radius, pitch in (('Sea_1', 'Mist_Loop', 6000, -3000, -900, 0.8, 12000, 0.9), ('Sea_2', 'Mist_Loop', 24000, 3000, -900, 0.8, 14000, 0.8),
                                                    ('Dock_Dark', 'Wind_Loop', MID, DOCK_3[2] + 200, 300, 0.7, 5000, 0.7),        # between the first dock and the outpost, else the ride has silent seconds
                                                    ('Wind_Girder', 'Wind_Open_Loop', 9000, 0, G + 500, 0.55, 9000, 1.05), ('Wind_Outpost', 'Wind_Open_Loop', 32000, -1500, G + 300, 0.7, 6000, 0.95),
                                                    ('Wind_Layers', 'Wind_Loop', 22000, 8000, -200, 0.5, 6000, 0.8), ('Mast', 'Wind_Strong_Loop', 30150, 900, G + 1500, 0.3, 2600, 1.3),
                                                    ('Ropeway', 'Wind_Open_Loop', *on_line(23500, 0, 2600), 0.7, 12000, 0.95), ('Shoulder', 'Wind_Strong_Loop', *on_line(ropeway.MAST, 0, 5500), 0.35, 3200, 1.15),
                                                    ('Hollow', 'Wind_Loop', *on_line(6200, 0, 4000), 0.8, 8000, 0.7),                    # what the cars pass over: the hollow of the mountain, and the street in front of the old roof
                                                    ('Old_Roof', 'Wind_Loop', *on_line(33000, 0, ropeway.LOW_Z - 700), 0.8, 7500, 0.85)):
    p.sound(p.name_of(label), name, x, y, z, volume, radius, pitch)

# --- Zones ------------------------------------------------------------------------------------------------------------------------

p.here(-100, 40200, -6200, 13060, -9000, 9000)
p.here(EXIT_X - 400, EXIT_X + 400, 12900, 13700, -100, 600)
p.here(-100, 17200, 13000, 23000, -9000, 9000, 'mist ropeway')          # from the shoulder of the mountain on. The rest of its way is in the boxes of `stacks` and in the first one here
p.mood('All', 0, 40200, -9000, 13000, -9000, 12000, blend=5.0, **AIR)
p.mood('Cable', -100, 17000, 13000, 23000, -9000, 12000, blend=9.0, **AIR)
p.mood('Gate', gx - 170, gx + 170, 2650, 3780, -20, 300, blend=2.0, priority=2, **{**AIR, 'ambient_intensity': 0.07, 'exposure': 1.75})
p.mood('House', *ROOM[:4], -20, ROOM[4], blend=1.5, priority=2, **{**AIR, 'ambient_intensity': 0.07, 'exposure': 1.75})
p.mood('Exit', EXIT_X - 170, EXIT_X + 170, PIT[3] - 100, 13000, -20, 300, blend=2.0, priority=2, **{**AIR, 'ambient_intensity': 0.07, 'exposure': 1.75})
# A fall always ends at a dock or roof from which one gets on. From the line that is the first dock or the outpost, where the platform always comes. The third dock is only
# for who fell from the dock itself: before the lever no platform stops there, and the girder with its gaps would be the only way away from it
SIDE = DOCK_3[2] - 5
for name, a, b, c, d, back, yaw in (('1', -200, 17000, -9000, SIDE, (640, -330, 0), 0), ('1_Stairs', -200, 12800, SIDE, 2900, (640, -330, 0), 0), ('1_Far', 900, 12800, 2900, 3780, (640, -330, 0), 0), ('3', 12800, 17400, SIDE, 3780, (14250, 1900, 0), 15),
                                    ('2', 17000, 40000, -9000, SIDE, (28600, -420, 0), -60), ('2_Back', 17400, 40000, SIDE, 3780, (28600, -420, 0), -60)):
    p.fall_zone(f'Fall_Mist_{name}', a, b, c, d, -9000, G - 60, back, yaw)
# Whoever falls beside the lower station comes back to its roof in `dawn`. Further out below the ropeway there is no box: from there it is the last sphere, at whichever end that is
p.fall_zone('Fall_Mist_Cable', -800, 900, 2900, 9000, -9000, -60, (-190, 1500, 0), 95)
p.fall_zone('Fall_Mist_A', 8000, 19140, 3780, 10000, -9000, -60, (18450, 5300, 0), 0)
p.fall_zone('Fall_Mist_B', 19140, 40000, 3780, 8000, -9000, -60, (19700, 5400, 0), 50)
p.fall_zone('Fall_Mist_C', 19140, 40000, 8000, 13000, -9000, LOW - 60, (23900, 9050, LOW), 0)

# --- Route and views -------------------------------------------------------------------------------------------------------------------

go = p.go
go('walk', 420, -100, 0)
go('shot', '01_FirstDock', 0, 6)
go('walk', 700, -160, 0)
go('expect', 'Sphere_Mist')
go('shot', '01b_AToyTrain', -21, -28)
go('walk', 1330, 0, 0)
go('wait', 'Mist_Platform', 0)
go('shot', '02_ItCame', 0, 6)
go('walk', 2500, 0, 0)
go('walk', 3560, -40, 0)
go('ride', 'Mist_Platform', 0.13, '03_TheRide', -28, 3)
go('ride', 'Mist_Platform', 0.47, '04_TheDarkDock', 38, 3)
go('ride', 'Mist_Platform', 0.80, '05_TheOutpostComes', 0, 5)
go('wait', 'Mist_Platform', 1)
go('walk', 28500, 0, 0)
go('walk', 28900, -1080, 0)
go('walk', 29300, -1440, 0)
go('shot', '06_AlongTheEdge', -28, 0)
go('walk', 31060, -1400, 0)
go('shot', '07_SomebodyWaited', 62, -14)
go('walk', 33180, -1440, 0)
go('walk', 33180, -1080, 0)
go('walk', 33180, -180, G / 2)
go('walk', 33180, 840, G)
go('walk', 32700, 860, G)
go('walk', 32060, -240, G)
go('expect', 'Sphere_Outpost')
go('walk', 32398, -1044, G)
go('shot', '08_TheTrainWaits', -48, 0)
go('use', 'Lever_Beacons')
go('sleep', 6.5)
go('shot', '09_Beacons', -62, 2)
go('sleep', 14)
go('shot', '10_ItLeaves', -74, 1)
go('sleep', 14)
go('shot', '11_TheLastOfIt', -86, 1)
go('gone', 'Mist_Train')
go('walk', 31000, -420, G)
go('walk', 29700, 0, G)
go('shot', '12_TheGirder', 180, -2)
go('walk', 28200, 0, G)


for i in sorted((v for v in GAPS if plates[v] > CATWALK), reverse=True):         # back over the girder, the gaps from the far side
    if i == 66:                                 # before the last one a winch stands in the way
        a, b = BLOCKED[0]
        for x, y in ((b + 200, 0), (b + 170, -175), (a - 170, -175), (a - 200, 0)):
            go('walk', x, y, G)
    go('jump', plates[i] + kit.PLATE[0] + 42, 0, plates[i] - 62, 0, G)
    if i == 82:
        go('gone', 'Mist_Plate_Loose')
go('walk', CATWALK, 0, G)
go('shot', '13_FromTheGirder', -130, -6)
go('walk', CATWALK, 1160, G)
go('walk', 16380, 1230, G)
go('walk', 15460, 1230, G / 2)
go('walk', 15430, 1550, G / 2)
go('walk', 16480, 1550, 0)
go('walk', 16500, 2100, 0)
go('shot', '13b_SomebodyPlayed', 176, -20)
go('walk', 14700, 2150, 0)
go('wait', 'Mist_Gate', 1)
go('sleep', 52)                                 # it comes from the outpost. `wait` can't tell, it only knows how far it is from the first dock
go('still', 'Mist_Platform')
go('shot', '14_ThirdDock', -80, 2)
go('walk', 14700, 3700, 0)
go('walk', 14700, 5180, 0)
go('shot', '15_TheLayers', 12, 5)
go('walk', 16000, 5190, 0)
go('shot', '15b_TheirHouse', 42, 3)
go('walk', 17250, 5190, 0)
go('walk', 18200, 5190, 0)
go('jump', 18950, 5250, 19330, 5250, 0)
go('walk', 19750, 6300, 0)
go('shot', '16_BareFloors', -30, 13)
go('shot', '16b_TheMachine', -62, -6)
go('walk', 19440, 5900, 0)                      # the side way, 80 s: past the machine to the hoist, up to the flat and back
go('walk', 19440, 5080, 0)
go('walk', 20860, 5080, 0)
go('walk', LIFT[0] - 60, LIFT[1], 0)
go('walk', LIFT[0] + 20, LIFT[1], 0)
go('use', 'Button_Mist_Hoist')
go('ride', 'Mist_Hoist', 0.72, '16c_UpTheHoist', 172, -20)
go('wait', 'Mist_Hoist', 1)
go('walk', 21330, LIFT[1], FLAT)
go('walk', 21330, 4760, FLAT)
go('walk', 21660, 4790, FLAT)
go('shot', '16d_SetForThree', -20, -7)
go('walk', 21990, 4820, FLAT)
go('shot', '16e_WhatTheySaw', -84, 0)
go('walk', 21330, 4760, FLAT)
go('walk', 21330, 5200, FLAT)
go('walk', 21425, 5330, FLAT)
go('use', 'Lever_House')
go('sleep', 2)
go('walk', 21330, LIFT[1], FLAT)
go('walk', *LIFT, FLAT)
go('use', 'Button_Mist_Hoist')
go('wait', 'Mist_Hoist', 0)
go('walk', 21228, LIFT[1], 0)                   # along the front, past the shutter that is still half open
go('walk', 21200, 5455, 0)
go('shot', '16f_TheHouse', 8, 12)
go('walk', 21405, 5458, 0)
go('sleep', 7)
go('shot', '16g_BehindTheDoor', -14, -16)
go('walk', 21200, 5458, 0)
go('walk', 21110, 5930, 0)
go('walk', 20950, 5960, 0)
go('walk', 20945, 6240, 0)
go('walk', 21000, 7300, 0)
go('walk', 21000, 8480, LOW)
go('shot', '17_DeepInTheMist', 32, 6)
go('walk', 23950, 9000, LOW)
go('walk', 24450, 8905, LOW)
go('walk', 27960, 8905, LOW)
go('walk', 27960, 9250, LOW)
go('walk', 27960, 10220, 0)
go('walk', 27960, 11240, HIGH)
go('walk', 27500, 11300, HIGH)
go('walk', 26000, 11150, HIGH)
go('shot', '18_OverItAll', -122, -4)
go('walk', 26000, 11640, HIGH)
go('walk', 26000, 12560, 0)
go('wait', 'Mist_Door', 1)
go('walk', 26000, 12980, 0)
go('sleep', 0.5)

p.bench('520_Mist_Dock', 1330, 0, 165, 0, 4)
p.bench('521_Mist_Ride', 14720, 300, 165, -30, 3)
p.bench('522_Mist_Outpost', 32398, -1044, G + 165, -62, 0)
p.bench('523_Mist_Layers', 26000, 11150, HIGH + 165, -122, -4)
p.bench('524_Mist_Roof', 16000, 5190, 165, 42, 3)
p.bench('525_Mist_Site', 19750, 6300, 165, -30, 6)
p.bench('526_Mist_Flat', 21660, 4790, FLAT + 165, -20, -7)
p.bench('527_Mist_Ropeway', *on_line(19000, -ropeway.SIDE, ropeway.floor(19000) + 165), LINE + 180 + 18, -7)
# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Mist_Stream', 5, ((10500, -8500, -600), (16500, -6500, 800), (23000, -7500, 2300), (29500, -10500, 1800)), power=1.8, color=(0.048, 0.053, 0.057))

RESULT = p.finish()
builders.paint(p, PAINT)
