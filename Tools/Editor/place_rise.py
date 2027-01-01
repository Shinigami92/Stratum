"""Stratum 6, half a town on a platform that goes up 392 m along the front of the structure, with the planet beside it all the way. Units are cm, own coordinates: the origin is the
end of the pier of `blinds`, the planet lies along +X. The meshes of the town come from build_kit_rise.py, where every house stands is written there.

  Carrier_Rise    first mover. Lever_Towers of `blinds` calls it: the town comes up from 54 m below the pier and stops beside it. What moves is only the sill between pier and platform,
                  it stays there afterwards
  Rise_Town       second mover, hangs on the first one. The paving of the town, and everything else is attached to it. Lever_Rise on the highest roof sends it up into the ceiling

Way: along the street below house A -> stairs inside, over the street, out to its roof -> a jump to the row -> a bridge into house C -> its roof: Lever_Rise. The ride (109 s) is the
time for the way down: over the street to house D, down to the roof of B, down into the room with the chair, and out to the opening on the left. In the ceiling: the quay, Sphere_Rise,
up along the wall while the town sinks again without the player -> between the drums that hold it -> down to the train of `ring`.
Beside it: the gate in the hall of the drums, with a gangway out to the front (4b). There one looks back over all of stage 5. Needs build_kit_deep.py, build_kit_dawn.py, build_kit_mist.py
and build_kit_chain.py as well.
"""
import importlib
import math
import os
import random
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import country
import place_lib
import rope_lib
importlib.reload(country)
importlib.reload(place_lib)
importlib.reload(rope_lib)
import build_kit_rise as kit
import round_place as rp
import strata
for module in (kit, rp, strata):
    importlib.reload(module)        # an open editor would keep the old version
from place_lib import ACT, CLIP, COLD, L, WARM, quiet

p = place_lib.Place('rise')
r = p.rng

# --- Numbers --------------------------------------------------------------------------------------------------------

DEEP = 5400                                             # how far below the pier the town waits. All of it is placed down there
F = 39200                                               # floor in the ceiling
SPEED, SOFT = 400, 60.0
SLOW = (26800, 28000, 200)                              # it passes the other landing slowly
RIDE = 113.0                                            # s, a little more than the way takes (111.2)
UNDER = 37200                                           # the underside of the ceiling
TOP = F + 1900                                          # the ceiling of the hall the town stops in, its highest roof is at 1490
HX0, HX1, HY = -480, 3800, 1500                         # the hole
QUAY_Y, BACK_Y = 1414, 2200                             # the quay: its edge and the wall behind it
G = F + 500                                             # gallery
EXIT_X, EXIT_Y = 2000, 6000
WALL_X = -3300                                          # the front of the structure
TOWER_X, TOWER_Y, TOWER_WIDE = 500, 2080, 2620          # the towers: how far they come forward, where they begin on both sides
FOOT = {-1: 5200, 1: 9200}
TWIN = 15.0                                             # direction from the lever in which another town does the same
OTHER = (27250, 28500)                                  # the other landing, in the tower on the left. Nobody waits there


def wall(group, side, plane, u0, u1, z0, z1, holes=(), thick=100, skin=0.4, size=1000):
    """A wall whose face lies at `plane` and looks towards `side`. `holes`: (u0, u1, z0, z1). `skin`: how deep the panels stand out of its face, 0: none."""
    out, yaw = 1 if side[0] == '+' else -1, {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    us, column = sorted({u0, u1, *(u for h in holes for u in h[:2])}), 0
    for a, b in zip(us, us[1:]):
        at, nu = z0, max(1, round((b - a) / size))
        for low, high in sorted((h[2], h[3]) for h in holes if h[0] <= a and b <= h[1]) + [(z1, z1)]:
            if low - at > 1:
                q = sorted((plane - out * (6 if skin else 0), plane - out * thick))
                p.block(group, *((*q, a, b) if side[1] == 'x' else (a, b, *q)), at, low)
                if skin:
                    nz = max(1, round((low - at) / size))
                    for i in range(nu):
                        for k in range(nz):
                            u = a + (b - a) * (i + 0.5) / nu
                            r.choice('ABC')         # so that everything after it stays as it was
                            name, scale = rp.sand_wall(column + i, (b - a) / nu, (low - at) / nz, skin)
                            p.add(group + '_Skin', name, *((plane, u) if side[1] == 'x' else (u, plane)), at + (low - at) * k / nz, yaw=yaw, scale=scale, collide=True)
            at = max(at, high)
        column += nu


def pipes(group, side, plane, us, z0, z1, k=0.36, away=30):
    out, yaw = 1 if side[0] == '+' else -1, {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    for i, u in enumerate(us):
        s = k * (1, 0.6, 0.8)[i % 3]
        q = plane + out * away
        n = max(1, round((z1 - z0) / 1000))
        for j in range(n):
            p.add(group, 'SM_Pipe', *((q, u) if side[1] == 'x' else (u, q)), z0 + (z1 - z0) * j / n, yaw=yaw, scale=(s, s, (z1 - z0) / n / 1000))


# --- 1. The town. Placed 54 m below the pier, so every height here is the one it has beside it, minus DEEP ---------------------

# Old paint, so that the houses are not one lump. The one with the gate stays bare plaster like the hall it leads out of
COATS = {'Ground': 'M_Sand_Grey', 'House_Row': 'M_Sand_Red', 'House_High': 'M_Sand_White', 'House_Low': 'M_Sand_Blue', 'House_Back': 'M_Sand_Red'}
carrier = p.mover('Carrier_Rise', 'SM_Block', 7, 0, -DEEP - 7, (0, 0, DEEP), 300, sounds='weight', scale=(0.11, 2.5, 0.13), acceleration=45.0, sound_radius=12000.0, loop_volume=1.2,
                  start_sound='Structure_Groan_5')
town = p.mover('Rise_Town', 'SM_Rise_Ground', 0, 0, -DEEP, (0, 0, F), SPEED, sounds='weight', acceleration=SOFT, slow_parts=[SLOW, (F - 330, F, 95)], sound_radius=9000.0, loop_volume=0.8,
               start_sound='Structure_Groan_4')
p.attach(town, carrier)


def rides(a):
    """Goes with the town. Moving things must not touch the distance map of the scene. They throw shadows in the lamp that the player carries, all but glass, water, paint and what shines.
    Always written, on as well as off: what is in the level already is used again and keeps what nobody writes."""
    clear = any(word in str(a.get_actor_label()) for word in ('Panes', 'Lamps', 'Water', 'Tube', 'Paint'))
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        for key in ('affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
            c.set_editor_property(key, False)
        c.set_editor_property('cast_shadow', not clear)
    return p.attach(a, town)


for key in ('affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
    town.get_editor_property('moving_mesh').set_editor_property(key, False)
town.get_editor_property('moving_mesh').set_editor_property('cast_shadow', True)
town.get_editor_property('moving_mesh').set_material(0, place_lib.lib.load_asset(f'{place_lib.KIT}/{COATS["Ground"]}'))
for name in ('House_Gate', 'House_Row', 'House_High', 'House_Low', 'House_Back', 'Deck_Iron', 'Wood'):
    rides(p.single(f'Rise_{name}', f'SM_Rise_{name}', 0, 0, -DEEP, folder='Town', only_seen=False, material=COATS.get(name)))
for name in ('Panes', 'Lamps', 'Ropes', 'Paint_Blue', 'Paint_Green'):
    rides(p.single(f'Rise_{name}', f'SM_Rise_{name}', 0, 0, -DEEP, folder='Town'))
x, y, z, yaw = kit.CHAIR
rides(p.single('Rise_Chair', 'SM_Chair_Wood', x, y, z + 0.5 - DEEP, yaw, folder='Town', only_seen=False))              # the one that went around in the wheel
rides(p.single('Rise_Chair_Front', 'SM_Chair_Wood', 3528, 292, 0.5 - DEEP, -16, folder='Town', only_seen=False))              # somebody has watched the planet come nearer
rides(p.single('Rise_Bird_Cage', 'SM_Rise_Cage', *kit.CAGE[:2], kit.CAGE[2] - DEEP, 70, folder='Town'))
for i, (x, y, z) in enumerate((kit.PLANT, *kit.MORE_PLANTS)):
    rides(p.single('Rise_Plant' if i == 0 else f'Rise_Plant_{i}', 'SM_Rise_Plant', x, y, z - DEEP, (15, 160, 250)[i], folder='Town', scale=((1.0, 0.85, 1.15)[i],) * 3))
for name in ('Basin', 'Basin_Dirt', 'Basin_Water', 'Leaves_Dry', 'Tree'):                                               # nobody has planted that one
    rides(p.single(f'Rise_{name}', f'SM_Rise_{name}', *kit.BASIN, -DEEP, folder='Town'))
for name in ('Bench', 'Bench_Iron'):
    rides(p.single(f'Rise_{name}', f'SM_Rise_{name}', kit.BASIN[0] - 225, -60, -DEEP, 2, folder='Town'))
rides(p.single('Rise_Washing', 'SM_Rise_Washing', 0, 0, -DEEP, folder='Town'))
for name, x, y, z, yaw in (('SM_Stool', 962, -28, 400.6, 15), ('SM_Coat', 2833, -560, 988, 180), ('SM_Coat_Hook', 2833, -560, 988, 180)):
    rides(p.single(f'Rise_{name[3:]}_{x}', name, x, y, z - DEEP, yaw, folder='Town'))
# What can be taken. It goes up with the floor or the table it lies on, and throws shadows like everything that is loose
for name, x, y, z, yaw in (('SM_Loose_Kettle', 987, -102, 474.6, 30), ('SM_Loose_Mug', 1003, -76, 474.6, 70), ('SM_Loose_Kettle', 1218, 1064, 88, 120), ('SM_Thermos', 3512, 338, 0.5, 40), ('SM_Loose_Mug', 3536, 346, 0.5, 200),
                           ('SM_Loose_Mug', 2548, -463, 875, 200), ('SM_Loose_Battery', 2566, -479, 875, 4), ('SM_Thermos', 2597, -473, 875, 150), ('SM_Loose_Tin', 2613, -482, 875, 20), ('SM_Loose_Tin_Open', 2624, -471, 875, 0),
                           ('SM_Loose_Tin_Box', 2660, -478, 875, -12), ('SM_Book_2', 2692, -474, 875, 78)):
    p.thing_to_take(f'Loose_Rise_{name[3:].replace("Loose_", "")}_{x}', name, x, y, z - DEEP, yaw)
for name, x, y, z, intensity, radius in kit.LAMPS:
    if name == 'Room':                                      # the only cold one of the town
        rides(p.lamp('Rise_Room', x, y, z - 16 - DEEP, intensity, radius, strip=0, color=COLD))
        rides(p.single('Rise_Room_Tube', 'SM_LightStrip', x, y, z + 5 - DEEP, folder='Town', scale=(0.4, 0.35, 0.25)))
        continue
    rides(p.lamp(f'Rise_{name}', x, y, z - 16 - DEEP, intensity, radius, strip=0))
rides(p.sound('Rise_Wind', 'Wind_Open_Loop', 2900, 0, 900 - DEEP, 0.55, 4200, 0.95))
rides(p.sound('Rise_Low_Hum', 'Hum_Loop', 2420, -700, 900 - DEEP, 0.3, 900, 0.8))

# Two low gates, one beside the pier and one where one gets off. Both are open while the town stands
gates = [rides(p.mover(f'Rise_Gate_{name}', 'SM_Center_Gate', x, y, -118 - DEEP, (0, 0, 118), 60, yaw, sounds='door', acceleration=60.0, sound_radius=1600.0))
         for name, x, y, yaw in (('Pier', kit.X0 + 22, 0, 0), ('Quay', kit.QUAY, kit.HALF - 22, 90))]
SHUT = [(L('Rise_Gate_Pier'), ACT.MOVE_TO_END, 0.0), (L('Rise_Gate_Quay'), ACT.MOVE_TO_END, 0.0)]
OPEN = [(L('Rise_Gate_Pier'), ACT.MOVE_TO_START, RIDE + 1.5), (L('Rise_Gate_Quay'), ACT.MOVE_TO_START, RIDE + 1.5)]


def send(way):
    return [(L('Rise_Town'), way, 1.5), (L('Rise_Twin'), way, 1.5), *((L(f'Rise_Weight_{i}'), way, 1.5) for i in range(2))]


x, y, z = kit.LEVER
rides(p.lever('Lever_Rise', x, y, z - DEEP, 180, [*SHUT, *send(ACT.TOGGLE), *OPEN], once=False))        # the only one that is used by somebody who stands on it
# Whoever got off too early: on the pier it comes back by itself
p.trigger('Rise_Comes_Back', -900, -20, -190, 190, -30, 260, send(ACT.MOVE_TO_START), once=False, after=('Lever_Rise',))

# What goes down while the town goes up. They pass behind it, half way
for i, y in enumerate((-850, 850)):
    weight = p.mover(f'Rise_Weight_{i}', 'SM_Shaft_Weight', -250, y, 36000, (0, 0, -F), SPEED, sounds='weight', scale=(0.5, 1.0, 1.35), acceleration=SOFT, slow_parts=[SLOW, (F - 330, F, 95)], start_sound='None',
                     stop_sound='None', sound_radius=5200.0)
    for part in (1, 2):
        a = p.single(f'Rise_Weight_{i}_{part}', 'SM_Shaft_Weight', -250, y, 36000 + 905 * part, folder='Mechanisms', scale=(0.5, 1.0, 1.35))
        p.attach(a, weight)
    for k in (-1, 1):
        p.attach(p.single(f'Rise_Weight_{i}_Rope_{k > 0}', 'SM_Cable', -250, y + 60 * k, 36000 + 1900, pitch=90, folder='Mechanisms', scale=(42, 1.1, 1.1)), weight)

# --- 2. The towers it goes along --------------------------------------------------------------------------------------------------


def panel(group, x, y, z, yaw, scale, pitch=0.0):
    p.add(group, 'SM_Rise_Front', x, y, z, yaw=yaw, pitch=pitch, scale=scale)
    for name in ('Panes', 'Dim'):
        p.add(f'{group}/{name}', f'SM_Rise_Front_{name}', x, y, z, yaw=yaw, pitch=pitch, scale=scale)


for side in (-1, 1):
    y0, y1 = sorted((side * TOWER_Y, side * (TOWER_Y + TOWER_WIDE)))
    face = side * TOWER_Y
    for z0, z1 in ((FOOT[side], OTHER[0] - 60 if side > 0 else 20000), *(((OTHER[1] + 60, UNDER),) if side > 0 else ((20000, UNDER),))):
        p.block('Towers/Core', WALL_X, TOWER_X - 40, *sorted((face + side * 40, side * (TOWER_Y + TOWER_WIDE))), z0, z1, collide=False)
    n = round((UNDER - FOOT[side]) / 2000)
    for k in range(n):
        z = FOOT[side] + 2000 * k
        if side > 0 and z + 2000 > OTHER[0] and z < OTHER[1]:
            panel('Towers/Side', WALL_X + 975, face, z, -90, (1.0, 0.975, 1.0))                            # in front the other landing is open
        else:
            for i in range(2):
                panel('Towers/Side', WALL_X + 950 * (2 * i + 1), face, z, -90 * side, (r.uniform(0.75, 1.0), 0.95, 1.0))
        panel('Towers/Front', TOWER_X, (y0 + y1) / 2, z, 0, (r.uniform(0.7, 1.0), TOWER_WIDE / 2000, 1.0))
        if k % 3 == 1:                                      # large ledges, so the edge of the tower is no line
            out = r.uniform(60, 200)
            h = r.uniform(120, 420)
            p.block('Towers/Belts', WALL_X, TOWER_X + out, *sorted((face - side * min(out, 130), side * (TOWER_Y + TOWER_WIDE + 60))), z - h / 2, z + h / 2, collide=False)
    for k, (back, high) in enumerate(((900, 700), (1900, 800), (2900, 900))):       # its foot gets smaller towards the wall
        z = FOOT[side] - 700 * k
        p.block('Towers/Foot', WALL_X, TOWER_X - back, *sorted((face + side * (60 + 90 * k), side * (TOWER_Y + TOWER_WIDE - 80 - 90 * k))), z - high, z + 1, collide=False)
        p.block('Towers/Foot', WALL_X, TOWER_X - back + 60, *sorted((face + side * (30 + 90 * k), side * (TOWER_Y + TOWER_WIDE - 50 - 90 * k))), z - high + 60, z - high + 170, collide=False)
        # Every step has the same front as the tower, also below: from the town one looks up at it for half a minute, and bare edges are nothing anybody can read
        wide, mid = TOWER_WIDE - 140 - 180 * k, side * (TOWER_Y + TOWER_WIDE / 2 - 10)
        panel('Towers/Foot_Fronts', TOWER_X - back, mid, z - high, 0, (0.45, wide / 2000, high / 2000))
        panel('Towers/Foot_Fronts', (WALL_X + TOWER_X - back) / 2, face + side * (60 + 90 * k), z - high, -90 * side, (0.45, (TOWER_X - back - WALL_X) / 2000, high / 2000))
        inner = (TOWER_X - 1900, TOWER_X - 2900, WALL_X)[k]
        panel('Towers/Foot_Fronts', inner, mid, z - high, 0, (0.5, wide / 2000 * 0.97, (TOWER_X - back - inner) / 2000), -90)
    panel('Towers/Foot_Fronts', TOWER_X - 900, side * (TOWER_Y + TOWER_WIDE / 2 + 20), FOOT[side], 0, (0.5, TOWER_WIDE / 2000 * 0.96, 0.42), -90)
    # What was never taken up again. On the right `blinds` has its stairs and walkways right below, up to x -2640: there they hang outside of the railings, and two are tied to a holder of place_blinds.py
    loose = ((0.15, -1700, 1500, 1.5), (0.42, -2700, 2600, 2.2), (0.46, -2760, 2100, 1.4), (0.80, -700, 900, 1.8), (0.66, -2900, 3300, 1.4))
    if side < 0:
        loose = (loose[0], (1100 / TOWER_WIDE, 6604 - 9200, 1900 - 40 * 2.2, 2.2), (1205 / TOWER_WIDE, 6604 - 9200, 1900 - 40 * 1.4, 1.4), loose[3], (0.66, -2500, 3300, 1.4))
    for q, x, long, thick in loose:
        y, low = side * (TOWER_Y + TOWER_WIDE * q), FOOT[side] - 1800 - long
        p.add('Towers/Foot_Ropes', 'SM_Cable', x, y, FOOT[side] - 1200, pitch=-90, scale=(long / 1000 + 0.6, thick, thick))
        p.add('Towers/Foot_Ropes/Sockets', 'SM_Rise_Socket', x, y, low - 40 * thick, pitch=90, scale=(thick,) * 3)
for k in range(17):                                         # the wall behind it
    for i in range(2):
        panel('Towers/Wall', WALL_X, -1000 + 2000 * i, 3420 + 1987 * k, 0, (r.uniform(0.7, 1.15), 1.0, 0.9935))
p.block('Towers/Wall_Core', WALL_X - 300, WALL_X - 50, -2200, 2200, 2722, UNDER, collide=False)        # from the roof of `blinds` on, else Rise_Builder of 4b looks through
for i, z in enumerate((8200, 12600, 18600, 23000, 32200)):      # what goes from one tower to the other, behind the weights
    x = (-1500, -2100, -1300, -1900, -1500)[i]
    p.block('Towers/Beams', x - 170, x + 170, -TOWER_Y - 60, TOWER_Y + 60, z, z + 380, collide=False)
    p.block('Towers/Beams', x - 200, x + 200, -TOWER_Y - 60, TOWER_Y + 60, z + 330, z + 420, collide=False)
    for y in (-1500, -700, 100, 900, 1700):
        p.block('Towers/Beams', x - 190, x + 190, y - 40, y + 40, z - 40, z + 340, collide=False)
    p.add('Towers/Beam_Lamps', 'SM_LightStrip_Warm' if i % 2 else 'SM_LightStrip', x + 205, -1100 + 900 * (i % 3), z + 160, scale=(3, 1.6, 2.4))

# The other landing: another town once stood there
z0, z1 = OTHER
o0, o1 = -1350, TOWER_X - 40
p.block('Other/Floor', o0 - 40, o1, TOWER_Y - 260, 3400, z0 - 80, z0)
p.block('Other/Floor', o0 - 40, o1 - 10, TOWER_Y - 268, TOWER_Y - 230, z0 - 128, z0 + 13)
for x in (-1200, -500, 200):
    p.turned('Other/Brackets', x, TOWER_Y - 100, z0 - 210, 420, 40, 44, 90, pitch=38, collide=False)
p.block('Other/Ceiling', o0 - 40, o1, TOWER_Y + 40, 3400, z1, z1 + 80)
wall('Other/Back', '-y', 3000, o0, o1, z0, z1, [(-520, -280, z0, z0 + 260)], size=1200)
wall('Other/Back', '+x', o0, TOWER_Y + 40, 3000, z0, z1, size=1000)
for x in (-1100, -60, o1 - 90):
    p.block('Other/Posts', x, x + 80, TOWER_Y + 20, TOWER_Y + 110, z0 - 1, z1 + 1, collide=False)
p.block('Other/Door', -540, -260, 3101, 3121, z0 - 1, z0 + 280, collide=False)
p.add('Other/Door', 'SM_Door', -400, 3060, z0, yaw=90, scale=(1, 248 / 300, 266 / 350))
for x0, x1 in ((o0, -760), (-480, o1 - 10)):               # a gap where its gate was
    p.rail('Other/Rail', x0, TOWER_Y - 250, x1, TOWER_Y - 250, z0 + 12)
p.add('Other/Ropes', 'SM_Works_Sheave', -620, TOWER_Y - 120, z1 + 80, scale=(0.8, 0.8, 0.8))
p.add('Other/Ropes', 'SM_Cable', -760, TOWER_Y - 120, z1 - 420, yaw=0, pitch=90, scale=(0.4, 1.6, 1.6))                 # a rope that holds nothing any more
p.block('Other/Ropes', -900, -380, TOWER_Y - 220, TOWER_Y + 41, z1 + 81, z1 + 150, collide=False)
p.block('Other/Bench', 40, 250, 2900, 2945, z0 + 38, z0 + 46, collide=False)
for x in (60, 215):
    p.block('Other/Bench', x, x + 18, 2904, 2941, z0 - 1, z0 + 39, collide=False)
p.wall_lamp('Other', 120, 2950, z0 + 330, -90, 11.7, 2100, 190, color=COLD)
p.haze('Other', -400, 2700, z0 + 420, 900, 420, 420, (0.024, 0.032, 0.044))

# Another town, far out and dark. One of its lamps is still on
SX, SY, SZ = 7800, -9400, 16800
for name in ('Ground', 'House_Gate', 'House_Row', 'House_High', 'House_Low', 'House_Back', 'Deck_Iron', 'Ropes'):
    p.single(f'Rise_Far_{name}', f'SM_Rise_{name}', SX, SY, SZ, 118, folder='Far_Town', material=COATS.get(name))
c, s = math.cos(math.radians(118)), math.sin(math.radians(118))
p.add('Far_Town', 'SM_LightStrip_Warm', SX + 2705 * c + 760 * s, SY + 2705 * s - 760 * c, SZ + 1440, scale=(4, 0.6, 5))

# And one that does the same as this one, at the same time, 800 m ahead in front of the sky: a lit town on its ropes, and over it the hole it goes into. The own hole is right above the player,
# where nobody wants to look for two minutes (above all not in the headset). There one sees it straight ahead, and as both are always at the same height, also how far it still is.
# It is twice as large as this one, or its windows would be too small to see
TX, TY, TK, HALL = kit.LEVER[0] + 80000 * math.cos(math.radians(TWIN)), kit.LEVER[1] + 80000 * math.sin(math.radians(TWIN)), 2.0, 5600
c, s = math.cos(math.radians(TWIN + 180)), math.sin(math.radians(TWIN + 180))                                 # its street looks back at the player


def there(u, v):
    """From the middle of its hole: u towards the player, v to the side."""
    return TX + u * c - v * s, TY + u * s + v * c


twin = p.mover('Rise_Twin', 'SM_Rise_Ground', *there(-1880 * TK, 0), 0, (0, 0, F), SPEED, TWIN + 180, sounds=None, acceleration=SOFT, slow_parts=[SLOW, (F - 330, F, 95)], scale=(TK,) * 3,
               loop_sound='None', start_sound='None', stop_sound='None')
twins = [twin]
for name in ('House_Gate', 'House_Row', 'House_High', 'House_Low', 'House_Back', 'Panes'):
    twins.append(p.single(f'Rise_Twin_{name}', f'SM_Rise_{name}', *there(-1880 * TK, 0), 0, TWIN + 180, folder='Twin', material=COATS.get(name), scale=(TK,) * 3))
    p.attach(twins[-1], twin)
for i, (u, v, z) in enumerate(((3700, 1500, 1100), (3700, -2300, 900), (1200, 300, 1700), (-2400, 2300, 2100), (-900, -2500, 2500))):       # its lanterns
    twins.append(p.single(f'Rise_Twin_Lamp_{i}', 'SM_LightStrip_Warm', *there(u, v), z, TWIN, folder='Twin', scale=(10, 0.35, 6)))
    p.attach(twins[-1], twin)
A, B, OUTER_A, OUTER_B = 4100, 3200, 7600, 7400            # the hole and the block of the ceiling that is left around it
for u0, u1, v0, v1 in ((A, OUTER_A, -OUTER_B, OUTER_B), (-OUTER_A, -A, -OUTER_B, OUTER_B), (-A, A, B, OUTER_B), (-A, A, -OUTER_B, -B)):
    p.turned('Twin/Ceiling', *there((u0 + u1) / 2, (v0 + v1) / 2), UNDER + HALL, u1 - u0, v1 - v0, HALL, TWIN + 180, collide=False)
p.turned('Twin/Ceiling', *there(0, 0), UNDER + HALL + 900, 2 * OUTER_A - 700, 2 * OUTER_B - 900, 901, TWIN + 180, collide=False)
for i, (u, v, wide, deep, high) in enumerate(((5200, -5200, 2600, 3000, 2600), (3000, 4600, 3400, 3600, 1500), (-3600, 900, 4200, 5200, 3800), (5900, 1500, 1400, 1900, 900))):          # and on top of it
    p.turned('Twin/Ceiling', *there(u, v), UNDER + HALL + 899 + high, wide, deep, high, TWIN + 180, collide=False)
for i, (u, v, wide) in enumerate(((-3600, -4200, 1500), (3300, -5600, 700), (-4300, 4400, 1100), (4600, 5300, 560))):             # it hangs from far above, like everything out there
    for k in range(9):
        z, high = UNDER + HALL + 800 + 12000 * k, 12000
        p.turned('Twin/Hangs', *there(u, v), z + high, wide, wide * 0.8, high, TWIN + 180, collide=False)
        for q in range(2):
            tall = r.uniform(500, 1500)
            p.turned('Twin/Hangs', *there(u, v), z + 6000 * q + r.uniform(1500, 5000) + tall, wide * r.uniform(1.25, 1.7), wide * r.uniform(1.0, 1.5), tall, TWIN + 180, collide=False)
for v in range(-3, 4):                                      # windows in its front, small like those of the towers
    panel('Twin/Front', *there(OUTER_A, v * 2100), UNDER + 60, TWIN + 180, (1.5, 1.04, HALL / 2000 - 0.05))
for u in (-A + 60, A - 60):                                 # the edge of the hole glows, and the wall one sees in it from below
    p.add('Twin/Glow', 'SM_LightStrip_Warm', *there(u, 0), UNDER - 60, yaw=TWIN, scale=(16, 2 * B / 400, 6))
for v in (-B + 60, B - 60):
    p.add('Twin/Glow', 'SM_LightStrip_Warm', *there(0, v), UNDER - 60, yaw=TWIN + 90, scale=(16, 2 * A / 400, 6))
for z in (900, 2300, 3700):
    p.add('Twin/Glow', 'SM_LightStrip_Warm', *there(-A + 20, 0), UNDER + z, yaw=TWIN, scale=(4, 2 * B / 400 * 0.8, 10))
twins.append(p.haze('Twin', *there(0, 0), UNDER - 900, 5200, 5200, 3000, (0.120, 0.074, 0.026)))
for u, v in ((-3400, -2600), (-3400, 2600), (3500, -2600), (3500, 2600)):              # the ropes it climbs along
    p.turned('Twin/Twin_Ropes', *there(u, v), UNDER + 100, 150, 150, UNDER + 12000, TWIN + 180, collide=False)
# Only there from the stairs of the first house on: in the window of `blinds` nothing may stand in front of the planet when it opens. There nobody sees outside while it comes and goes
near, p.batches = p.batches, {k: v for k, v in p.batches.items() if k[0].startswith('Twin/')}
n = len(p.scenery)
p.flush()
for a in [*p.scenery[n:], *twins]:
    a.tags = [*a.tags, 'Far_Twin']
p.scenery[:] = [a for a in p.scenery[:n] if a not in twins]
p.batches = {k: v for k, v in near.items() if k not in p.batches}
p.zone_box(unreal.StratumZone, 'Zone_Twin', 'Zones', kit.X0 - 60, 5200, -4000, 4000, 210, TOP).set_editor_property('zone_name', 'rise town')
area = p.spawn(unreal.StratumLoadArea, 'Area_twin', f'{p.tag}/Mechanisms')
p.put(area, far_tag='Far_Twin')
p.link(area, zones=[L('Zone_Twin')])

# --- 3. The ceiling -----------------------------------------------------------------------------------------------------------------

RIM, SIDE = 4600, 4700
for x0, x1, y0, y1 in ((HX1 + 100, RIM, -SIDE, SIDE), (WALL_X - 100, HX0 - 100, -HY - 100, 560), (WALL_X - 100, HX1 + 100, -SIDE, -HY - 100), (HX0 - 100, HX1 + 100, HY + 100, SIDE)):
    p.block('Ceiling/Under', x0, x1, y0, y1, UNDER, F - 100, collide=False)
p.block('Ceiling/Under', WALL_X - 100, HX0 - 100, 560, SIDE, UNDER, UNDER + 110, collide=False)        # thin here, so that one can look down over it from the window, see 4b
for y in (-3750, -1250, 1250, 3750):                        # its underside
    panel('Ceiling/Panels', HX1 + 60, y, UNDER, 0, (0.8, 1.25, 0.4), -90)
for side in (-1, 1):
    for x in (0, 1900):
        for y in (HY + 860, HY + 2400):
            panel('Ceiling/Panels', x, side * y, UNDER, 0, (0.9, 0.77, 0.95), -90)
for y in (-750, 750):
    panel('Ceiling/Panels', WALL_X + 20, y, UNDER, 0, (0.9, 0.75, 1.38), -90)
for side in (-1, 1):                                        # a heavy frame around the hole, with the lamps one sees from the pier
    p.block('Ceiling/Frame', HX0 - 160, HX1 + 160, *sorted((side * (HY + 4), side * (HY + 200))), UNDER - 210, UNDER + 1, collide=False)
    for x in (760, 2560):
        p.add('Ceiling/Lamps', 'SM_Shaft_Lamp', x, side * (HY + 110), UNDER - 212, yaw=90, pitch=-90, scale=(1, 1.1, 1.6))
for x0, x1 in ((HX0 - 164, HX0 - 4), (HX1 + 4, HX1 + 164)):
    p.block('Ceiling/Frame', x0, x1, -HY - 196, HY + 196, UNDER - 213, UNDER + 1, collide=False)
p.add('Ceiling/Lamps', 'SM_Shaft_Lamp', HX1 + 84, 0, UNDER - 215, pitch=-90, scale=(1, 1.4, 1.6))

# The hole and the hall above it. The town goes in with half a meter of air
wall('Dock/Walls', '-x', HX1, -HY - 100, HY + 100, UNDER, F - 1)
wall('Dock/Walls', '-x', HX1, -HY - 100, BACK_Y + 100, F - 1, TOP)
wall('Dock/Walls', '+x', HX0, -HY - 100, HY + 100, UNDER, F - 1)
wall('Dock/Walls', '+x', HX0, -HY - 100, BACK_Y + 100, F - 1, TOP)
wall('Dock/Walls', '+y', -HY, HX0, HX1, UNDER, TOP)
wall('Dock/Walls', '-y', HY, HX0, HX1, UNDER, F - 91)
DOOR_G = (-20, 220)                                         # the way out of the gallery
wall('Dock/Walls', '-y', BACK_Y, HX0, HX1, F - 1, TOP, [(*DOOR_G, G, G + 260)])
p.block('Dock/Ceiling', HX0 - 100, HX1 + 100, -HY - 100, BACK_Y + 100, TOP, TOP + 200)
for x in (-300, 780, 1860, 2940, 3700):
    p.block('Dock/Beams', x - 45, x + 45, -HY, BACK_Y, TOP - 170, TOP + 1, collide=False)
for y in (-1100, 0, 1100):
    p.block('Dock/Beams', HX0, HX1, y - 34, y + 34, TOP - 240, TOP - 169, collide=False)
for x, y in kit.ROPES:                                      # where the ropes go in
    p.block('Dock/Winch', x - 130, x + 130, y - 130, y + 130, TOP - 262, TOP - 100, collide=False)
    p.block('Dock/Winch', x - 100, x + 100, y - 100, y + 100, TOP - 300, TOP - 261, collide=False)
for y in (-850, 850):
    p.block('Dock/Winch', -400, -100, y - 200, y + 200, TOP - 300, TOP - 160, collide=False)
for i, z in enumerate((UNDER + 320, UNDER + 960, UNDER + 1560)):    # lamps that pass by
    p.add('Dock/Lamps', 'SM_LightStrip', HX1 - 14, (-700, 700, -700)[i], z, yaw=180, scale=(2, 1.0, 1.6))      # flat on the wall and not beside the open edge: a head passes them at 4 m/s
    p.add('Dock/Lamps', 'SM_LightStrip', 900 + 800 * i, -HY + 52, z + 200, yaw=90, scale=(2, 1.0, 1.6))
pipes('Dock/Pipes', '-x', HX1, (-1455, 1455), UNDER, TOP - 170)          # in the corners, out of reach of a head at the railing
pipes('Dock/Pipes', '+y', -HY, (400, 460, 2700, 2770, 2830), UNDER, TOP - 170)
for side, xs in ((1, (1630, 2330)), (-1, (1300, 2100))):     # what the town is guided by. One passes them close by, so one sees how fast it still is
    for x in xs:
        for k in range(2):
            p.add('Dock/Guides', 'SM_Works_Rail', x, side * (HY - 1), UNDER + 1 + 929 * k, yaw=-90 * side, scale=(0.6, 0.75, 0.929))
    for k in range(5):
        p.block('Dock/Guides', HX0, HX1, *sorted((side * (HY - 9), side * (HY + 4))), UNDER + 170 + 372 * k, UNDER + 196 + 372 * k, collide=False)

p.block('Quay/Floor', HX0, HX1, QUAY_Y, BACK_Y + 1, F - 90, F)
p.block('Quay/Floor', HX0, HX1, QUAY_Y - 1, QUAY_Y + 30, F - 140, F - 0.5, collide=False)
for x in range(-300, 3800, 600):
    p.turned('Quay/Brackets', x, QUAY_Y + 60, F - 130, 170, 40, 60, 90, pitch=45, collide=False)
for x0, x1 in ((HX0 + 60, kit.QUAY - 134), (kit.QUAY + 134, HX1 - 60)):
    p.rail('Quay/Rail', x0, QUAY_Y + 16, x1, QUAY_Y + 16, F)
for x in (kit.QUAY - 142, kit.QUAY + 142):                  # posts with lamps, so one sees from the town where to get off
    p.add('Quay/Posts', 'SM_Rise_Lantern', x, QUAY_Y + 16, F, collide=True)
    p.add('Quay/Posts_Glass', 'SM_Rise_Lantern_Glass', x, QUAY_Y + 16, F)
STAIR = (1500, 2030)
p.add('Quay/Stairs', 'SM_Stair', *STAIR, F, yaw=180, collide=True)
p.block('Quay/Gallery', HX0, 701, BACK_Y - 330, BACK_Y + 1, G - 60, G)
for x in (-380, 40, 420, 660):
    p.block('Quay/Gallery_Beams', x - 14, x + 14, BACK_Y - 326, BACK_Y, G - 96, G - 59, collide=False)
    p.block('Quay/Gallery_Beams', x - 14, x + 14, BACK_Y - 316, BACK_Y - 288, F - 1, G - 95)
p.rail('Quay/Rail', HX0 + 60, BACK_Y - 321, 700, BACK_Y - 321, G)
p.block('Quay/Things', 3350, 3560, 1990, 2120, F, F + 130)
p.block('Quay/Things', 3392, 3530, 2010, 2110, F + 129, F + 205)
p.button('Button_Rise_Call', 1620, BACK_Y - 62, F + 125, -90, send(ACT.MOVE_TO_END))
p.block('Quay/Call', 1620 - 40, 1620 + 40, BACK_Y - 61, BACK_Y, F + 70, F + 190)
p.block('Quay/Call', 1620 - 16, 1620 + 16, BACK_Y - 50, BACK_Y, F, F + 71)
p.block('Quay/Sphere', 2160 - 100, 2160 + 100, BACK_Y - 60, BACK_Y, F, F + 330)
p.sphere('Sphere_Rise', 2160, BACK_Y - 61, F, -90, view=180, touch=560)

# --- 4. Behind it: the drums that hold the town --------------------------------------------------------------------------------------------

DY0, DY1, DX0, DX1, HIGH = BACK_Y + 100, EXIT_Y - 100, HX0, HX1, F + 1450
OUT = (EXIT_X - 120, EXIT_X + 120, F, F + 260)              # the door in it belongs to `ring`
p.block('Drums/Floor', DX0 - 100, DX1 + 100, DY0 - 100, EXIT_Y, F - 100, F)
p.block('Drums/Ceiling', DX0 - 100, DX1 + 100, DY0 - 1, EXIT_Y, HIGH, HIGH + 150)
GATE = (2560, 4260, F + 1090)                               # the window over stage 5: y from and to, upper edge. See 4b
wall('Drums/Walls', '+x', DX0, DY0 - 1, EXIT_Y, F - 1, HIGH + 1, [(GATE[0], GATE[1], F - 1, GATE[2])])
wall('Drums/Walls', '-x', DX1, DY0 - 1, EXIT_Y, F - 1, HIGH + 1)
wall('Drums/Walls', '-y', DY1, DX0, DX1, F - 1, HIGH + 1, [(OUT[0], OUT[1], F - 1, OUT[3])], skin=0.3)
for x, w in ((OUT[0] - 40, 40.5), (OUT[1] - 0.5, 40.5)):
    p.block('Drums/Exit', x, x + w, DY1 - 60, DY1 + 1, F, F + 300)
p.block('Drums/Exit', OUT[0] - 70, OUT[1] + 70, DY1 - 70, DY1 + 1, OUT[3] - 0.5, OUT[3] + 60)
for x0, x1, low, high in ((DX0, DOOR_G[0], F - 1, HIGH + 1), (DOOR_G[1], DX1, F - 1, HIGH + 1), (*DOOR_G, G + 260, HIGH + 1), (*DOOR_G, F - 1, G - 1)):
    p.block('Drums/Walls', x0, x1, DY0 - 5, DY0 + 20, low, high)
for x in (-380, 700, 1900, 3100, 3700):
    p.block('Drums/Beams', x - 40, x + 40, DY0, DY1, HIGH - 130, HIGH + 1, collide=False)
for y in (2900, 4050, 5200):
    p.block('Drums/Beams', DX0, DX1, y - 30, y + 30, HIGH - 190, HIGH - 129, collide=False)
K, AXIS = 1.25, F + 640                                     # the drums: how much larger than those of the crane, and their height
MX = 1700
for i, y in enumerate((3230, 4900)):
    tip = 90 * (-1) ** i                                    # the second one lies the other way round, so its ropes pass beside those of the first
    d = p.drifter(f'Rise_Drum_{i}', 'SM_Crane_Drum', MX, y, AXIS, turn=18.0 * (-1) ** i, rotation=unreal.Rotator(pitch=tip, yaw=0, roll=0))        # both let the rope go
    p.scenery.remove(d)                                     # they turn from then on, also after loading
    d.set_actor_scale3d(unreal.Vector(K, K, K))
    p.put(d, powered=False, start_time=4.0)
    for x in (MX - 940, MX + 940):
        p.add('Drums/Bearings', 'SM_Crane_Bearing', x, y, F, scale=(1, 0.72, (AXIS - F + 96) / 696), collide=True)
    p.block('Drums/Foot', MX - 1060, MX + 1060, y - 230, y + 230, F - 1, F + 34)
    # Four ropes on each, one beside the other. They come off its side, go up over a wheel and through the wall into the hall of the town. All of them run once it turns, see rope_lib.py
    run, first = rope_lib.RISE, rope_lib.rise(i).parts[0][0][0]
    assert (y, DY0 - 10) == (run['drums'][i], run['wall'])
    ropes, wheels, at, wheel = [], [], y - run['on'] - run['wheel'], AXIS + run['up']
    for k, x in enumerate(MX + (-1) ** i * apart for apart in run['apart']):
        ropes.append(p.single(f'Rise_Drum_{i}_Rope_{k}', f'SM_Rope_Rise_{i}', x + first[0], y + first[1], AXIS + first[2], folder='Mechanisms'))
        wheels.append((p.single(f'Rise_Drum_{i}_Wheel_{k}', 'SM_Crane_Sheave', x, at, wheel, yaw=90, scale=(0.8, 1.2, 0.8), folder='Mechanisms'), -run['wheel']))
        for q in (-37, 31):                                 # what the wheel hangs from
            p.block('Drums/Sheaves', x + q, x + q + 6, at - 10, at + 10, wheel - 16, HIGH + 1, collide=False)
        p.block('Drums/Sheaves', x - 45, x + 45, at - 20, at + 20, HIGH - 14, HIGH + 1, collide=False)
        p.block('Drums/Sheaves', x - 16, x + 16, DY0 + 17, DY0 + 27, wheel + 56, wheel + 88, collide=False)
    rope_lib.run(p, f'Follow_Rise_Drum_{i}', f'Rise_Drum_{i}', ropes, wheels, run['thick'], source_radius=run['on'])
W_Y = 4060                                                  # the way between them
p.block('Drums/Landing', DOOR_G[0] - 60, DOOR_G[1] + 60, DY0 - 104, W_Y + 200, G - 40, G)
for y in (2700, 3400, 4160):
    for x in (DOOR_G[0] - 40, DOOR_G[1] + 20):
        p.block('Drums/Landing_Posts', x, x + 26, y, y + 26, F, G - 39)
    p.block('Drums/Landing_Posts', DOOR_G[0] - 40, DOOR_G[1] + 46, y + 2, y + 24, G - 70, G - 39, collide=False)
OUT_Y = 2680                                                # the gangway out of the window, close to its edge: beside it one looks out
p.rail('Drums/Rail', DOOR_G[0] - 52, DY0 + 24, DOOR_G[0] - 52, OUT_Y - 96, G)
p.rail('Drums/Rail', DOOR_G[0] - 52, OUT_Y + 96, DOOR_G[0] - 52, W_Y + 192, G)
p.rail('Drums/Rail', DOOR_G[1] + 52, DY0 + 24, DOOR_G[1] + 52, W_Y - 196, G)
p.rail('Drums/Rail', DOOR_G[0] - 52, W_Y + 192, DOOR_G[1] + 52, W_Y + 192, G)
for i in range(3):
    p.add('Drums/Deck', 'SM_Walkway', DOOR_G[1] + 60 + 995 * i, W_Y, G - 0.4, scale=(0.995, 1, 1), collide=True)
    p.add('Drums/Truss', 'SM_Truss', DOOR_G[1] + 60 + 995 * i, W_Y, G - 220, scale=(0.9, 1, 1))
LAND = (DOOR_G[1] + 60 + 995 * 3, DX1 - 40)
p.block('Drums/Landing', *LAND, W_Y - 230, W_Y + 230, G - 40, G)
for x in (LAND[0] + 12, LAND[1] - 40):
    for y in (W_Y - 210, W_Y + 180):
        p.block('Drums/Landing_Posts', x, x + 26, y, y + 26, F, G - 39)
p.rail('Drums/Rail', LAND[0] + 6, W_Y - 222, LAND[1] - 6, W_Y - 222, G)
p.rail('Drums/Rail', LAND[1] - 8, W_Y - 222, LAND[1] - 8, W_Y + 226, G)
DOWN_X = (LAND[0] + LAND[1]) / 2
p.add('Drums/Stairs', 'SM_Stair', DOWN_X, W_Y + 230 + 800, F, yaw=-90, collide=True)
p.rail('Drums/Rail', LAND[0] + 6, W_Y + 222, DOWN_X - 158, W_Y + 222, G)
p.rail('Drums/Rail', DOWN_X + 158, W_Y + 222, LAND[1] - 8, W_Y + 222, G)
pipes('Drums/Pipes', '+x', DX0, (2350, 2410, 4800, 4870), F, HIGH - 130)
pipes('Drums/Pipes', '-x', DX1, (3000, 3060, 5500), F, HIGH - 130)
p.add('Drums/Board', 'SM_Power_Board_B', DX0 + 44, 4560, F, scale=(1, 1, 0.9), collide=True)
p.add('Drums/Board', 'SM_Wheel_Gearbox', 900, 5700, F, yaw=-90, collide=True)

# --- 4b. The window over stage 5 ----------------------------------------------------------------------------------------------------------------
# Loop L2 and far view V7 of docs/spoilers/WORLD_LOOPS.md. The hall of the drums ends at a gate of 17 x 11 m, 400 m above everything the player came through: the mountain of `stacks` with the own
# trail of lamps on it, the tower of `chain`, the roofs of `dawn`. The gold in the mist comes in through the blinds the player opened, 400 m below the window. And one sees what the
# mist hid from down there: how far it goes on, and that behind the mountain machines still build. A gangway leads out to the front, beside the way: nobody has to go there.
# What lies out there belongs to Area_past and is only shown from in here. It reuses the shapes of the horizon in their right places, but not the horizon itself: that one was made to be
# seen from the height of its roofs, from above its things would float

M = 100.0
PAST = 'Far_Past'
EYE = (-80, 3700)                                           # where most look at it from: the middle of the landing
LEVEL = -430.0                                              # surface of the mist, meters in the map
dice = random.Random('past')                                # an own one: the lamps on the towers out there were set by hand


def past(group, mesh, d, s, up, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    """Something out there, in meters: `d` away from the front, `s` to the left as one looks out, `up` over the height of the map."""
    p.add(f'Past/{group}', mesh, EYE[0] - d * M, EYE[1] + s * M, (up - strata.PLACES['rise']['at'][2]) * M, yaw=yaw, pitch=pitch, roll=roll, scale=scale if isinstance(scale, tuple) else (scale,) * 3)


def theirs(group, mesh, place, x, y, z, yaw=0.0, scale=1.0):
    """The same with the coordinates of the place it belongs to, in meters."""
    q, o = strata.to_map(place, x * M, y * M, z * M), strata.PLACES['rise']['at']
    p.add(f'Past/{group}', mesh, *(q[k] - o[k] * M for k in range(3)), yaw=yaw + strata.PLACES[place]['yaw'], scale=scale if isinstance(scale, tuple) else (scale,) * 3)


def big(name):
    return f'SM_Rise_Far_{name}'


# Near: the gate, a floor far below it, the gangway and its end in front of the wall
OUT, LOW, HI, SIDE_0, SIDE_1 = WALL_X - 100, UNDER + 110, 42600, 560, 6100                 # the bay in the front: its open side, floor, roof and both ends
END = (OUT - 540, OUT + 20, 2540, 3040)                     # the deck at the end of the gangway: x and y
for y in (GATE[0] - 46, GATE[1] + 46):
    p.block('Window/Frame', DX0 - 150, DX0 + 46, y - 46, y + 46, F, GATE[2] + 70, collide=True)
p.block('Window/Frame', DX0 - 149, DX0 + 45, GATE[0] - 180, GATE[1] + 180, GATE[2] - 1, GATE[2] + 100)
p.block('Window/Frame', DX0 - 140, DX0 + 20, GATE[0], GATE[1], F - 1, F + 16)
p.block('Window/Frame', DX0 - 110, DX0 - 74, 4010, 4042, F + 15, GATE[2], collide=False)                    # something thin to look past
p.add('Window/Frame', 'SM_Pipe', DX0 - 60, 4076, F, scale=(0.2, 0.2, (GATE[2] - F) / 1000))
p.rail('Window/Rail', DX0 - 26, GATE[0] + 4, DX0 - 26, GATE[1] - 4, F + 16)
n = 4
long = (DOOR_G[0] - 60 - END[1]) / n
for i in range(n):
    x = DOOR_G[0] - 60 - long * i
    p.add('Window/Way', 'SM_Walkway', x, OUT_Y, G - 0.6, yaw=180, scale=(long / 1000, 0.48, 1), collide=True)
for k in (-1, 1):                                           # slim: from the hall one looks past it at what lies behind
    p.block('Window/Beams', END[1] - 60, DOOR_G[0] - 62, OUT_Y + 62 * k - 8, OUT_Y + 62 * k + 8, G - 82, G - 50, collide=False)
for x in (-1180, -2060, -2900):
    p.turned('Window/Posts', x, OUT_Y, G - 100, 24, 24, G - 100 - LOW, 0, collide=False)
    p.block('Window/Posts', x - 13, x + 13, OUT_Y - 84, OUT_Y + 84, G - 101, G - 80, collide=False)
    for k in (-1, 1):
        p.turned('Window/Posts', x, OUT_Y + 40 * k, G - 146, 104, 10, 10, 90, pitch=45 * k, collide=False)
p.block('Window/End', END[0], END[1], END[2], END[3], G - 26, G)
p.block('Window/End', END[0] - 5, END[0] + 24, END[2] - 5, END[3] + 5, G - 60, G + 8, collide=False)
for y in (END[2] + 40, END[3] - 40):                        # two beams carry it out of the front
    p.block('Window/End', END[0] + 40, OUT + 900, y - 24, y + 24, G - 100, G - 25, collide=False)
    p.turned('Window/End', OUT + 40, y, G - 98, 44, 44, G - 98 - LOW, 0, collide=False)
    p.turned('Window/End', (END[0] + OUT) / 2 + 30, y, G - 190, 520, 30, 30, 0, pitch=-38, collide=False)
p.rail('Window/Rail', END[0] + 12, END[2] + 10, END[0] + 12, END[3] - 10, G)
p.rail('Window/Rail', END[0] + 12, END[2] + 10, END[1] - 6, END[2] + 10, G)
p.rail('Window/Rail', END[0] + 12, END[3] - 10, END[1] - 6, END[3] - 10, G)
p.rail('Window/Rail', END[1] - 8, END[2] + 12, END[1] - 8, OUT_Y - 98, G)
p.rail('Window/Rail', END[1] - 8, OUT_Y + 98, END[1] - 8, END[3] - 12, G)
for x0, x1, y0, y1, h in ((OUT, OUT + 90, SIDE_0, SIDE, 70), (-2700, -1900, 3500, 4300, 260), (-2620, -1980, 3560, 4240, 410), (-1500, -900, 1800, 2300, 330), (-3200, -2800, 1800, 2200, 180),
                          (-1300, -760, 5000, 5700, 380), (-3100, -2300, 5200, 5900, 210)):
    p.block('Window/Things', x0, x1, y0, y1, LOW - 1, LOW + h, collide=False)
for i, y in enumerate((3180, 3260, 4420, 4540, 4640)):
    p.add('Window/Pipes', 'SM_Pipe', DX0 - 100, y, LOW + 50, pitch=90, scale=((0.5, 0.36, 0.6, 0.36, 0.3)[i],) * 2 + ((DX0 - 100 - OUT) / 1000,))
p.wall_lamp('Window', DX0 - 130, 4440, G + 320, 180, 16, 1700, 190, trail=True, reach=1100)
p.lamp('Rise_Window_In', DX0 - 260, 3450, F + 820, 34, 2100, strip=0, color=(214, 190, 214))                # the light of the mist on the landing: whoever comes in turns their head
p.lamp('Rise_Window_Gold', OUT - 1500, 2500, G - 1500, 60, 3600, strip=0, color=(255, 190, 112))       # what comes up from below

p.post_lamp('Window_End', END[1] - 34, END[3] - 34, G, 45, 9, 800, trail=True, reach=900)

# Somebody stood here too, and looked back at the roof in `dawn` where the first spyglass stands
SX, SY = END[0] + 105, 2830
q, o = strata.to_map('dawn', 8650, -2690, 3500 + 60), strata.PLACES['rise']['at']
look = [q[k] - o[k] * M - v for k, v in enumerate((SX, SY, G + 141))]
yaw, pitch = math.degrees(math.atan2(look[1], look[0])), math.degrees(math.atan2(look[2], math.hypot(look[0], look[1])))
c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
p.single('Rise_Spyglass', 'SM_Dawn_Spyglass', SX + 141 * math.sin(math.radians(pitch)) * c, SY + 141 * math.sin(math.radians(pitch)) * s, G + 141 - 141 * math.cos(math.radians(pitch)), yaw, pitch,
         only_seen=False, folder='Window')
p.single('Rise_Spyglass_Legs', 'SM_Dawn_Spyglass_Legs', SX, SY, G, yaw, folder='Window')

# The bay, and the front around it. That one is only there while one is up here: from the ride one would look at its back
for side, plane, y0, y1 in (('+y', SIDE_0 + 14, 0, 0), ('-y', SIDE_1 - 14, 0, 0)):
    wall('Window/Bay', side, plane, OUT, DX0 - 100, LOW, HI, size=1500)
p.block('Window/Bay', OUT, DX0 - 100, SIDE, SIDE_1, UNDER, LOW - 2, collide=False)
p.block('Window/Bay', OUT, DX0 - 100, SIDE_0, SIDE_1, HI, HI + 100, collide=False)
wall('Window/Bay', '-x', DX0 - 114, SIDE_0, SIDE_1, LOW, HI, [(GATE[0] - 90, GATE[1] + 90, F - 50, GATE[2] + 90)], thick=60, size=1500)
edges = [SIDE_0 - 3000 * k for k in range(5, 0, -1)] + [SIDE_0, (SIDE_0 + SIDE_1) / 2] + [SIDE_1 + 3000 * k for k in range(6)]
for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
    for j, z in enumerate((HI + 19200, HI + 9600, HI, LOW + 40, LOW - 9540, LOW - 19130)):
        if j == 2 and SIDE_0 <= (y0 + y1) / 2 <= SIDE_1:
            continue                                        # the bay
        high = (HI - LOW - 40) / 9600 if j == 2 else 1.0
        p.add('Past/Front', f'SM_Dawn_Face_{"AB"[(i + j) % 2]}', OUT - 30 - 45 * ((i * 5 + j * 3) % 4), (y0 + y1) / 2, z, yaw=180, scale=(1.6, (y1 - y0) / 2990, high))

# Far: first what one knows, in its place
theirs('Old', 'SM_Mist_Mountain', 'stacks', 0, 0, 0)
for kind, x, y, w in (('A', 60, -40, 0.8), ('B', 170, -30, 0.7), ('B', 70, 60, 0.7), ('A', 180, 55, 0.75)):            # its foot. Seen from above it would end in the air
    theirs('Masses', big(f'Mass_{kind}'), 'stacks', x, y, -118, yaw=90 * dice.randrange(4), scale=w)
for k in range(24):
    for n in range(2):
        theirs('Old', f'SM_Chain_Shell_{"ABACABCA"[(3 * k + n) % 8]}', 'chain', 216, 0, -154.5 * n, yaw=15 * k + 7.5 * n)
for part in ('', '_Lamps'):
    theirs('Old', f'SM_Dawn_Roof_A{part}', 'dawn', 76, 2, 35)
theirs('Old', 'SM_Dawn_Roof_B', 'mist', 318, 0, -6)


def land(group, mesh, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    """The same in meters of the map, as country.py has it."""
    o = strata.PLACES['rise']['at']
    p.add(f'Past/{group}', mesh, (x - o[0]) * M, (y - o[1]) * M, (z - o[2]) * M, yaw=yaw, pitch=pitch, roll=roll, scale=tuple(scale) if isinstance(scale, (tuple, list)) else (scale,) * 3)


# The neighbors of `dawn`, as one saw them from its roofs. The shaft where everything began is 10.8 km away: it stands closer and smaller here, but in the true direction
WINDOW_AT = [EYE[0] / M + strata.PLACES['rise']['at'][0], EYE[1] / M + strata.PLACES['rise']['at'][1]]
for mesh, x, y, z, yaw, scale in country.load('dawn', 'near'):
    if mesh == 'SM_Dawn_Shaft':
        far = math.dist(WINDOW_AT, (x, y))
        turn = math.radians(country.bearing(WINDOW_AT, 'shaft')[0])
        x, y = WINDOW_AT[0] + far * math.cos(turn), WINDOW_AT[1] + far * math.sin(turn)
    if mesh not in ('SM_Dawn_Below', 'SM_Dawn_Under', 'SM_Dawn_Hanging'):
        land('Old', mesh, x, y, z, yaw, scale=scale)

# Then what is larger, and what is new
NEXT = 1150                                                 # underside of the next layer
KINDS, MASSES = ('Trunk_A', 'Trunk_B', 'Trunk_C'), ('Mass_A', 'Mass_B')


# Up to 2026-12-25 twelve towers stood here that nobody had seen from anywhere else. These are the ones of the horizon, and those of country.py that one can recognize
found, lights = country.shapes('gate', 'collar', 'lamps', 'lit')
for kind, x, y, z, yaw, pitch, roll, scale in [*country.load('dawn', 'far'), *country.load('dawn', 'crack'), *found]:
    if x < 10780:
        land('Trunks' if kind.startswith('Trunk') else 'Masses', big(kind), x, y, z, yaw, pitch, roll, scale)
for kind, x, y, z, yaw, pitch, roll, scale in country.load('chain', 'roof'):         # close beside the window, and right above it
    land('Roof', big(kind), x, y, z, yaw, pitch, roll, scale)
for i in range(4):
    for k in range(4):
        if (i, k) != (2, 2):                                # a hole in the next layer, where the light falls in
            past('Next', big(('Ceiling_A', 'Ceiling_B')[(i + k) % 2]), 500 + 1000 * i, -1500 + 1000 * k, NEXT + 60 * ((i * 3 + k) % 3), yaw=90 * (i + 2 * k), scale=(1.05, 1.05, 0.6))
for i in range(5):                                          # what looks out of the mist between them
    for k in range(6):
        d, s = 700 + 620 * i + dice.uniform(-90, 90), -1650 + 660 * k + dice.uniform(-90, 90)
        if d < 1000 and abs(s) < 400:
            continue
        w = dice.uniform(0.55, 0.75)
        past('Ground', big(dice.choice(('Ground_A', 'Ground_B'))), d, s, LEVEL - dice.choice((10, 35, 60)), yaw=90 * dice.randrange(4), roll=180, scale=(w, w, 0.5))
theirs('Old', 'SM_Dawn_Roof_A', 'blinds', 46, 0, 46, scale=1.5)                       # `blinds` is right below the window, only made to be seen from inside
theirs('Old', 'SM_Dawn_Roof_A_Lamps', 'blinds', 46, 0, 46, scale=1.5)

# The two that machines still build, the same as in the horizon: they place the same blocks at the same time
for label in ('Tower', 'Tower_Down'):
    (x, y, z, yaw, roll), = country.load('dawn', f'{label}_at')
    (cycle, placed, clearance, reach, size), = country.load('dawn', f'{label}_numbers')
    o = strata.PLACES['rise']['at']
    b = p.spawn(unreal.StratumBuilder, f'Rise_{label}', f'{p.tag}/Past', (x - o[0]) * M, (y - o[1]) * M, (z - o[2]) * M, rotation=unreal.Rotator(yaw=yaw, roll=roll))
    b.tags = [*b.tags, PAST]
    p.scenery.remove(b)
    p.put(b, block_mesh=p.mesh(big('Brick')), climber_mesh=p.mesh(big('Climber')), arm_mesh=p.mesh(big('Arm')), lamp_mesh=p.mesh('SM_LightStrip_Warm'),
          lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[40, 5, 40]),
          blocks=[unreal.Transform(location=[v * M for v in q[:3]], rotation=unreal.Rotator(), scale=[q[3] / 80, q[4] / 80, q[5] / 50]) for q in country.load('dawn', f'{label}_blocks')],
          posts=[unreal.Vector(*(v * M for v in q)) for q in country.load('dawn', f'{label}_posts')], cycle=cycle, placed_at_start=int(placed), clearance=clearance, rest_reach=reach, machine_scale=size)

# Lamps. The trail first, in the meters of `stacks`: over the last roof of `dawn` to the dock of `mist`, through the mountain, along the line and around in the tower of `chain`, until right below
TRAIL = [(-157, 293, 37), (-142, 276, 36), (-130, 245, 14), (-130, 215, 14), (-130, 185, 14), (-129, 160, 14), (-128, 135, 14), (-104, 112, 5), (2, 0, 4), (16, -3, 4), (30, -5, 4), (36, -21, 10), (24, -17, 14),
         (34, -4, 17), (46, -10, 20), (58, -17, 23), (76, -6, 20), (81, -20, 20), (76, -36, 22), (92, -40, 26), (99, -24, 29), (105, -42, 32), (118, -47, 33), (127, -49, 38), (144, -47, 43), (156, -49, 51),
         (170, -47, 56), (187, -48, 60)]
TRAIL += [(270 + 32 * i, 0, 48) for i in range(5)] + [(476 + 35 * math.cos(a / 1.3), 35 * math.sin(a / 1.3), 46 - 9 * a) for a in range(8)] + [(526 + 33 * i, 0, 59 + i) for i in range(5)]
for x, y, z in TRAIL:
    k = 0.45 + math.dist((x, y, z), (778, 36, 464)) / 2400          # the same size to the eye
    theirs('Trail', 'SM_LightStrip_Warm', 'stacks', x, y, z, scale=(30 * k, 1.3 * k, 12 * k))

# Cold ones on the towers show how large they are, the warm ones are where somebody lives
for x, y, z, yaw, wide, high, warm in lights:
    land('Lamps', 'SM_LightStrip_Warm' if warm else 'SM_LightStrip', x, y, z, yaw, scale=(20, wide / 4, high / 0.24))
for x, y, z, yaw, pitch, roll, scale in country.load('dawn', 'cold'):
    land('Lamps', 'SM_LightStrip', x, y, z, yaw, pitch, roll, scale)

for name, at, yaw, travel, speed, scale, warm in country.moving():
    o = strata.PLACES['rise']['at']
    a = p.drifter(f'Past_{name}', 'SM_LightStrip_Warm' if warm else 'SM_LightStrip', *((at[k] - o[k]) * M for k in range(3)), yaw, travel=tuple(v * M for v in travel), speed=speed, scale=scale)
    a.tags = [*a.tags, PAST]
    p.scenery.remove(a)

# What all of it stands in front of. Gold close to the mist, where the light of the planet comes in, and a cool one far up
for name, d, s, up, radii, color, more in (
        ('Glow', 3000, 60, -80, (800, 2100, 430), (0.250, 0.165, 0.130), {}),
        ('Above', 3400, 600, 1000, (560, 1050, 500), (0.180, 0.165, 0.215), {}),
        ('Beam', 1750, 250, 260, (210, 230, 760), (0.110, 0.095, 0.105), dict(top=1.0, pitch=-16)),
        ('Pool', 330, 20, LEVEL + 25, (420, 560, 80), (0.180, 0.105, 0.040), {}),
        ('Mist', 1200, 0, LEVEL + 20, (900, 1300, 85), (0.075, 0.055, 0.058), dict(noise=0.45, size=3.0))):
    a = p.haze(f'Past_{name}', EYE[0] - d * M, EYE[1] + s * M, (up - strata.PLACES['rise']['at'][2]) * M, *(v * M for v in radii), color, **more)
    a.tags = [*a.tags, PAST]
    p.scenery.remove(a)

# Everything in Past/ is always loaded, but only shown while the player is in this zone
near, p.batches = p.batches, {k: v for k, v in p.batches.items() if k[0].startswith('Past/')}
n = len(p.scenery)
p.flush()
for a in p.scenery[n:]:
    a.tags = [*a.tags, PAST]
del p.scenery[n:]
p.batches = {k: v for k, v in near.items() if k not in p.batches}

# From the gallery one looks down through the hole at the planet, and through the window at this. Both at once can't be: the front of the planet scene would stand in the window. So there
# is a door between them. Whoever stands right in front of it has the hole behind them: there the planet goes and this comes, and then the door opens
X0, X1, NEAR = DOOR_G[0] - 45, DOOR_G[1] + 61, 2000
for label, name, *box in (('Zone_Past', 'rise drums', END[0] - 100, DX1 + 100, DY0 - 1, EXIT_Y, F - 100, HIGH), ('Zone_Past_Door', 'rise dock', X0, X1, NEAR, DY0, F + 400, TOP),
                          # What Area_planet of place_blinds.py needs here: all of the hall of the town but the place in front of the door
                          ('Zone_Planet_0', 'rise dock', HX0 - 50, HX1 + 100, -HY - 50, NEAR, UNDER - 1, TOP), ('Zone_Planet_1', 'rise dock', X1, HX1 + 100, NEAR, DY0 - 1, UNDER - 1, TOP),
                          ('Zone_Planet_2', 'rise dock', HX0 - 50, X0, NEAR, DY0 - 1, UNDER - 1, TOP), ('Zone_Planet_3', 'rise dock', X0, X1, NEAR, DY0 - 1, UNDER - 1, F + 400)):
    p.zone_box(unreal.StratumZone, label, 'Zones', *box).set_editor_property('zone_name', name)
area = p.spawn(unreal.StratumLoadArea, 'Area_past', f'{p.tag}/Mechanisms')
p.put(area, far_tag=PAST)
p.link(area, zones=[L('Zone_Past'), L('Zone_Past_Door')])
p.door('Rise_Door_Drums', sum(DOOR_G) / 2, BACK_Y + 50, G, yaw=90, opens='control')     # as opens='auto', but it only sees who stands in its way
near = p.zone_box(unreal.StratumZone, 'Near_Rise_Door_Drums', 'Zones', X0, X1, NEAR, DY0 + 260, G - 60, G + 360)
near.set_editor_property('zone_name', 'rise dock')
keeper = p.spawn(unreal.StratumLoadDoor, 'Keeper_Rise_Door_Drums', f'{p.tag}/Mechanisms', sum(DOOR_G) / 2, BACK_Y + 50, G)
p.link(keeper, door=L('Rise_Door_Drums'), approach=[L('Near_Rise_Door_Drums')], areas=[L('Area_past')])

# --- 5. Lamps that stand still ----------------------------------------------------------------------------------------------------------------

p.wall_lamp('Quay_1', 2600, BACK_Y - 60, F + 300, -90, 12, 1700, 190, trail=True, reach=2500)
p.wall_lamp('Quay_2', 900, BACK_Y - 60, G + 300, -90, 10, 1500, 160, trail=True, reach=1100)
p.wall_lamp('Door', 420, BACK_Y - 60, G + 250, -90, 9, 900, 120, trail=True)
p.wall_lamp('Drums_1', 500, DY0 + 80, G + 330, 90, 17, 2100, 190, trail=True, reach=1200)
p.wall_lamp('Drums_2', 3250, DY0 + 80, G + 330, 90, 6.8, 1900, 190, color=COLD)
p.wall_lamp('Drums_3', DX0 + 60, 5350, F + 330, 0, 6.8, 2000, 180, color=COLD)
p.wall_lamp('Exit', EXIT_X, DY1 - 60, F + 420, -90, 9, 1600, 200, color=COLD)
p.lamp('Rise_Drums_Cold', MX - 70, W_Y, HIGH - 300, 32, 2600, strip=0, color=COLD)         # between two of the ropes
p.add('Drums/Lamp', 'SM_LightStrip', MX - 70, W_Y, HIGH - 262, scale=(0.8, 1.4, 0.7))
p.block('Drums/Lamp', MX - 76, MX - 64, W_Y - 6, W_Y + 6, HIGH - 256, HIGH - 189, collide=False)
p.lamp('Rise_Dock_Cold', 1660, 0, TOP - 330, 20, 2600, strip=0, color=COLD)
p.add('Dock/Lamps', 'SM_LightStrip', 1660, 0, TOP - 290, scale=(0.8, 1.6, 0.8))
p.haze('Rise_Dock', 1700, -200, F + 500, 1900, 1200, 900, (0.010, 0.013, 0.018), noise=0.3)
p.haze('Rise_Drums', MX, 4060, F + 260, 1700, 1300, 420, (0.016, 0.015, 0.014), noise=0.4)

# The town leaves again: one sees it from the gallery
p.trigger('Rise_Leaves', 420, 760, BACK_Y - 330, BACK_Y, G - 160, G + 220, [*send(ACT.MOVE_TO_START), (L('Rise_Drum_0'), ACT.POWER_ON, 1.0), (L('Rise_Drum_1'), ACT.POWER_ON, 1.0)], after=('Lever_Rise',))

# --- 6. Sound, zones ----------------------------------------------------------------------------------------------------------------------------

p.sound('Rise_Towers', 'Wind_Open_Loop', -1500, 0, 19000, 0.5, 9000, 0.8)
# What the town passes: wind on two of the beams between the towers, the rope of the other landing, and the edge of the hole in the ceiling
p.sound('Rise_Beam_1', 'Wind_Loop', -2100, -200, 12800, 1.0, 7000, 0.8)
p.sound('Rise_Other', 'Chains_Loop', -620, TOWER_Y - 120, OTHER[1] - 300, 1.0, 8000, 0.75)
p.sound('Rise_Beam_2', 'Wind_Loop', -1500, 700, 32400, 1.0, 7000, 1.1)
p.sound('Rise_Hole', 'Wind_Loop', HX0, 900, UNDER - 100, 0.8, 4500, 0.65)
p.sound('Rise_Dock', 'Cavern_Loop', 1700, 400, F + 900, 0.5, 4200, 0.75)
p.sound('Rise_Drums', 'Works_Loop', MX, W_Y, AXIS, 0.35, 2600, 0.7)
p.sound('Rise_Window', 'Wind_Open_Loop', OUT, 3300, G, 0.5, 4600, 0.85)
p.reflection('Rise_Dock', 1700, 1800, F + 400, 2200)
p.reflection('Rise_Drums', 1700, W_Y, G + 200, 2200)

p.here(701, 5200, -4000, 4000, -9500, 3501, 'rise town')
p.here(-2400, 5200, -6000, 6000, 3500, UNDER, 'rise ride')
p.here(HX0 - 50, HX1 + 100, -HY - 50, DY0 - 1, UNDER - 1, TOP, 'rise dock', without=['blinds'])
p.here(END[0] - 100, DX1 + 100, DY0 - 60, EXIT_Y, F - 100, HIGH, 'rise drums', without=['blinds'])        # the towers beside its planet would stand in the window
p.here(EXIT_X - 700, EXIT_X + 700, DY1, EXIT_Y + 960, F - 100, F + 400, 'rise train', without=['blinds'])
PAST_MIST = dict(fog_density=0.004, fog_color=(0.026, 0.021, 0.029), fog_glow=(0.60, 0.36, 0.22), sun_intensity=0.05, sun_color=(255, 214, 170), sun_pitch=-6.0, sun_yaw=0.0,          # thin in the hall,
                 second_fog_density=0.06, second_fog_height_falloff=0.3, second_fog_height_offset=(LEVEL + 22 - strata.PLACES['rise']['at'][2]) * M - F)                                 # a sea 400 m below
CLEAR = dict(fog_density=0.0)                               # as outside in `blinds`: the planet has its mist in its materials
p.mood('Town', 701, 6000, -6000, 6000, -9500, 3501, blend=1.5, ambient_intensity=0.13, exposure=2.35, **CLEAR)
p.mood('Ride', WALL_X, 6000, -6000, 6000, 3500, UNDER + 700, blend=1.5, ambient_intensity=0.13, exposure=2.35, **CLEAR)
p.mood('Dock', HX0 - 50, HX1 + 50, -HY - 50, BACK_Y + 50, UNDER + 500, TOP, blend=3.5, priority=1, ambient_intensity=0.05, sun_intensity=0.0, **CLEAR)
p.mood('Drums', END[0] - 100, DX1 + 50, DY0 - 50, EXIT_Y - 20, F - 60, HIGH, 'inside', blend=2.0, priority=2, fog_z=F, **PAST_MIST)

# Falls: beside the pier back to it. As soon as the lever was used, into the ceiling, where the town will be soon as well
landing = [{'struct': 'StratumLaterView', 'after': L('Lever_Rise'), 'yaw': 180.0 + p.yaw, 'use_offset': True, 'offset': unreal.Vector(*p.to_map(1500, 1700, F))}]
for name, box in (('Low', (701, 9000, -5000, 5000, -9500, 3501)), ('Ride', (-3200, 9000, -6500, 6500, 3500, UNDER + 1500))):
    zone = p.fall_zone(f'Rise_Fall_{name}', *box, (-300, 0, 0), 0)
    p.link(zone, later_views=landing)
p.fall_zone('Rise_Fall_Dock', HX0, HX1, -HY, BACK_Y, UNDER + 1500, F - 150, (1500, 1700, F), 180)
p.fall_zone('Rise_Fall_Drums', DX0, DX1, DY0, DY1, F - 400, F - 150, (3500, 5500, F), 180)
p.fall_zone('Rise_Fall_Window', END[0] - 5000, DX0 - 150, -3000, 9000, G - 6000, G - 700, (100, OUT_Y, G), 180)

# --- 7. The route of the automatic player ----------------------------------------------------------------------------------------------------------

go = p.go
go('send', 'Carrier_Rise')                      # Lever_Towers has called it long ago, unless the test begins here
go('wait', 'Carrier_Rise', 1)
go('walk', -160, 0, 0)
go('shot', '01_TheTown', 0, 14)
go('walk', 160, 0, 0)
go('walk', 630, 0, 0)
go('walk', 630, -330, 0)
go('walk', 985, -480, 0)
go('walk', 985, -669, 0)
go('walk', 350, -669, 400)
go('walk', 350, -420, 400)
go('walk', 560, -300, 400)
go('walk', 560, 0, 400)
go('shot', '02_TheCage', 2, -2)
go('walk', 800, 30, 400)
go('walk', 800, 330, 400)
go('walk', 965, 500, 400)
go('walk', 965, 712, 400)
go('walk', 300, 715, 800)
go('walk', 312, 540, 800)
go('shot', '03_Roofs', -28, 6)
go('walk', 560, 60, 800)
go('walk', 820, -120, 800)
go('walk', 850, -480, 800)
go('walk', 900, -690, 800)
go('jump', 1046, -690, 1420, -690, 800)
go('walk', 1560, -890, 800)
go('walk', 1985, -890, 800)
go('walk', 2200, -890, 800)
go('shot', '04_Room', 32, -4)
go('walk', 2150, -1100, 800)
go('walk', 2150, -1209, 800)
go('walk', 2770, -1209, 1200)
go('walk', 2740, -1010, 1200)
go('walk', 2726, -780, 1200)
go('shot', '05_Shelter', 12, -18)
go('walk', 2726, -640, 1200)
go('use', 'Lever_Rise')
go('walk', 2600, -540)
go('walk', 2118, -540)
go('sleep', 2)
go('shot', '06_ThePierSinks', 172, -24)
go('sleep', 3)
go('walk', 2600, -540)
go('walk', 2800, -520)
go('walk', 2800, -350)
go('walk', 2140, -350)
go('shot', '07_Towers', 118, 22)
go('walk', 2136, 380)
go('walk', 2136, 500)
go('walk', 1993, 498)
go('walk', 1993, 1172)
go('walk', 1780, 1165)
go('walk', 1690, 960)
go('walk', 1215, 960)
go('walk', 1215, 1149)
go('walk', 1838, 1149)
go('walk', 1660, 980)
go('walk', 1420, 960)
go('shot', '08_TheChair', 188, -6)
go('walk', 1368, 740)
go('walk', 1368, 560)
go('walk', 1980, 560)
go('walk', 1960, 1240)
go('walk', 1960, 1350)
go('ride', 'Rise_Town', 0.692, '09_TheOtherLanding', 153, 4)
go('walk', 1980, 320)
go('walk', 2500, 0)
go('walk', 3400, 0)
go('ride', 'Rise_Town', 0.80, '10_ThePlanet', 14, -22)
go('ride', 'Rise_Town', 0.805, '10b_ToTheSide', -36, -6)
go('walk', 1980, 320)
go('walk', 1980, 1240)
go('ride', 'Rise_Town', 0.968, '11_IntoTheDark', 140, 34)
go('wait', 'Rise_Town', 1)
go('wait', 'Rise_Gate_Quay', 0)
go('walk', 1980, 1600, F)
go('walk', 1900, 1760, F)
go('expect', 'Sphere_Rise')
go('shot', '12_TheQuay', -70, 12)
go('walk', 1640, 1880, F)
go('walk', 1590, 2030, F)
go('walk', 640, 2030, G)
go('walk', 420, 2000, G)
go('sleep', 7)
go('shot', '13_ItLeaves', -52, -16)
go('walk', 100, 2060, G)
go('wait', 'Rise_Door_Drums', 1)
go('walk', 100, 2500, G)
go('shot', '14_Drums', 42, 8)
go('walk', 0, 3480, G)
go('shot', '14b_WhereICameFrom', 180, -12)
go('walk', 100, W_Y, G)
go('walk', 1700, W_Y, G)
go('shot', '15_BetweenThem', 38, 4)
go('walk', DOWN_X, W_Y, G)
go('walk', DOWN_X, W_Y + 1100, F)
go('walk', DOWN_X, 5640, F)
go('shot', '16_TheTrain', 176, 2)
go('walk', EXIT_X, 5640, F)
go('walk', EXIT_X, EXIT_Y, F)

# The town is only beside the pier after Carrier_Rise, and in the views of the ride only where Rise_Town is at that moment: measure these with the shots of the route
p.bench('620_RisePier', -160, 0, 165, 0, 30)
p.bench('621_RiseBalcony', -1910, 2620, 665, -52, 4)
p.bench('622_RiseRoof', 2726, -780, 1365, 12, -18)
p.bench('623_RiseHalfWay', 1980, 560, 19765, 150, 10)
p.bench('624_RiseRoofBack', 2700, -760, 21365, 180, -30)
p.bench('625_RiseQuay', 1500, 1700, F + 165, -70, 10)
p.bench('626_RiseGallery', 420, 2000, G + 165, -52, -30)
p.bench('627_RiseDrums', 100, 2500, G + 165, 42, 8)
p.bench('628_RiseWindow', 0, 3480, G + 165, 180, -12)
p.bench('629_RiseWindowEnd', END[0] + 60, 2920, G + 165, 180, -22)
p.bench('630_RiseCage', 560, 0, 565, 2, -2)
p.bench('631_RiseRoom', 2200, -890, 965, 32, -4)

# The gangway is beside the way: block L2 of Tools/strata_loops.txt, all others stay as they are
way, p.route = p.route, []
go('part', 100, 2500, G)
go('walk', 100, OUT_Y, G)
go('walk', -200, OUT_Y, G)
go('walk', -1700, OUT_Y, G)
go('shot', 'L2_1_Gangway', 184, 0)
go('walk', END[1] + 40, OUT_Y, G)
go('walk', END[1] - 110, OUT_Y + 20, G)            # straight through the gate first, or one catches on the end of its railing
go('walk', END[0] + 130, 2950, G)
go('shot', 'L2_2_WhereICameFrom', 180, -14)
go('shot', 'L2_3_Below', 180, -42)
go('shot', 'L2_4_Left', 232, -14)
go('shot', 'L2_5_Right', 126, -14)
go('walk', END[1] - 130, 2960, G)
go('shot', 'L2_6_TheOtherGlass', 196, -16)
go('walk', END[1] - 110, OUT_Y + 20, G)
go('walk', END[1] + 40, OUT_Y, G)
go('shot', 'L2_7_Back', 12, 0)
go('walk', -200, OUT_Y, G)
go('walk', 60, OUT_Y, G)
go('walk', 100, W_Y, G)
path = os.path.join(HERE, '..', 'strata_loops.txt')
with open(path, encoding='utf-8') as f:
    blocks = [b.strip('\n') for b in re.split(r'(?m)^(?=# loop )', f.read())]
new = '\n'.join(['# loop L2', '# from Sphere_Rise', *p.route, 'done'])
i = next((i for i, b in enumerate(blocks) if b.split()[:3] == ['#', 'loop', 'L2']), len(blocks))
blocks[i:i + 1] = [new]
with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n\n'.join(b for b in blocks if b) + '\n')
p.route = way
# --- A stream of air, only to look at ---------------------------------------------------------------------

p.stream('Rise_Stream', 7, ((13000, -9000, 2000), (15000, -6500, 14000), (12500, -8500, 26000), (15000, -6000, 38000)), power=1.4, speed=10, color=(0.040, 0.042, 0.046))

RESULT = p.finish()
