"""Stratum 1, the first two minutes. Units are cm, coordinates as in the shaft: the door is at (-10000, 500, 0) and leads to +X.

  cell      a small round room where somebody slept, with a stove that still glows
  kitchen   the corridor has come down, so the way leads through the room where they ate
  days      a vaulted corridor. Somebody has counted days on its wall, and one day stopped
  model     a deep room with the shaft in it, built of scrap: what lies behind the door, a dot of light where one will come out, and a red thread for the way they planned
  water     where they caught what drips from the ceiling. Then the corridor bends twice more and gets lower. A stool in front of a slit, and the first door

Dark, but one can read it: every room has one warm lamp where somebody lived, and the cell a cold one that falls through its roof. Needs build_kit_cell.py and build_kit_name.py.

The reason for the journey (docs/spoilers/REASON.md): the lamp over the bed goes out, and when the first door opens, the last lamps of the shaft do. After Lever_Ring the corridor is lit,
the chalk adds a stroke to the wall, and the cord brings the lamp back. Then the end card.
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
import build_kit_home as home_kit
import place_lib
import round_place as rp
import strata
importlib.reload(place_lib)
importlib.reload(rp)
from place_lib import ACT, CLIP, COLD, L, effects

p = place_lib.Place('cell')

DOOR = (-10000, 500)
ROOM_HIGH, ROOM = 330, 6                # height of the wall below the dome, radius in meters
BACK = 10160                            # the corridor ends here, behind it is the slot of the door

# --- Where the way goes: from the door back to the room, three bends of 15 degrees ------------

BEFORE, DEEP, AFTER = 900, 1200, 900    # the second leg: corridor, room with the model, corridor
legs = [(900, -15), (BEFORE + DEEP + AFTER, -15), (1000, -15), 1100]             # from the room to the door
end = rp.way((0, 0), 45, *legs)[-1]
way = [(x + DOOR[0] - 60 - end[0], y + DOOR[1] - end[1], 0.0) for x, y, _ in rp.way((0, 0), 45, *legs)]
c45 = math.sqrt(0.5)
RX, RY = way[0][0] - (ROOM * 100 + 30) * c45, way[0][1] - (ROOM * 100 + 30) * c45      # middle of the room
lower = tuple(way[2][k] + (way[3][k] - way[2][k]) * 0.45 for k in range(3))               # from here on the corridor is low

# --- The room -------------------------------------------------------------------------------------

fine = rp.ARC / rp.PLAIN[ROOM]
(first, last, _, high), frame = rp.door(ROOM, 45, x=RX, y=RY)
for i in range(round(360 / fine)):
    a = (i + 0.5) * fine
    if first < a < last:
        p.add('Room/Wall', *rp.on_wall('SM_Wall_In_6_Plain', ROOM, a, RX, RY, high, scale=(1, 1, (ROOM_HIGH - high) / 100)))
    else:
        p.add('Room/Wall', *rp.on_wall('SM_Wall_In_6_Plain', ROOM, a, RX, RY, 0, scale=(1, 1, ROOM_HIGH / 100)))
p.rows('Room/Frame', frame)
for k in range(24):
    p.add('Room/Dome', *rp.on_wall('SM_Dome_6', ROOM, (k + 0.5) * rp.ARC, RX, RY, ROOM_HIGH))
    a = k * rp.ARC
    if abs(rp.wrapped(a - 45)) > 24:                    # ribs, and a ring they carry
        x, y = RX + 588 * math.cos(math.radians(a)), RY + 588 * math.sin(math.radians(a))
        p.turned('Room/Ribs', x, y, ROOM_HIGH - 18, 30, 26 if k % 2 else 44, ROOM_HIGH - 18, a, collide=True)
p.ring_of_blocks('Room/Ring', RX, RY, ROOM_HIGH + 6, 584, 40, 24, 24)
p.add('Room/Floor', 'SM_Block', RX, RY, -20, scale=(14.4, 14.4, 0.4), collide=True)
for reach, wide in ((560, 16), (330, 10), (120, 10)):    # rings in the floor, the middle one is a drain
    n = max(12, round(reach / 12))
    for i in range(n):
        a = 360 / n * i
        p.turned('Room/Floor_Rings', RX + reach * math.cos(math.radians(a)), RY + reach * math.sin(math.radians(a)), 1.6, wide, 2 * math.pi * reach / n * 0.96, 3, a, collide=False)

# Cold light falls through a grille in the top of the dome
for i in range(5):
    p.add('Room/Grille', 'SM_Block', RX - 44 + 22 * i, RY, ROOM_HIGH + 196, scale=(0.05, 1.1, 0.07))
p.add('Room/Grille', 'SM_LightStrip', RX, RY, ROOM_HIGH + 214, pitch=90, scale=(0.5, 0.25, 4.0))
p.ring_of_blocks('Room/Grille', RX, RY, ROOM_HIGH + 214, 68, 26, 26, 12)
p.spot('Cell_Sky', RX, RY, ROOM_HIGH + 176, (RX, RY, 0), 20, 1000, 33, 8, shadows=False, color=COLD)
p.haze('Cell_Sky', RX, RY, 300, 150, 150, 340, (0.013, 0.018, 0.025), noise=-1.0)


# Somebody slept here, beside the way. Their lamp is still on
def at(angle, reach):
    return RX + reach * math.cos(math.radians(angle)), RY + reach * math.sin(math.radians(angle))


def tins(label, x, y, yaw, seed):
    """On a shelf of build_kit_cell.py, in rows, the way somebody does it who has a lot of time. All of them can be taken. None stands on another one: that one would stay in the air."""
    boards = random.Random(11)              # as in shelf() there: how crooked its boards are
    for _ in range(3):
        boards.uniform(-0.6, 0.6)
    mine, c, s, n = random.Random(seed), math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0
    for z, first, last, gap in ((52, -72, 74, 0.35), (102, -74, 30, 0.4), (152, -40, 72, 0.45)):
        lean, _ = boards.uniform(-0.8, 0.8), boards.uniform(-0.5, 0.5)
        v = first
        while v < last:
            name = mine.choice(('Tin', 'Tin', 'Tin_Low', 'Tin_Low', 'Tin_Open'))
            half = 4.2 if name == 'Tin_Open' else 5.2
            if mine.random() > gap:
                u, w = mine.uniform(12, 20), v + half
                p.thing_to_take(f'Loose_Cell_{label}_{n}', f'SM_Loose_{name}', x + u * c - w * s, y + u * s + w * c, z + 1.55 - w * math.sin(math.radians(lean)), mine.uniform(0, 360))
                n += 1
            v += 2 * half + mine.uniform(0.4, 1.6)


BED = 1                                 # seen from the middle of the room. The way out is at 45
p.add('Room/Bed', 'SM_Cell_Boards', *at(BED + 1, 452), 0, yaw=BED + 92, collide=True)
p.add('Room/Bed', 'SM_Cell_Mattress', *at(BED, 446), 7.4, yaw=BED + 94, collide=True)
p.add('Room/Bed', 'SM_Cell_Blanket', *at(BED, 446), 7.4, yaw=BED + 94)
p.add('Room/Bed', 'SM_Cell_Boards', *at(BED - 29, 474), 0, yaw=BED + 60, scale=(0.74, 0.62, 0.9), collide=True)            # and a smaller one, made
p.add('Room/Bed', 'SM_Cell_Mattress', *at(BED - 29, 474), 6.6, yaw=BED + 63, scale=(0.68, 0.72, 0.8), collide=True)
p.rows('Room/Bed', rp.thing('SM_Blankets', *at(BED - 35, 466), 24.4, BED + 61, scale=(0.8, 0.8, 0.6)))
# The light itself hangs lower than its cage, or the shadow of the cage is a black disc on the whole ceiling
# It hangs from the rib at the head of the bed, so that one reaches its cord without climbing over the bed
home, cord = p.cord_lamp('Cell_Home', 'Cell_Cord', *at(15, 573), 212, 195, 97, (*at(45, 60), 250))
p.light_area(home, ['Here_cell_0'])                                     # not more than two lights with shadows in one view, walls don't count
# Its light goes out while the player looks around, slowly. The stove and the light from the roof stay
p.trigger('Cell_Dark', RX - 620, RX + 620, RY - 620, RY + 620, -50, 400, [(L('Cell_Home'), ACT.POWER_OFF, 4.0)], look_at='Cell_Home', look_angle=42.0, look_patience=9.0)
# The cord clicks, nothing else, until the line has power again
# With it come the lamps along the wall, dead until then
p.light_area(p.light_row('Row_Cell', [(*at(a, 545), 292, a + 180) for a in (97.5, 142.5, 187.5, 232.5, 277.5, 322.5)], length=70, high=0.55, interval=0.0, thud=False, power_sound='Light_Thud',
                         max_lights=2, light_intensity=2.6, light_radius=700.0), ['Here_cell_0'])
p.link(cord, effects=effects([(L('Cell_Home'), ACT.POWER_ON, 0.0), (L('Row_Cell'), ACT.POWER_ON, 1.9)]), after=[L('Lever_Ring')])
p.put(cord, hint_swing=4.0)             # then it swings now and then until somebody pulls
p.rows('Room/Things', rp.thing('SM_Crate_Wood', *at(BED + 17.5, 520), 38, BED + 8, 180))
p.rows('Room/Things', rp.thing('SM_Candle', *at(BED + 16.5, 512), 38, 10))
p.rows('Room/Things', rp.thing('SM_Books', *at(BED + 19, 526), 38, 75))
p.rows('Room/Things', rp.thing('SM_Boots', *at(BED - 14, 364), 0, 200))
p.rows('Room/Things', rp.thing('SM_Boots', *at(BED - 22, 392), 0, 172, scale=(0.62, 0.62, 0.62)))
p.add('Room/Things', 'SM_Notches', *at(BED + 1, 598), 118, yaw=BED - 179)
p.add('Room/Things', 'SM_Notches', *at(BED + 5.5, 598), 102, yaw=BED - 174.5)
p.add('Room/Things', 'SM_Notches', *at(BED - 13, 598), 126, yaw=BED - 193)

# On the other side of the way out: a stove that is still warm, and everything one needs beside it
STOVE = 83
p.add('Room/Stove', 'SM_Cell_Stove', *at(STOVE, 498), 0, yaw=STOVE + 180, collide=True)
p.single('Cell_Stove_Glow', 'SM_Cell_Stove_Glow', *at(STOVE, 498), 0, yaw=STOVE + 180, folder='Room')
p.lamp('Cell_Stove', *at(STOVE, 444), 40, 4.0, 440, strip=0, color=(255, 150, 72))
p.rows('Room/Stove', rp.thing('SM_Kettle', *at(STOVE + 0.6, 494), 82, STOVE + 120))
p.rows('Room/Stove', rp.thing('SM_Stool', *at(STOVE - 9, 402), 0, 10))
p.add('Room/Stove', 'SM_Cup', *at(STOVE - 9, 402), 45, yaw=120)
p.rows('Room/Stove', rp.thing('SM_Bucket_Dented', *at(STOVE + 9.5, 508), 0, 50))
p.add('Room/Stove', 'SM_Cell_Shelf', *at(STOVE + 23, 584), 0, yaw=STOVE + 203, collide=True)
tins('Stove', *at(STOVE + 23, 584), STOVE + 203, 4)
p.rows('Room/Stove', rp.thing('SM_Jerrycan', *at(STOVE + 18, 548), 0, STOVE + 100))
p.rows('Room/Stove', rp.thing('SM_Jerrycan', *at(STOVE + 21.5, 552), 0, STOVE + 112))
p.rows('Room/Stove', rp.thing('SM_Coat', *at(STOVE - 13, 562), 186, STOVE + 167))
p.add('Room/Line', 'SM_Cable', *at(124, 560), 236, yaw=math.degrees(math.atan2(at(214, 560)[1] - at(124, 560)[1], at(214, 560)[0] - at(124, 560)[0])), scale=(math.dist(at(124, 560), at(214, 560)) / 1000, 0.25, 0.25))
for t in (0.42, 0.63):                  # behind it, on a line, what else had to dry
    q = [at(124, 560)[k] + (at(214, 560)[k] - at(124, 560)[k]) * t for k in (0, 1)]
    p.add('Room/Line', 'SM_Cell_Cloth', *q, 236, yaw=169 + 90, scale=(1, 1, 0.86 if t < 0.5 else 0.7))

# --- The room where they ate. It lies beside the first part of the corridor, and because that has come down, the way leads through it ----------------------------

HOLE_IN, HOLE_OUT = (130, 290), (560, 720)              # doorways, along the corridor
KIT0, KIT1, KIT_DEEP, KIT_HIGH, PART = 70, 750, 650, 290, 765


def beside(a, b):
    """`a` along the first part of the corridor, `b` to the right of its middle."""
    return way[0][0] + c45 * (a - b), way[0][1] + c45 * (a + b)


def cut(group, a0, a1, b0, b1, z0, z1, collide=True):
    p.turned(group, *beside((a0 + a1) / 2, (b0 + b1) / 2), z1, a1 - a0, b1 - b0, z1 - z0, 45, collide=collide)


cut('Corridor/First', -30, PART, -160, KIT_DEEP + 40, -60, 0)
cut('Corridor/First', 10, PART, -160, -120, 0, 262)
CAVE = (346, 514)                       # here the ceiling came down, along the corridor
cut('Corridor/First', 10, CAVE[0], -160, 160, 262, 300)
cut('Corridor/First', CAVE[1], PART, -160, 160, 262, 300)
for a0, a1, b0, b1 in ((CAVE[0] - 12, CAVE[0], -160, 160), (CAVE[1], CAVE[1] + 12, -160, 160), (*CAVE, -160, -120), (*CAVE, 120, 160)):        # the hole above
    cut('Corridor/First', a0, a1, b0, b1, 299, 440)
cut('Corridor/First', CAVE[0] - 12, CAVE[1] + 12, -160, 160, 440, 470)
for a0, a1, z0 in ((10, HOLE_IN[0], 0), (*HOLE_IN, 228), (HOLE_IN[1], HOLE_OUT[0], 0), (*HOLE_OUT, 228), (HOLE_OUT[1], PART, 0)):
    cut('Corridor/First', a0, a1, 120, 160, z0, 300)
for a in (112, 308, 542, 738):                          # frames of iron around both doorways
    cut('Corridor/Frames', a - 18, a + 18, 112, 168, 0, 246)
for a in (HOLE_IN, HOLE_OUT):
    cut('Corridor/Frames', a[0] - 36, a[1] + 36, 110, 170, 222, 252)
cut('Kitchen', KIT0 - 40, KIT0, 160, KIT_DEEP, 0, KIT_HIGH + 40)
cut('Kitchen', KIT1, KIT1 + 40, 160, KIT_DEEP, 0, KIT_HIGH + 40)
cut('Kitchen', KIT0 - 40, KIT1 + 40, KIT_DEEP, KIT_DEEP + 40, 0, KIT_HIGH + 40)
cut('Kitchen', KIT0, KIT1, 160, KIT_DEEP, KIT_HIGH, KIT_HIGH + 40)
cut('Kitchen', KIT0, KIT1, 158, 162, 298, KIT_HIGH + 2)
for a in (235, 410, 585):
    cut('Kitchen/Beams', a - 14, a + 14, 160, KIT_DEEP, KIT_HIGH - 34, KIT_HIGH, collide=False)
for a in (KIT0 + 12, KIT1 - 12, 410):
    cut('Kitchen/Beams', a - 13, a + 13, KIT_DEEP - 24, KIT_DEEP, 0, KIT_HIGH - 30, collide=False)
for b, z, thick in ((KIT_DEEP - 16, 262, 9), (KIT_DEEP - 38, 266, 6)):
    p.turned('Kitchen/Pipes', *beside(410, b), z + thick, KIT1 - KIT0, thick * 2, thick * 2, 45, collide=False)

# The cave-in: the ceiling lies on the floor in two large pieces, a third still hangs on its iron. A lamp behind it shines through the gap over them, but nobody gets through.
# Before the slabs come the torn edges of the hole: the same pieces, most of them inside of the ceiling
for a, b, z, turn, pitch, roll, s in ((440, -46, 88, 4, 40, 11, 0.96), (462, 74, 56, 78, -24, 12, 0.74), (378, 70, 232, 8, -24, -6, 0.56),
                                      (330, -70, 281, 85, 0, 0, 0.62), (330, 30, 282, 100, 0, 0, 0.5), (532, 66, 281, 95, 0, 0, 0.6), (530, -58, 282, 80, 0, 0, 0.55)):
    for mesh in ('SM_Cave_Slab', 'SM_Cave_Slab_Bars'):
        p.add('Corridor/Fallen', mesh, *beside(a, b), z, yaw=45 + turn, pitch=pitch, roll=roll, scale=(s, s, s))
for a, b, turn, s in ((382, 8, 20, 0.95), (500, 12, 205, 0.9)):
    p.add('Corridor/Fallen', 'SM_Rubble', *beside(a, b), 0, yaw=turn, scale=(s, s, s))
for a, b, turn, s in ((306, -84, 20, 1.0), (300, 66, 200, 0.7), (556, -84, 250, 1.1)):
    p.rows('Corridor/Fallen', rp.thing('SM_Stones', *beside(a, b), 0, turn, scale=(s, s, s)))
p.add('Corridor/Fallen', 'SM_Rebar', *beside(296, 12), 0, yaw=70)
p.turned(CLIP, *beside((CAVE[0] + CAVE[1]) / 2, 0), 262, 176, 244, 262, 45)
p.wall_lamp('Cave', *beside(556, -112), 196, 135, 5, 520, 90, high=0.8, color=COLD)          # small, because without shadows it would shine through the slabs
p.haze('Cell_Cave', *beside(498, 6), 176, 105, 105, 95, (0.024, 0.032, 0.042), noise=-1.2, yaw=45)

ta, tb = 425, KIT_DEEP - 62                             # the table, with its long side along the wall
p.rows('Kitchen/Things', rp.thing('SM_Table_Folding', *beside(ta, tb), 0, 135))
for name, a, b, turn in (('SM_Plate', -8, -8, 30), ('SM_Kettle', 34, 6, 200), ('SM_Radio', -40, 10, -50), ('SM_Candle', 6, 17, 0)):
    p.rows('Kitchen/Things', rp.thing(name, *beside(ta + a, tb + b), 74, turn))
p.add('Kitchen/Things', 'SM_Cup', *beside(ta + 12, tb - 14), 74, yaw=80)
p.rows('Kitchen/Things', rp.thing('SM_Chair_Wood', *beside(ta - 26, tb - 78), 0, 152))
p.rows('Kitchen/Things', rp.thing('SM_Stool', *beside(ta + 98, tb + 18), 0, 20))
p.rows('Kitchen/Things', rp.thing('SM_Books', *beside(ta + 98, tb + 18), 45, 60))
p.rows('Kitchen/Things', rp.thing('SM_Crate_Wood', *beside(128, KIT_DEEP - 42), 0, 48))
p.rows('Kitchen/Things', rp.thing('SM_Crate_Wood', *beside(124, KIT_DEEP - 46), 38, 62))
p.rows('Kitchen/Things', rp.thing('SM_Jerrycan', *beside(196, KIT_DEEP - 34), 0, 120))
p.rows('Kitchen/Things', rp.thing('SM_Bucket_Tall', *beside(232, KIT_DEEP - 48), 0, 0))
p.rows('Kitchen/Things', rp.thing('SM_Coat', *beside(KIT0 + 1, 470), 178, 45))
p.rows('Kitchen/Things', rp.thing('SM_Boots', *beside(KIT0 + 26, 474), 0, 38))
rope0, rope1 = beside(KIT1 - 2, 385), beside(560, KIT_DEEP - 2)         # washing on a line
line_yaw, line_long = math.degrees(math.atan2(rope1[1] - rope0[1], rope1[0] - rope0[0])), math.dist(rope0, rope1)
for k in (0, 1):                        # it hangs through where the cloth is
    q = (rope0, rope1)[k]
    p.single(f'Cell_Line_{k}', 'SM_Cable', *q, 238, line_yaw + 180 * k, pitch=-math.degrees(math.atan2(11, line_long / 2)), scale=(math.hypot(line_long / 2, 11) / 1000, 0.22, 0.22), folder='Kitchen')      # alone, so that it throws no shadow: that looked like a second, thicker line
p.single('Cell_Washing', 'SM_Cell_Cloth', *(rope0[k] + (rope1[k] - rope0[k]) * 0.5 for k in (0, 1)), 228, line_yaw + 90, material='M_Cell_Linen', folder='Kitchen', only_seen=False)
p.add('Kitchen/Things', 'SM_Cell_Shelf', *beside(KIT1 - 1, 252), 0, yaw=225, collide=True)
tins('Kitchen', *beside(KIT1 - 1, 252), 225, 7)
# The first lamp of the trail (on_trail() in place_lib.py): it comes on when somebody walks in. Before that a little pale light shows where the doorway is
arm, glow = rp.bracket_lamp(*beside(ta, KIT_DEEP - 25), 226, -45, 62)
p.rows('Kitchen/Lamp', [row for row in arm if row[0] != 'SM_Lamp_Cage_Glow'])
p.on_trail('Kitchen', 'SM_Lamp_Trail_Cage', next(row for row in arm if row[0] == 'SM_Lamp_Cage_Glow')[1:4], (*glow[:2], glow[2] - 32), 12, 1000, yaw=-45, pitch=-90, shadows=True, trail='Kitchen', reach=640)
p.trail_zones['Kitchen'] = ['Here_cell_0', 'Here_cell_1']
p.lamp('Cell_Kitchen_Soft', *beside(330, 300), 210, 1.3, 800, strip=0, color=COLD)

# --- The corridor --------------------------------------------------------------------------------------

H2 = 30                                 # the second leg goes there, and the room with the model lies along it
c30, s30 = math.cos(math.radians(H2)), math.sin(math.radians(H2))


def model(a, b):
    """`a` along the second leg from the wall of the room with the model, `b` to the right of its middle."""
    return way[1][0] + c30 * (BEFORE + a) - s30 * b, way[1][1] + s30 * (BEFORE + a) + c30 * b


p.rows('Corridor/Vault', rp.curve([(*beside(PART, 0), 0.0), way[1], (*model(0, 0), 0.0)], 'vault'))
p.rows('Corridor/Vault', rp.curve([(*model(DEEP, 0), 0.0), way[2], lower], 'vault'))
p.rows('Corridor/Low', rp.curve([lower, way[3], (DOOR[0] - (BACK - 10000), DOOR[1], 0)], 'corridor', ribs=300))
h = 15                                  # direction at `lower`
cx, cy = math.cos(math.radians(h)), math.sin(math.radians(h))


def across(group, along, y, top, length, width, thick, collide=True):
    """A block at `lower`, turned with the corridor. `y` to the right of its middle."""
    p.turned(group, lower[0] + cx * along - cy * y, lower[1] + cy * along + cx * y, top, length, width, thick, h, collide=collide)


for side in (-1, 1):                    # the collar where it gets lower
    across('Corridor/Collar', 0, side * 145, 330, 46, 54, 330)
across('Corridor/Collar', 0, 0, 330, 44, 236, 74)
for x, y, z in ((way[0][0] - 25 * c45, way[0][1] - 25 * c45, 0),):      # and where it leaves the room
    for side in (-1, 1):
        p.turned('Corridor/Collar', x - c45 * side * 160, y + c45 * side * 160, 400, 90, 84, 400, 45)
    p.turned('Corridor/Collar', x, y, 420, 90, 400, 124, 45)
    p.turned('Corridor/Collar', x, y, -0.5, 130, 330, 40, 45)
for b in (-160, 160):                   # and where it goes on as a vault
    cut('Corridor/Collar', PART - 26, PART + 26, b - 40, b + 40, 0, 380)
cut('Corridor/Collar', PART - 25, PART + 25, -120, 120, 262, 379)

# Somebody has counted the days here, first over there, then on this side, up to the last one
for a, b, mesh in ((-616, 147.2, 'SM_Cell_Days'), (-205, 147.2, 'SM_Cell_Days'), (-616, -147.2, 'SM_Cell_Days'), (-205, -147.2, 'SM_Cell_Days_Last')):
    p.add('Corridor/Days', mesh, *model(a, b), 0, yaw=H2 + (90 if b < 0 else -90))
NEXT = -205 + 59.4                      # along the wall: where the next stroke belongs, the fourth of the last group
p.rows('Corridor/Days', rp.thing('SM_Crate_Wood', *model(NEXT - 14, -118), 30.4, H2 + 86, 180, scale=(0.9, 0.9, 0.8)))
p.rows('Corridor/Days', rp.thing('SM_Candle', *model(NEXT - 30, -124), 30.4, 0))
# One stroke is one round. The chalk is dead until the player has something to count
stroke = p.spawn(unreal.StratumLightRow, 'Cell_Stroke', f'{p.tag}/Mechanisms', *model(NEXT, -147.2), 94)
p.put(stroke, lamp_mesh=p.mesh('SM_Cell_Stroke'), interval=0.045, thud=False, power_sound='Chalk_Stroke', max_lights=0,
      lamps=[unreal.Transform(location=[c30 * 0.05 * i, s30 * 0.05 * i, 4.0 - 0.83 * i], rotation=unreal.Rotator(roll=0, pitch=0, yaw=H2 + 90), scale=[1, 0.82 + 0.12 * (i % 3) - (0.35 if i == 9 else 0), 0.9]) for i in range(10)])
chalk = p.spawn(unreal.StratumControl, 'Cell_Chalk', f'{p.tag}/Mechanisms', *model(NEXT + 4, -112), 30.4, H2 + 24, 90)
chalk.get_editor_property('mesh').set_static_mesh(p.mesh('SM_Cell_Chalk'))
p.put(chalk, once=True, worked_sound='None', denied_sound='None')
p.link(chalk, effects=effects([(L('Cell_Stroke'), ACT.POWER_ON, 0.0)]), after=[L('Lever_Ring')])

# --- The room with the model. Its floor lies lower, so one looks into the model from the height of the first door in it, and goes down around it ----------------------

HALF, PIT, CEILING, G0, G1 = 440, -240, 390, 200, 1000              # half its width, floor, ceiling, and the galleries: up to G0 and from G1 on
AT, TURNED = (650, 10), H2 - 150        # the model. Its two walls are those one looks at when one comes in
STEPS, TREAD = 14, 28


def deep(group, a0, a1, b0, b1, z0, z1, collide=True):
    p.turned(group, *model((a0 + a1) / 2, (b0 + b1) / 2), z1, a1 - a0, b1 - b0, z1 - z0, H2, collide=collide)


deep('Model/Room', 0, G0, -HALF - 30, HALF + 30, PIT - 40, 0)
deep('Model/Room', G1, DEEP, -HALF - 30, HALF + 30, PIT - 40, 0)
deep('Model/Room', G0, G1, -HALF - 30, HALF + 30, PIT - 40, PIT)
deep('Model/Room', -40, DEEP + 40, -HALF - 60, HALF + 60, CEILING, CEILING + 40)
for a0, a1 in ((0, 36), (DEEP - 36, DEEP)):
    for b0, b1, z0 in ((-HALF - 30, -118, 0), (118, HALF + 30, 0), (-118, 118, 262)):
        deep('Model/Room', a0, a1, b0, b1, z0, CEILING)
    for b0, b1, z0, z1 in ((-134, -112, 0, 278), (112, 134, 0, 278), (-134, 134, 254, 280)):        # frames of iron
        deep('Model/Frames', a0 - 5, a1 + 5, b0, b1, z0, z1, collide=False)
for side in (-1, 1):                    # the long walls
    for i, name in enumerate(('SM_Wall_Shaft_A', 'SM_Wall_Shaft_C') if side < 0 else ('SM_Wall_Shaft_B', 'SM_Wall_Shaft_A')):
        p.add('Model/Walls', name, *model(300 + 600 * i, side * (HALF + 26)), PIT - 10, yaw=H2 - 90 * side, scale=(0.45, 0.604, 0.66))
    p.turned(CLIP, *model(DEEP / 2, side * (HALF + 22)), CEILING, DEEP, 44, CEILING - PIT, H2)
for a in (G0 + 20, 470, 730, G1 - 20):
    deep('Model/Beams', a - 17, a + 17, -HALF - 10, HALF + 10, CEILING - 42, CEILING, collide=False)
for b, z, thick in ((-HALF + 22, CEILING - 66, 11), (-HALF + 24, CEILING - 96, 7), (HALF - 20, CEILING - 70, 9)):
    p.turned('Model/Pipes', *model(DEEP / 2, b), z + thick, DEEP - 72, thick * 2, thick * 2, H2, collide=False)


def steps(first, way, b):
    """Down from `first` in the direction `way`, 150 wide. One walks on a slope that touches their edges."""
    long, high = STEPS * TREAD, -PIT
    for i in range(STEPS - 1):
        a = sorted((first + way * TREAD * i, first + way * TREAD * (i + 1)))
        deep('Model/Steps', *a, b - 75, b + 75, PIT, -high / STEPS * (i + 1), collide=False)
    slope = math.degrees(math.atan2(high, long))
    p.turned(CLIP, *model(first + way * long / 2, b), PIT / 2, math.hypot(long, high), 150, 16, H2, pitch=-way * slope)
    inner = b - math.copysign(80, b)
    for h in (38, 74, 110):             # the railing beside them
        p.turned('Model/Rail', *model(first + way * long / 2, inner), PIT / 2 + h, math.hypot(long, high), 5, 5, H2, pitch=-way * slope, collide=False)
        p.turned('Model/Rail', *model(first - way * 5.75, inner), h + 0.8, 13.5, 6.4, 7.2, H2, collide=False)     # a sleeve around its end and the corner of the railing above
    for i in range(4):
        a = first + way * (8 + (long - 8) * i / 3)
        last = i == 3                   # the lowest one closes the ends of all three bars
        p.turned('Model/Rail', *model(a, inner), (111 if last else 108) - high * abs(a - first) / long, *((6, 6) if last else (4, 4)), 121 if last else 118, H2, collide=False)
    p.turned(CLIP, *model(first + way * long / 2, inner), PIT / 2 + 110, math.hypot(long, high), 10, 110, H2, pitch=-way * slope)


DOWN, UP = -HALF + 75, HALF - 75
steps(G0, 1, DOWN)
steps(G1, -1, UP)
p.rail('Model/Rail', *model(G0 - 8, DOWN + 80), *model(G0 - 8, HALF - 4), 0)
p.rail('Model/Rail', *model(G1 + 8, -HALF + 4), *model(G1 + 8, UP - 80), 0)

for name in ('SM_Cell_Model', 'SM_Cell_Model_Metal', 'SM_Cell_Model_Thread', 'SM_Cell_Model_Warm', 'SM_Cell_Model_Cold'):
    p.add('Model/Model', name, *model(*AT), PIT, yaw=TURNED, collide=name == 'SM_Cell_Model')
p.add('Model/Things', 'SM_Cell_Ladder', *model(AT[0] + 60, AT[1] - 196), PIT, yaw=H2 + 96, collide=True)
# A lamp lies on the floor in front of it and throws its shadow on the walls. A weak cold one inside of it, where out there the mist shines
low = model(AT[0] - 222, AT[1] - 96)
p.rows('Model/Things', rp.thing('SM_Crate_Wood', *low, PIT + 26.6, H2 + 20, 180, scale=(0.7, 0.7, 0.7)))
p.rows('Model/Lamp', [(name, *low, PIT + 28, H2 + 30, 58, (1, 1, 1), False) for name in ('SM_Lamp_Cage', 'SM_Lamp_Cage_Glow')])
p.light_area(p.lamp('Cell_Model', *model(AT[0] - 212, AT[1] - 90), PIT + 58, 26, 1300, shadows=True, strip=0), ['Here_cell_1', 'Here_cell_2'])
p.lamp('Cell_Model_Mist', *model(AT[0] + 20, AT[1]), PIT + 52, 3.5, 330, strip=0, color=COLD)
p.wall_lamp('Model_Out', *model(DEEP - 90, -196), 206, H2 + 180, 6, 900, 90, high=0.8, trail=True, reach=560)

# A string of bulbs from the model once around the room, one for every place behind the first door. Each burns once the player got there: the first time all of them are dark, on the way home all of them burn
BEGIN = ('Rim', 'Power', 'Crane', 'Deep', 'Pit', 'Wheel', 'Leaning', 'Yard', 'Drain', 'Lake', 'Spiral', 'Fans', 'Seam', 'Rift', 'Dawn', 'Mist', 'Stacks', 'Chain', 'Center', 'Rise', 'Ring')        # their first spheres
if len(BEGIN) != len(strata.ORDER) - 1:
    p.problems.append(f'{len(BEGIN)} bulbs around the model for {len(strata.ORDER) - 1} places')
for name in ('SM_Home_String', 'SM_Home_Thread'):
    p.add('Model/Lamp', name, *model(0, 0), 0, yaw=H2)
string = p.spawn(unreal.StratumPlaceLights, 'Cell_Places', f'{p.tag}/Light', *model(0, 0), 0, H2)
p.put(string, mesh=p.mesh('SM_Home_Bulb'), bulbs=[unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=0, pitch=0, yaw=yaw)) for x, y, z, yaw in home_kit.bulbs(len(BEGIN))],
      intensity=3.2, light_at=unreal.Vector(600, 0, 250), radius=900.0)
p.link(string, spheres=[L(f'Sphere_{name}') for name in BEGIN], last=L('Lever_Ring'))
p.light_area(string, ['Here_cell_1', 'Here_cell_2'])

# Where they drew before they built, below the gallery one comes from
bench = 60
p.rows('Model/Things', rp.thing('SM_Table_Folding', *model(G0 + 34, bench), PIT, H2))
for i, name in enumerate(('SM_Cell_Drawings', 'SM_Cell_Drawings_Lines')):
    p.add('Model/Things', name, *model(G0 + 0.6, bench + 12), PIT + 158, yaw=H2)
for name, a, b, turn in (('SM_Toolbox_Open', 34, -32, 80), ('SM_Books', 34, 30, 20), ('SM_Candle', 22, 8, 0)):
    p.rows('Model/Things', rp.thing(name, *model(G0 + a, bench + b), PIT + 74, H2 + turn))
p.add('Model/Things', 'SM_Cup', *model(G0 + 46, bench - 2), PIT + 74, yaw=20)
p.rows('Model/Things', rp.thing('SM_Stool', *model(G0 + 76, bench - 74), PIT, 0))
p.rows('Model/Things', rp.thing('SM_Crate_Wood', *model(G0 + 26, bench + 122), PIT + 38, H2 + 4, 180))
p.rows('Model/Things', rp.thing('SM_Crate_Plastic', *model(G0 + 24, bench + 176), PIT, H2 - 8))
p.rows('Model/Things', rp.thing('SM_Paper_Boat', *model(G0 + 26, bench + 122), PIT + 38, H2 + 60))

# Behind it, the place where they caught what drips from the ceiling
W0 = DEEP + 330
for name, a, b, turn in (('SM_Bucket_Tall', 6, -72, 20), ('SM_Bucket_Dented', -46, -104, 70), ('SM_Jerrycan', 62, -124, 2), ('SM_Jerrycan', 84, -122, -6), ('SM_Jerrycan', 107, -124, 5), ('SM_Jerrycan', 130, -121, -2),
                         ('SM_Jerrycan', 152, -124, 0), ('SM_Hose_Coil', -118, -104, 10), ('SM_Crate_Plastic', 196, -112, 86)):
    p.rows('Corridor/Water', rp.thing(name, *model(W0 + a, b), 0, H2 + turn))
p.add('Corridor/Water', 'SM_Bucket', *model(W0 + 60, -78), 0, yaw=0)
p.sound('Cell_Drip', 'Cistern_Loop', *model(W0, -70), 60, 0.22, 700, 1.25)

# Lamps that come on when somebody walks past: one opposite the days, one where they caught the water, then every 6 m. At the end a white one, that is where the corridor leads
p.wall_lamp('Bend', *model(-420, 90), 190, H2 - 90, 13, 1000, 90, high=0.8, trail=True)
p.wall_lamp('Water', *model(DEEP + 330, 90), 196, H2 - 90, 7, 1000, 90, high=0.8, trail=True)
p.wall_lamp('Turn', way[2][0] + 150 * cx + 50 * cy, way[2][1] + 150 * cy - 50 * cx, 196, h + 90, 8, 1000, 90, high=0.8, trail=True)
p.wall_lamp('Low_1', lower[0] + 330 * cx + 50 * cy, lower[1] + 330 * cy - 50 * cx, 205, h + 90, 7, 900, 90, high=0.8, trail=True)
p.wall_lamp('Low_2', way[3][0] + 300, way[3][1] + 60, 205, -90, 7, 900, 90, high=0.8, trail=True)
# These are dead until the lamps have come home. Then nothing in the corridor is dark any more
p.light_area(p.light_row('Row_Home', [(*model(-420, -90), 190, H2 + 90), (*model(-740, -90), 190, H2 + 90), (*model(330, HALF - 60), 176, H2 - 90), (*model(DEEP + 330, -90), 196, H2 + 90),
                                      (lower[0] + cx * 210 + cy * 50, lower[1] + cy * 210 - cx * 50, 205, h + 90), (DOOR[0] - 700, DOOR[1] + 60, 205, -90)],
                         length=90, high=0.8, interval=0.0, thud=False, max_lights=6, light_intensity=5.0, light_radius=1000.0), ['Here_cell_0', 'Here_cell_1', 'Here_cell_2'])
p.wall_lamp('Door', DOOR[0] - 420, DOOR[1] + 60, 205, -90, 4, 1000, 90, high=0.8, color=COLD)          # no shadows: they would be drawn in every view of the shaft
for k, off in enumerate((-92, -80, -70)):         # cables along the ceiling of the low part, to the door
    x0, x1 = DOOR[0] - (BACK - 10000) - 700, DOOR[0] - (BACK - 10000)
    p.add('Corridor/Cables', 'SM_Cable', x0, DOOR[1] + off, 252 - k, scale=((x1 - x0) / 1000, 0.55, 0.55))

# A slit in the wall, and in front of it the stool of somebody who has looked out often. What one sees there is real, see behind_the_slit().
# The wall of the corridor there is one block with the slit cut into it
SLIT = (-10560, 128, 104, 176)          # x, width, from, to
wall_y = DOOR[1] + 120
p.cut_block('Corridor/Low', (SLIT[0], wall_y + 20, 130), SLIT[1], 60, SLIT[2], SLIT[3])
for x0, x1, z0, z1 in ((-74, 74, SLIT[2] - 9, SLIT[2]), (-74, 74, SLIT[3], SLIT[3] + 9), (-74, -64, SLIT[2], SLIT[3]), (64, 74, SLIT[2], SLIT[3])):      # its frame
    p.block('Corridor/Frames', SLIT[0] + x0, SLIT[0] + x1, wall_y - (12 if z1 == SLIT[2] else 4), wall_y + 20, z0, z1, collide=False)
p.rows('Corridor/Watch', rp.thing('SM_Stool', SLIT[0] + 16, wall_y - 44, 0, 25))
p.rows('Corridor/Watch', rp.thing('SM_Blankets', SLIT[0] + 16, wall_y - 44, 45, 65, scale=(0.8, 0.8, 0.5)))
p.add('Corridor/Watch', 'SM_Cup', SLIT[0] - 40, wall_y - 4, SLIT[2], yaw=200)
p.rows('Corridor/Watch', rp.thing('SM_Candle', SLIT[0] + 47, wall_y + 7, SLIT[2], 0))
p.rows('Corridor/Watch', rp.thing('SM_Crate_Wood', SLIT[0] - 66, wall_y - 32, 0, 95, scale=(0.8, 0.8, 0.7)))
p.sound('Cell_Slit', 'Cavern_Loop', -10540, 900, 150, 0.4, 1500, 0.7)


def behind_the_slit():
    """The back of the tank from place_rim.py, which stands right there: 13 m away, half buried in the wall of the shaft on the left. Right of it a hall goes 43 m back and 50 m down.
    On the tank a ledge with a door and the only warm lamp, a bridge from there to the other wall, pipes and cables across, mist below. Nobody can get in here, so nothing is solid.
    Front to back: cables and pipes (3 to 9 m), the door (15 m), the bridge, a lantern on its rope (26 m), thick pipes and a second bridge in front of the pale back of the hall."""
    x0, x1, y0, y1, z0, z1 = -13200, -10104, wall_y + 48, 5000, -5000, 3600
    tx, ty, k, low, high = -10000, 3200, 1310 / 1200, -1000, 1500            # the tank, as TX, TY, K, LOW, HIGH in place_rim.py

    def on_tank(angle, reach=1310):
        return tx + reach * math.cos(math.radians(angle)), ty + reach * math.sin(math.radians(angle))

    def outer(rows):
        return [(n, tx + (x - tx) * k, ty + (y - ty) * k, z, yaw, pitch, (s[0] * k, s[1] * k, s[2]), False) for n, x, y, z, yaw, pitch, s, _ in rows]

    def box(group, *where):
        p.block(f'Gap/{group}', *where, collide=False)

    def line(group, a, b, mesh, wide):
        """A cable or pipe (radius `wide`) from a to b."""
        yaw, pitch = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2])))
        if mesh == 'SM_Cable':
            p.add(f'Gap/{group}', mesh, *a, yaw=yaw, pitch=pitch, scale=(math.dist(a, b) / 1000, wide / 6, wide / 6))
        else:
            p.add(f'Gap/{group}', mesh, *a, yaw=yaw, pitch=pitch - 90, scale=(wide / 60, wide / 60, math.dist(a, b) / 1000))

    def hanging(group, a, b, sag, wide, n=10):
        at = [[a[i] + (b[i] - a[i]) * j / n - (4 * sag * j / n * (1 - j / n) if i == 2 else 0) for i in range(3)] for j in range(n + 1)]
        for j in range(n):
            line(group, at[j], at[j + 1], 'SM_Cable', wide)

    # The shell, closed on all sides: panels where light falls, plain blocks where it stays dark
    for i in range(3):
        for j, z in enumerate((-3000, -1000, 1000)):
            p.add('Gap/Walls', f'SM_Wall_{"ACB"[(i + 2 * j) % 3]}', x0, y0 - 28 + 1453 * (i + 0.5), z, yaw=0, scale=(1.6, 1.456, 2.0))
            if not i:
                p.add('Gap/Walls', f'SM_Wall_{"BAC"[j]}', x0 + 735, y1, z, yaw=-90, scale=(1.6, 1.47, 2.0))
    for z, name in ((-1000, 'B'), (0, 'A')):
        p.add('Gap/Walls', f'SM_Wall_{name}', x1 - 18, 1285, z, yaw=180, scale=(1, 1.24, 1))
    box('Shell', x0 - 160, x0, y0 - 28, y1 + 60, z0, -3000)
    box('Shell', x0 - 160, x0, y0 - 28, y1 + 60, 3000, z1)
    box('Shell', x0 + 1470, x1, y1, y1 + 60, z0, z1)
    box('Shell', x0, x0 + 1470, y1, y1 + 60, z0, -3000)
    box('Shell', x0, x0 + 1470, y1, y1 + 60, 3000, z1)
    box('Shell', x1 - 16, x1, y0 - 28, y1, z0, low)
    box('Shell', x1 - 16, x1, y0 - 28, y1, 2060, z1)
    box('Shell', x1 - 16, x1, y0 - 28, 1961, 1000, 2060)                         # up to the recess above the tank
    box('Shell', x1 - 16, x1, 4500, y1, low, 2060)
    box('Shell', x0 - 160, x1, y0 - 28, y0, 300, z1)                          # the side with the slit, around the corridor
    box('Shell', x0 - 160, x1, y0 - 28, y0, z0, -40)
    box('Shell', x0 - 160, -11112, y0 - 20, y0, -40, 300)
    box('Shell', x0 - 160, x1, y0 - 28, y1 + 60, z0 - 60, z0)
    box('Shell', x0 - 160, x1, y0 - 28, y1 + 60, z1, z1 + 60)

    # The tank. place_rim.py has its outside from 255 degrees on, where the shaft sees it
    ledge = -350
    opening, frame = rp.door(12, 236, z=ledge - low, x=tx, y=ty, base=low, side='Out')
    door = (opening[0] + opening[1]) / 2
    p.rows('Gap/Tank', outer(rp.round_room(12, high - low, [opening], tx, ty, low, side='Out', seed=5, sectors=range(12, 17))))
    for z in (low + 60, -180, 820, high - 30):
        p.ring_of_blocks('Gap/Hoops', tx, ty, z + 20, 1352, 34, 40, 36, lambda a: abs(rp.wrapped(a)) <= 95 or (z == -180 and abs(a - door) < 14))
    p.ring_of_blocks('Gap/Collar', tx, ty, low - 4, 1475, 450, 180, 24, lambda a: not 100 < a < 258)              # it stands on a collar, and that on legs that go down into the mist
    box('Collar', -10420, x1 - 4, 1850, 2650, low - 180, low - 6)
    for a in (187, 217, 247):
        x, y = on_tank(a, 1480)
        p.turned('Gap/Collar', x, y, low - 150, 240, 170, low - 150 - z0, a, collide=False)
        for z in (-1900, -2900, -3900):
            p.turned('Gap/Collar', x, y, z, 290, 220, 70, a, collide=False)
    for a, r in ((205, 26), (209, 15), (249, 32), (253, 12)):
        for z in range(low, high, 1250):
            p.add('Gap/Pipes', 'SM_Pipe', *on_tank(a, 1378 + r), z, yaw=a, scale=(r / 60, r / 60, 1.25))

    # The ledge, its door, and the ladder that goes on from there
    p.rows('Gap/Ledge', outer(rp.ring_ledge(12, ledge, 195, 255, [(195, 206)], tx, ty, side='Out')))
    p.rows('Gap/Door', outer(frame))
    p.turned('Gap/Door', *on_tank(door, 1310), ledge + 296, 12, 292, 296, door, collide=False)
    for h in (70, 150, 230):
        p.turned('Gap/Door', *on_tank(door, 1319), ledge + h, 10, 258, 12, door, collide=False)
    cx, cy = math.cos(math.radians(222)), math.sin(math.radians(222))
    for side in (-24, 24):
        x, y = on_tank(222, 1402)
        p.turned('Gap/Ladder', x - cy * side, y + cx * side, high + 60, 6, 6, high + 60 - ledge, 222, collide=False)
    for i in range(46):
        p.turned('Gap/Ladder', *on_tank(222, 1402), ledge + 40 + 41 * i, 4, 46, 4, 222, collide=False)
    # White: nobody has been there
    at = rp.bracket_lamp(*on_tank(227, 1340), ledge + 330, 227, 100)[1]
    p.light_area(p.bracket_lamp('Gap/Lamps', 'Gap_Door', *on_tank(227, 1340), ledge + 330, 227, 100, 13, 1300, color=COLD), ['Here_cell_2'])
    p.haze('Cell_Gap_Door', at[0] - 30, at[1] - 30, at[2] - 6, 230, 230, 170, (0.016, 0.022, 0.030), noise=-1.6)

    def bridge(name, x, y, z, yaw, long, wide, n):
        """Walkways on a lattice, from one end along yaw."""
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for i in range(n):
            u = long / n * i
            p.add(f'Gap/{name}', 'SM_Walkway', x + c * u, y + s * u, z, yaw=yaw, scale=(long / n / 1000, wide / 400, 1))
            p.add(f'Gap/{name}', 'SM_Truss', x + c * u, y + s * u, z - 124, yaw=yaw, scale=(long / n / 1000, wide / 400, 0.6))

    bridge('Bridge', -11430, 2700, ledge - 6, 180, 1800, 220, 2)               # from the ledge to the other wall
    bridge('Bridge', -13180, 4330, 930, 0, 2400, 300, 2)                        # behind the tank
    bridge('Bridge', -13180, 1500, -1900, 0, 3070, 300, 3)                     # deep below, right across

    # What runs through the hall. The thick ones stand in front of the pale back wall
    for x, y, r in ((-12620, 3420, 170), (-12180, 4560, 120), (-12960, 2250, 70), (-12960, 2080, 40)):
        for z in range(z0, z1, 1720):
            p.add('Gap/Pipes', 'SM_Pipe', x, y, z, yaw=20, scale=(r / 60, r / 60, 1.72))
            p.turned('Gap/Pipes', x, y, z + 60, 2.5 * r, 2.5 * r, 46, 20, collide=False)
    for x, y, r in ((-11180, 1010, 24), (-11120, 1050, 11), (-10250, 1120, 17)):            # close to the slit
        for z in range(-2000, 2000, 1000):
            p.add('Gap/Pipes', 'SM_Pipe', x, y, z, yaw=0, scale=(r / 60, r / 60, 1.0))
            if x < -11150 or x > -10300:
                p.turned('Gap/Pipes', x - 25, y, z + 512, 110, 2.6 * r, 16, 0, collide=False)
    line('Pipes', (x1 - 10, 1330, 470), (x0 + 10, 2050, 640), 'SM_Pipe', 42)
    line('Pipes', (x1 - 10, 1450, 500), (x0 + 10, 2170, 670), 'SM_Pipe', 20)
    line('Pipes', (x1 - 10, 1700, -900), (x0 + 10, 1300, -760), 'SM_Pipe', 55)
    hanging('Cables', (x1 - 20, 1720, 760), (x0 + 30, 1380, 560), 420, 4.5)
    hanging('Cables', (x1 - 20, 1660, 720), (x0 + 30, 1560, 610), 540, 3)
    hanging('Cables', (-11000, 2230, 1420), (x0 + 30, 3000, 900), 620, 5)
    hanging('Cables', (-11100, 2330, 1420), (x0 + 30, 3250, 1300), 380, 3.5)
    hanging('Cables', (x1 - 20, 1500, -200), (x0 + 30, 2500, -900), 500, 6)

    # Small lamps far away, nothing but their glass, and a lantern that somebody lets down on a rope
    for x, y, z, yaw, wide in ((x0 + 78, 1750, -1720, 0, 0.12), (x0 + 78, 2900, 1180, 0, 0.12), (x0 + 78, 4100, -900, 0, 0.12), (x0 + 78, 3300, -2300, 0, 0.12),
                               (-12500, y1 - 78, 1130, -90, 0.14), (-12900, y1 - 78, -1500, -90, 0.12), (-11990, y1 - 78, -420, -90, 0.12)):
        p.add('Gap/Lamps', 'SM_LightStrip', x, y, z, yaw=yaw, scale=(1, wide, 0.9))
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        p.turned('Gap/Lamps', x - 24 * c, y - 24 * s, z + 34, 50, 400 * wide + 24, 10, yaw, collide=False)
    p.drifter('Cell_Lantern', 'SM_Lamp_Cage_Glow', -11760, 2990, 1500, travel=(0, 0, -2700), speed=24, phase=0.35, scale=(1.7, 1.7, 1.7), rotation=unreal.Rotator(roll=0, pitch=-90, yaw=0))
    p.turned('Gap/Lamps', -11760, 2990, z1, 2.4, 2.4, z1 + 1250, 0, collide=False)

    # Cold light down the other wall, so that everything in front of it is a black shape. Mist in the depth and at the back
    p.add('Gap/Lamps', 'SM_LightStrip', -11700, 4300, 1716, yaw=30, scale=(1, 0.5, 1))
    for u in (-70, 70):
        p.turned('Gap/Lamps', -11700 - 0.5 * u, 4300 + 0.866 * u, z1, 5, 5, z1 - 1726, 30, collide=False)
    p.light_area(p.spot('Cell_Gap_Back', -11700, 4300, 1700, (-13200, 3100, -900), 420, 3700, 62, 15, shadows=False, color=COLD), ['Here_cell_2'])
    p.light_area(p.haze('Cell_Gap_Deep', -11600, 2650, -1800, 1400, 1900, 1400, (0.024, 0.036, 0.049), noise=0.5, size=3.0), ['Here_cell_2'])
    p.light_area(p.haze('Cell_Gap_Far', -12250, 3900, 350, 860, 1000, 1900, (0.013, 0.019, 0.027), noise=0.35, size=2.5), ['Here_cell_2'])
    p.lamp('Cell_Slit', SLIT[0], wall_y + 88, 124, 0.16, 240, strip=0, color=COLD)          # the pale light that falls in: only as far as the frame, whose upper side was black


behind_the_slit()

# --- The first door, in the wall of the shaft ---------------------------------------------------------------

X0, X1 = DOOR[0] - 60, DOOR[0]
Y0, Y1 = DOOR[1] - 120, DOOR[1] + 120
for y0, y1, z0, z1 in ((-15, Y0, -5, 1005), (Y1, 1015, -5, 1005), (Y0, Y1, 290, 1005)):
    p.block('Front', X0, X1, y0, y1, z0, z1)
p.block('Front', X0 - 100, X1, Y0 - 60, Y1 + 60, -60, 0)            # threshold
p.block('Front/Slot', DOOR[0] - BACK + 10000 - 20, X0, Y0 - 160, Y0 - 6, -20, 640)          # the slot the door disappears in
p.block('Front/Slot', DOOR[0] - BACK + 10000 - 20, X0, Y1 + 6, Y1 + 160, -20, 640)
p.block('Front/Slot', DOOR[0] - BACK + 10000 - 60, DOOR[0] - BACK + 10000, Y0 - 160, Y1 + 160, 300, 640)
p.block('Front/Slot', DOOR[0] - BACK + 10000 - 60, X0, Y0 - 160, Y1 + 160, 640, 680)
p.add('Front', 'SM_Portal', DOOR[0], DOOR[1], 0, collide=True)
for y, r in ((60, 14), (110, 9), (800, 14), (852, 9), (884, 9)):       # what runs down the wall beside it
    p.add('Front/Pipes', 'SM_Pipe', X1 + r * 1.6, y, -5, yaw=0, scale=(r / 60, r / 60, 1.0), collide=True)
for z in (480, 720, 930):
    p.block('Front/Ribs', X1, X1 + 14, -15, 1015, z - 20, z + 20, collide=False)
p.door('Door_Cell', DOOR[0] - 110, DOOR[1], 0, 0, 240, 290, opens='control')
p.button('Button_Cell', DOOR[0] - 262, DOOR[1] - 120, 125, 90, [(L('Door_Cell'), ACT.MOVE_TO_END, 0)], once=True)

# --- The last lamps of the shaft, on the far wall below the ring. They go out when the player stands in the door, from below up to the ring, whose cold light stays ----------------

OUT, RING_Y, RING_Z = 255, *strata.RING[1:]                              # as in place_power.py, whose lamps come on later at the same places
column = [(10000 - OUT, RING_Y, -6850 + 950 * k, 180, 0) for k in (1, 4, 6, 9, 11, 14)]
around = []
for k in (11, 2, 8, 4):
    a = 270 - 30 * (k + 0.5)
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    around.append((10000 - 1285, RING_Y + 2440 * c, RING_Z + 2440 * s, 180, math.degrees(math.atan2(-c, s))))
for label, lamps, wide, glow_high, sound in (('Shaft_Last', column, 1.0, 1.0, 'Power_Down'), ('Shaft_Last_Ring', around, 0.72, 0.32, 'None')):
    x0, y0, z0 = lamps[0][0], RING_Y, 3000
    a = p.spawn(unreal.StratumLastLamps, label, f'{p.tag}/Light', x0, y0, z0)
    p.put(a, lamps=[unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(roll=roll, pitch=0, yaw=yaw), scale=[1, wide, 1]) for x, y, z, yaw, roll in lamps],
          glow_scale=unreal.Vector(1, 1, glow_high), brightness=0.7, interval=0.45, fade_time=1.1, sound=sound)
    a.get_editor_property('glass').set_static_mesh(p.mesh('SM_Shaft_Last'))
    a.get_editor_property('glow').set_static_mesh(p.mesh('SM_Shaft_Last_Glow'))
# Then the name of the game, once in every new game: it hangs in the middle of the shaft, below the ring, and turns to the door. Seen from there it is 33 degrees wide
FROM, NAME_AWAY, NAME_YAW, NAME_PITCH = (DOOR[0] + 160, DOOR[1], 165), 7300, 13.4, 17.0
nx, ny = (FROM[0] + NAME_AWAY * math.cos(math.radians(NAME_YAW)), FROM[1] + NAME_AWAY * math.sin(math.radians(NAME_YAW)))
nz = FROM[2] + NAME_AWAY * math.tan(math.radians(NAME_PITCH))
p.scenery.remove(p.single('Name', 'SM_Name', nx, ny, nz, NAME_YAW + 180, scale=(1, 1.3, 1.3), data=(0.0,), folder='Light'))         # always loaded, like what fades it
f = p.spawn(unreal.StratumFader, 'Name_Shown', f'{p.tag}/Light', nx, ny, nz)
p.put(f, data_index=0, time=11.0, start_sound='None', **{'from': 0.0, 'to': 1.0})          # as TIME in build_kit_name.py
p.link(f, target=L('Name'))
SHOWN = 0.7 + 0.45 * (len(column) + len(around)) + 0.4
# Its piece (NAME in Tools/make_music.py) begins under the last lamps that go out: the first note of the motif comes 2.6 s later, when the lowest line of the name has just come on
music = p.spawn(unreal.StratumMusicMoment, 'Name_Music', f'{p.tag}/Light', nx, ny, nz)
p.put(music, music='Music_Name', volume=1.0, delay=SHOWN - 1.7, fade_in=0.0, duck=0.6)
OUT_NOW = [(L('Shaft_Last'), ACT.POWER_OFF, 0.7), (L('Shaft_Last_Ring'), ACT.POWER_OFF, 0.7 + 0.45 * len(column)), (L('Name_Shown'), ACT.POWER_ON, SHOWN), (L('Name_Music'), ACT.POWER_ON, 0.0)]
p.trigger('Shaft_Dark', DOOR[0] - 90, DOOR[0] + 420, DOOR[1] - 420, DOOR[1] + 420, -60, 300, OUT_NOW, look_at='Shaft_Last', look_angle=38.0, look_patience=6.0)
p.trigger('Shaft_Dark_Late', DOOR[0] - 20, DOOR[0] + 900, DOOR[1] + 420, DOOR[1] + 1500, -60, 500, OUT_NOW)                 # whoever ran on without a look

# The end: the lamp burns again. An ending only counts from the moment its `door` is open, and that is the stool that comes with Lever_Ring
card = p.ending('Ending_6', RX - 620, RX + 620, RY - 620, RY + 620, -50, 400, 'Far below, the lamps are still going on.', delay=11.0, control=L('Cell_Cord'), long_delay=1.0e7)
p.link(card, door=L('Ring_Home_Stool'))

# --- Sound, zones, route ----------------------------------------------------------------------------------------

# The first minutes are never silent, or one looks for the mistake in the headset. The stove beside the bed, the wind in its pipe, the lamps, and behind the door a wind that one hears early
p.sound('Cell_Stove', 'Stove_Loop', *at(STOVE, 490), 60, 0.9, 2400)
p.sound('Cell_Chimney', 'Chimney_Loop', *at(STOVE, 520), 330, 0.85, 2800)
p.sound('Cell_Kitchen', 'Hum_Loop', *glow[:2], 230, 0.28, 800, 1.1)
p.sound('Cell_Cave', 'Chimney_Loop', *model(AT[0] + 60, AT[1]), 260, 0.7, 2600, 0.8)
p.sound('Cell_Bend', 'Hum_Loop', *model(-420, 90), 190, 0.3, 700, 0.95)
p.link(p.sound('Cell_Wind', 'Wind_Loop', DOOR[0] + 30, DOOR[1], 150, 0.9, 2400, closed_volume=0.34, closed_low_pass=850.0), door=L('Door_Cell'))
p.here(-16700, -14760, -3200, 1400, -420, 700, 'cell rooms')
p.here(-14760, -12900, -3200, 1400, -420, 700, 'cell model')
p.here(-12900, -9880, -3200, 1400, -420, 700, 'cell corridor')
p.mood('Inside', -16700, DOOR[0] - 130, -3200, 1500, -500, 800, priority=2, blend=2.0)

sx, sy = at(225, 200)
p.go('walk', sx, sy, 0)                 # the test begins at the first place of the route
p.go('sleep', 1.0)
p.go('shot', '01_Cell', 45, -4)
bx, by = at(BED, 440)
p.go('shot', '02_Bed', math.degrees(math.atan2(by - sy, bx - sx)), -14)
p.go('sleep', 13.0)
p.go('shot', '02b_Dark', 45, -4)
p.go('walk', *at(45, 420), 0)
p.go('walk', *beside(50, 0), 0)
p.go('shot', '03_CaveIn', 45, -4)
p.go('walk', *beside(205, 0), 0)
p.go('walk', *beside(210, 330), 0)
p.go('shot', '04_Kitchen', 92, -8)
p.go('walk', *beside(420, 390), 0)
p.go('walk', *beside(640, 330), 0)
p.go('walk', *beside(640, 0), 0)
p.go('walk', *way[1][:2], 0)
p.go('walk', *model(-740, 20), 0)
p.go('shot', '05_Corridor', 26, 0)
p.go('walk', *model(-330, 0), 0)
p.go('shot', '05b_Days', -42, -12)
p.go('walk', *model(0, 0), 0)
p.go('walk', *model(148, 0), 0)
p.go('shot', '05c_Model', 32, -12)
p.go('walk', *model(110, DOWN), 0)
p.go('walk', *model(G0 + 4, DOWN), 0)
p.go('walk', *model(G0 + STEPS * TREAD + 20, DOWN), PIT)
p.go('walk', *model(G0 + STEPS * TREAD + 30, -240), PIT)
p.go('walk', *model(430, -228), PIT)
p.go('walk', *model(345, -130), PIT)
p.go('shot', '05d_Below', 62, 24)
p.go('walk', *model(335, 40), PIT)
p.go('shot', '05e_Drawings', 200, -4)
p.go('walk', *model(350, 190), PIT)
p.go('walk', *model(470, 250), PIT)
p.go('walk', *model(560, UP), PIT)
p.go('walk', *model(G1 - STEPS * TREAD - 8, UP), PIT)
p.go('walk', *model(G1 + 6, UP), 0)
p.go('walk', *model(G1 + 100, UP), 0)
p.go('shot', '05f_FromAbove', 236, -16)
p.go('walk', *model(G1 + 100, 0), 0)
p.go('walk', *model(DEEP + 60, 0), 0)
p.go('shot', '05g_Water', 24, -8)
p.go('walk', *way[2][:2], 0)
p.go('walk', *way[3][:2], 0)
p.go('walk', DOOR[0] - 570, DOOR[1] - 30, 0)
p.go('shot', '06_Slit', 88, -4)
p.go('walk', DOOR[0] - 262, DOOR[1], 0)
p.go('use', 'Button_Cell')
p.go('wait', 'Door_Cell', 1)
p.go('shot', '07_FirstDoor', 0, 6)
p.go('walk', DOOR[0] - 40, DOOR[1], 0)
p.go('shot', '08_Shaft', 11, 16)
p.go('sleep', 9.0)
p.go('shot', '08a_Name', 11, 16)
p.go('sleep', 9.0)
p.go('shot', '08b_Dark', 11, 16)
p.go('walk', DOOR[0] + 160, DOOR[1], 0)

p.reflection('Cell_Room', RX, RY, 170, 900)
p.reflection('Cell_Model', *model(DEEP / 2, 0), 200, 1100)
p.reflection('Cell_Corridor', *way[2][:2], 140, 1500)
p.bench('401_Cell', sx, sy, 165, 45)
p.bench('402_Corridor', *way[1][:2], 165, 30)
p.bench('402b_Model', *model(148, 0), 165, 32, -12)
RESULT = p.finish()
RESULT['start'] = [round(v / 100, 2) for v in (sx, sy)]
