"""Stratum 1, the shaft itself: walls, what grew on them, the round pillar, and the light in it. 200 x 200 m, open above and below. Units are cm.

Nothing here can be reached, that is what `cell`, `rim`, `power`, `crane` and `ring` are for. Everything keeps away from their routes (links/<place>.json),
so run this one again after a route has changed much. -X is the wall with the first door, +X the one with the ring.
"""
import importlib
import json
import math
import os
import random
import re
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import growth_shapes
import keep_out
import place_lib
import round_place
import strata
for module in (growth_shapes, keep_out, place_lib, round_place):
    importlib.reload(module)
from place_lib import COLD

p = place_lib.Place('shaft', seed=60)
r = p.rng
HALF, Z_MIN, Z_MAX = 10000, -40000, 46000
RING_Y, RING_Z, RING_R = strata.RING[1], strata.RING[2], 2200      # the dark ring in the wall at +X: the end of the game
PILLAR_R = 12                       # meters, as in the names of the round meshes
PILLAR_WORKED = (-5000, -1000)      # this part of the pillar is hollow and belongs to `power`

# --- What has to stay free -------------------------------------------------------

way = []
for name in ('cell', 'rim', 'power', 'crane', 'ring'):
    path = f'{place_lib.LINKS}/{name}.json'
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            route = json.load(f)['route']
        if name == 'ring' and 'use Lever_Ring' in route:        # after it one goes home over ways that are known from other places, except for the ride, see HOME
            route = route[:route.index('use Lever_Ring')]
        way += [line for line in route if name != 'cell' or 'walk -99' in line]
RIDES = [((-9000, -8300, -4000), (5000, -8300, -4000))]      # the gantry along the wall at -Y
SIGHTS = [      # nothing may stand in these views: name, from, to, radius
    ('ring from the first door', (-9700, 500, 165), (9400, RING_Y, RING_Z), 2600),
    ('ring from below', (-1500, 4000, -2300), (9400, RING_Y, RING_Z), 1800),
    ('first door from the ring', (9500, RING_Y, RING_Z), (-9900, 500, 200), 900),
    ('lamps up to the ring', (9700, RING_Y, -7300), (9700, RING_Y, 7400), 900),         # Row_Power_* in place_power.py, and the one below the ring
    *((f'lamps at {z} from the lever', (3400, 150, -2850), (9700, RING_Y, z), 1100) for z in (-6000, -3500, -1000, 1500, 4000, 6500)),
    ('lamps up to the ring from the loft', (-6700, -9900, -3800), (9700, RING_Y, 3000), 900),
    ('ring from the loft', (-6700, -9900, -3800), (9400, RING_Y, RING_Z), 1700),
    ('lamps on the wall at -Y', (-7700, -9750, -1500), (7900, -9750, -1500), 700),
    ('lamps on the wall at +Y', (-7800, 9750, 2300), (7800, 9750, 2300), 900),
    ('lamps on the wall at -X', (-9750, -6500, 3900), (-9750, 7500, 3900), 700),
    *((f'{name} from the pier of the ring', (4650, 7862, 9165), at, 700) for name, at in (
        ('lamps up to the ring', (9700, RING_Y, -4000)), ('lamps at +X', (9700, 600, -8300)), ('amber', (5800, -9700, -11400)), ('teal', (300, -9700, -11500)),
        ('sparks', (-9700, -7000, -13500)), ('pale', (-9700, -1500, -12900)), ('lamps at -Y', (-2000, -9700, -8900)), ('lamps at -X', (-9700, 2000, -10000)))),
    ('hook from the long lift', (-9950, -4000, -11700), (-4000, -4700, -9500), 1700),
]
keep = keep_out.KeepOut(way, RIDES, SIGHTS)
# Lift_Home of `ring`: the platform and its mast, 90 m along the wall at +Y. It is not in RIDES, that would choose all places in the shaft anew. What would stand in it is left out, or pressed flat,
# after its random numbers were taken
HOME = ((3330, 9000, -260), (3990, 9590, 9480))


def in_home(low, high):
    return all(low[k] < HOME[1][k] and high[k] > HOME[0][k] for k in range(3))



# --- Walls --------------------------------------------------------------------------

SIDES = {'South': (lambda u: (-HALF, u), 0), 'North': (lambda u: (HALF, u), 180), 'West': (lambda u: (u, -HALF), 90), 'East': (lambda u: (u, HALF), -90)}
PANELS = ('SM_Wall_Shaft_A', 'SM_Wall_Shaft_B', 'SM_Wall_Shaft_C')
WORKED = [      # built by the places themselves: side, u from and to, z from and to. Panels in between are left out
    ('South', 0, 1000, 0, 1000),                    # the first door
    ('South', -2000, -1000, 0, 1000),               # Door_Short
    ('South', 1000, 5000, -1000, 2000),             # the tank
    ('South', -5000, -3000, -5000, -4000),          # lobby of the long lift
    ('South', -5000, -3000, -13000, -10000),        # first opening of the long lift
    ('West', 3000, 7000, -5000, -3000),             # engine hall
    ('West', -8000, -5000, -5000, -2000),           # the loft where the rails end
    ('East', 5000, 7000, -1000, 1000),              # through the old structure
    ('East', 1000, 5000, -1000, 1000),              # the hall of the hoist
    ('East', 3000, 5000, 1000, 2000),               # and the box above its gangway
    ('North', 2000, 8000, 8000, 14000),             # the ring
    ('North', -8000, -4000, -3000, 6000),           # the gap, see below: from the first door one looks through it
]
GAP = (-8000, -4000, -3000, 6000)


def left_out(side, u, z):
    return any(s == side and u0 <= u < u1 and z0 <= z < z1 for s, u0, u1, z0, z1 in WORKED)


def forward(yaw):
    a = math.radians(yaw)
    return math.cos(a), math.sin(a)


PIPES = {}                              # where a pipe stands: (side, u): [z, ...]
for side, (at, yaw) in SIDES.items():
    fx, fy = forward(yaw)
    for z in range(Z_MIN, Z_MAX, 1000):
        for i in range(20):
            u = -HALF + 500 + i * 1000
            if not left_out(side, u, z):
                x, y = at(u)
                # Under the first ledge its pipes would come out of the floor there. The walls above begin at -5
                low = side == 'South' and z == -1000 and -2000 <= u < 1000
                p.add(f'Walls/{side}_{(z - Z_MIN) // 10000}', r.choice(PANELS), x, y, z, yaw=yaw, scale=(1, 1, 0.997 if low else 1), collide=True)
        for u in (-8200, -7900, -5400, 4300, 4600, 8300):
            x, y = at(u)
            if not left_out(side, u, z) and keep.free((x - 260, y - 260, z), (x + 260, y + 260, z + 1000), 300, views=False):
                p.add(f'Walls/{side}_{(z - Z_MIN) // 10000}', 'SM_Pipe', x + fx * 160, y + fy * 160, z, yaw=yaw)
                PIPES.setdefault((side, u), []).append(z)
    # The oldest masses, half sunk into the wall
    for _ in range(34):
        z, u, s = r.uniform(Z_MIN, Z_MAX - 5000), r.uniform(-7000, 7000), r.uniform(0.5, 1.3)
        x, y = at(u)
        w = 2600 * s
        low = (x - (w if side in ('East', 'West') else 2300 * s), y - (w if side in ('South', 'North') else 2300 * s), z)
        high = (x + (w if side in ('East', 'West') else 2300 * s), y + (w if side in ('South', 'North') else 2300 * s), z + 5000 * s)
        if keep.free(low, high, 1500) and not any(s0 == side and u0 < u + w and u1 > u - w and z0 < high[2] and z1 > z for s0, u0, u1, z0, z1 in WORKED):
            p.add(f'Mega/{side}', r.choice(('SM_Mega_A', 'SM_Mega_B')), x, y, z, yaw=yaw, scale=(s, s, s))
for (side, u), there in PIPES.items():  # where the way of a player takes a piece out of a pipe, both ends go back into the wall
    (x, y), yaw = SIDES[side][0](u), SIDES[side][1]
    fx, fy = forward(yaw)
    for z in there:
        for end, gone, roll in ((z + 1000, z + 1000, 0), (z, z - 1000, 180)):
            if gone not in there and Z_MIN <= gone < Z_MAX and keep.free((x - 260, y - 260, end - 260), (x + 260, y + 260, end + 260), 200, views=False):
                p.add('Walls/Elbows', 'SM_Shaft_Elbow', x + fx * 160, y + fy * 160, end, yaw=yaw, roll=roll)
for cx in (-HALF, HALF):                # the wall planes leave a crack in the corners
    for cy in (-HALF, HALF):
        for z in range(Z_MIN, Z_MAX, 10000):
            p.block('Walls/Corners', cx - 120, cx + 120, cy - 120, cy + 120, z, z + 10000, collide=False)

# --- The round pillar ------------------------------------------------------------------

for z in range(Z_MIN, Z_MAX, 1000):
    if not PILLAR_WORKED[0] <= z < PILLAR_WORKED[1]:
        p.rows(f'Pillar/{(z - Z_MIN) // 10000}', round_place.round_room(PILLAR_R, 1000, z=z, side='Out', seed=r.random(), style='shaft'))
for low, high in ((Z_MIN, PILLAR_WORKED[0]), (PILLAR_WORKED[1], Z_MAX)):        # its core, so that no light comes through the joints
    p.block('Pillar/Core', -760, 760, -760, 760, low, high)

# --- What grew: layers, masses, floors ---------------------------------------------------

LAYERS, LAYER_HALF = ('SM_Layer_A', 'SM_Layer_B', 'SM_Layer_C', 'SM_Layer_D'), 2200
left = []


def grow(name, x, y, z, yaw=0.0, s=1.0, pitch=0.0, roll=0.0, space=900.0, views=True, group=None):
    b = p.mesh(name).get_bounding_box() if p.mesh(name) else None
    if not b:
        return False
    low, high = keep_out.turned_box(x, y, z, yaw, [v * s for v in (b.min.x, b.min.y, b.min.z)], [v * s for v in (b.max.x, b.max.y, b.max.z)], pitch, roll)
    why = 'route' if keep.distance(low, high) < space else views and keep.hides(low, high)
    if why:
        left.append(f'{name} at {x:.0f} {y:.0f} {z:.0f}: {why}')
        return False
    deep = s
    if in_home(low, high):
        left.append(f'{name} at {x:.0f} {y:.0f} {z:.0f}: Lift_Home')
        if not name.startswith('SM_Layer') or y < 9900:
            return True                 # as if it stood there
        deep = s * (y - HOME[1][1] - 10) / (y - low[1])         # a layer of the wall behind the mast: it only comes less far out
    p.add(group or f'Grown/{int((z - Z_MIN) // 10000)}_{"N" if x > 0 else "S"}{"E" if y > 0 else "W"}', name, x, y, z, yaw=yaw, pitch=pitch, roll=roll, scale=(deep, s, s))
    return True


def on_face(face, u, out=0.0):
    at, yaw = SIDES[face]
    fx, fy = forward(yaw)
    x, y = at(u)
    return x + fx * out, y + fy * out, yaw


def layer(face, u, z, s, roll, space=900.0):
    x, y, yaw = on_face(face, u, -r.uniform(5, 60))
    up = unreal.Rotator(roll=roll, pitch=0, yaw=yaw).get_up_vector() * (LAYER_HALF * s)
    if any(s0 == face and u0 < u + LAYER_HALF * s and u1 > u - LAYER_HALF * s and z0 < z + LAYER_HALF * s and z1 > z - LAYER_HALF * s for s0, u0, u1, z0, z1 in WORKED):
        return False
    return grow(r.choice(LAYERS), x - up.x, y - up.y, z - up.z, yaw, s, roll=roll, space=space)


for face in SIDES:                      # stretches of newer wall: more and larger ones, the farther from the player
    for z0, dz, n, s0, s1 in ((-33000, 6000, 9, 1.0, 1.7), (-20000, 5000, 9, 0.9, 1.5), (-9500, 3000, 10, 0.7, 1.3), (-3000, 2500, 9, 0.45, 0.9), (2500, 2500, 9, 0.45, 0.95),
                              (8000, 3000, 9, 0.6, 1.2), (16000, 4500, 10, 0.9, 1.5), (27000, 6000, 9, 1.0, 1.7), (39000, 5000, 8, 1.1, 1.8)):
        placed = 0
        for _ in range(n * 7):
            s = r.uniform(s0, s1)
            edge = HALF - LAYER_HALF * s * 0.8
            placed += layer(face, r.uniform(-edge, edge), z0 + r.uniform(-dz, dz), s, r.choice((0, 90, 180, 270)), 420 if s < 0.7 else 900)
            if placed == n:
                break
    for _ in range(26):                 # masses that step out
        s = r.uniform(0.7, 1.5)
        u, z = r.uniform(-7800, 7800), r.uniform(Z_MIN + 3000, Z_MAX - 4000)
        x, y, yaw = on_face(face, u, -20)
        name = f'SM_Overgrown_{r.choice("AB")}'
        if not any(s0 == face and u0 < u + 1600 * s and u1 > u - 1600 * s and z0 < z + 5600 * s and z1 > z for s0, u0, u1, z0, z1 in WORKED):       # not in front of an opening
            grow(name, x, y, z, yaw, s, space=1200)

# Floors that once started to close the shaft. The light falls past their torn edges
for x, y, z, yaw, s in ((5600, 5500, 17500, 0, 1.0), (-5200, -5400, 23500, 90, 1.05), (4900, -5000, -13500, 180, 1.0), (-5300, 5000, -22000, 270, 1.05), (-4700, 4600, 33500, 180, 1.05),
                        (4900, -5000, 37500, 0, 1.1), (5200, 5100, 42000, 90, 1.1), (-5000, -4700, 44500, 270, 1.1), (5200, 4700, -31000, 90, 1.1)):
    if grow('SM_Broken_Floor', x, y, z, yaw, s, group='Grown/Floors', views=z < 30000):
        for _ in range(12):
            grow(f'SM_Hanging_{r.choice("ABCCC")}', x + r.uniform(-3600, 3600) * s, y + r.uniform(-3600, 3600) * s, z - 60 + r.uniform(0, 120), r.choice((0, 90, 180, 270)),
                 r.uniform(0.45, 1.1), group='Grown/Hanging')
        for _ in range(3):
            grow('SM_Shaft_Drape', x + r.uniform(-3800, 3800) * s, y + r.uniform(-3800, 3800) * s, z - 40, r.uniform(0, 360), r.uniform(0.7, 1.1), group='Grown/Hanging')
for (group, name, _), rows in list(p.batches.items()):      # and below the oldest masses, or their lower edge is a clean line
    if group.startswith('Mega/'):
        side = group[5:]
        for x, y, z, yaw, _, _, (s, _, _) in list(rows):
            fx, fy = forward(yaw)
            for _ in range(3):
                a, out = r.uniform(-2100, 2100) * s, r.uniform(0.35, 0.95) * 1900 * s
                hx, hy = (x + fx * out, y + a) if side in ('South', 'North') else (x + a, y + fy * out)
                grow(f'SM_Hanging_{r.choice("AABC")}', hx, hy, z + r.uniform(20, 160), yaw + r.choice((0, 90, 180, 270)), r.uniform(0.5, 0.95), group='Grown/Below')

# --- Doors, balconies and stairs without a goal ---------------------------------------------


def carried(group, x, y, below, yaw, reach, wide, deep=230):
    """What holds a slab at the wall: two braces, and a beam under its outer edge. x, y: at the wall, in the middle of the slab. `below`: its lower side. `yaw`: away from the wall."""
    fx, fy = forward(yaw)
    slope = math.degrees(math.atan2(deep, reach - 40))
    for side in (-1, 1):
        q = side * (wide / 2 - 46)
        p.turned(group, x + fx * (reach - 40) / 2 - fy * q, y + fy * (reach - 40) / 2 + fx * q, below - deep / 2 + 4, math.hypot(deep, reach - 40) + 16, 18, 18, yaw, pitch=slope, collide=False)
        p.turned(group, x + fx * 6 - fy * q, y + fy * 6 + fx * q, below - deep + 70, 14, 44, 130, yaw, collide=False)         # its foot
    p.turned(group, x + fx * (reach - 44), y + fy * (reach - 44), below + 2, 19, wide - 30, 19, yaw, collide=False)


for _ in range(46):
    face, u, z = r.choice(list(SIDES)), r.uniform(-8800, 8800), r.uniform(-9000, 16000)
    kind = r.choice(('closed', 'open', 'half', 'half'))
    x, y, yaw = on_face(face, u, 62)
    if not grow('SM_Door_Blind', x, y, z, yaw, space=700, group='Lost/Doors'):
        continue
    fx, fy = forward(yaw)
    if kind != 'closed':
        p.add('Lost/Doors', 'SM_Door_Glow', x - fx * 12, y - fy * 12, z, yaw=yaw)
    if kind != 'open':
        p.add('Lost/Doors', 'SM_Door', x + fx * 14, y + fy * 14, z + (205 if kind == 'half' else 0), yaw=yaw, scale=(1, 0.985, 0.985 if kind == 'closed' else 0.4))
for _ in range(26):
    x, y, yaw = on_face(r.choice(list(SIDES)), r.uniform(-8800, 8800), 40)
    grow('SM_Balcony', x, y, r.uniform(-9000, 16000), yaw, space=700, group='Lost/Balconies')
for face, u, z, along, flights, missing in (('West', -6800, 1300, 1, 4, (2,)), ('West', 3600, 5300, -1, 3, ()), ('East', -7200, 3400, 1, 4, (1,)), ('North', 5200, 1800, -1, 4, (3,)),
                                            ('North', -8000, 4600, 1, 3, ()), ('South', 6500, 5200, 1, 5, (2,)), ('South', -8600, 1500, 1, 3, (1,)), ('East', 2500, -8600, -1, 3, ())):
    x, y, yaw = on_face(face, u, 250)
    a = math.radians(yaw + 90)
    dx, dy = math.cos(a) * along, math.sin(a) * along
    for i in range(flights):
        back = i % 2
        sign = -1 if back else 1
        fx, fy = x + dx * 1600 * back, y + dy * 1600 * back
        if i not in missing:
            grow('SM_Stair_Concrete', fx, fy, z + i * 1000, math.degrees(math.atan2(dy * sign, dx * sign)), group='Lost/Stairs')
        ends = [(fx + dx * sign * 1795, fy + dy * sign * 1795, z + (i + 1) * 1000 - 3)] + ([(fx - dx * sign * 195, fy - dy * sign * 195, z - 3)] if i == 0 else [])
        for ex, ey, top in ends:                # landings, 80 deep in the wall, or stairs and landings float in front of it
            wx, wy = (round(v) for v in forward(yaw))
            low, high = (ex - 200 - 130 * (wx > 0), ey - 200 - 130 * (wy > 0), top - 45), (ex + 200 + 130 * (wx < 0), ey + 200 + 130 * (wy < 0), top)
            if keep.free(low, high, 900):
                p.block('Lost/Stairs', low[0], high[0], low[1], high[1], low[2], high[2], collide=False)
                carried('Lost/Stairs', ex - 250 * wx, ey - 250 * wy, low[2], yaw, 450, 400)

# A door that somebody left half open, on the wall that one looks down along from the bridge of `ring`. Below X = 2900 one of the old masses hides everything there, and at X = 5300 goes
# the lift of the ring
x, z = 3300, 10100
if keep.free((x - 400, HALF - 520, z - 260), (x + 400, HALF, z + 560), 900, views=False):
    p.block('Lost/Doors', x - 240, x + 240, HALF - 460, HALF + 80, z - 34, z, collide=False)
    carried('Lost/Doors', x, HALF, z - 34, -90, 450, 440)
    p.rail('Lost/Doors', x - 236, HALF - 454, x + 236, HALF - 454, z)
    for side in (-1, 1):
        p.rail('Lost/Doors', x + 236 * side, HALF - 450, x + 236 * side, HALF - 20, z)
    p.add('Lost/Doors', 'SM_Door_Blind', x, HALF - 62, z, yaw=-90)
    p.add('Lost/Doors', 'SM_Door_Glow', x, HALF - 50, z, yaw=-90)
    p.add('Lost/Doors', 'SM_Door', x, HALF - 76, z + 205, yaw=-90, scale=(1, 0.985, 0.4))
    p.lamp('Shaft_Door', x, HALF - 190, z + 452, 60, 1700, yaw=-90, strip=150, glow=300)
    p.block('Lost/Doors', x - 80, x + 80, HALF - 200, HALF, z + 456, z + 468, collide=False)
else:
    left.append(f'door at {x} {z}')
    print('NO DOOR', keep.distance((x - 400, HALF - 520, z - 260), (x + 400, HALF, z + 560)))

# And a platform around the pillar, halfway down in the last view of `ring`
RING_AT = 5200
if keep.free((-1600, -1600, RING_AT - 300), (1600, 1600, RING_AT + 400), 900, views=False):       # so thin a ring hides nothing
    p.rows('Pillar/Platform', round_place.ring_ledge(PILLAR_R, RING_AT, 0, 360, side='Out'))
    p.ring_of_blocks('Pillar/Platform', 0, 0, RING_AT + 520, 1262, 90, 46, 24)
    for i, a in enumerate((12, 62, 108, 205, 290)):
        c, s = round_place.direction(a)
        rows, (x, y, z) = round_place.bracket_lamp(1222 * c, 1222 * s, RING_AT + 300, a)
        p.rows('Pillar/Platform', rows)
        p.lamp(f'Shaft_Platform_{i}', x, y, z, 34, 1300, strip=0, glow=280)
else:
    left.append('platform around the pillar: route')
    print('NO PLATFORM', keep.distance((-1600, -1600, RING_AT - 300), (1600, 1600, RING_AT + 400)))

# --- Bridges that nobody can reach -------------------------------------------------------------

for z, offset, along_x, gone in ((14200, -6200, True, (9, 10, 11)), (19800, 3300, False, ()), (24600, -7400, True, ()), (31000, 5200, True, (4,)), (-9200, 6900, True, (12, 13)),
                                 (-14600, -3600, False, ()), (-19200, 2600, True, (7, 8)), (-24800, -6600, False, ()), (-31500, 4200, True, ()), (7600, -8800, True, (15,))):
    there = []
    for i in range(20):
        u = -HALF + i * 1000
        x, y, yaw = (u, offset, 0) if along_x else (offset, u, 90)
        if i in gone or not keep.free((x - 200, y - 200, z - 400), (x + 1000, y + 1000, z + 200), 1200, views=False):
            continue
        there.append(i)
        p.add(f'Bridges/{int(z - Z_MIN) // 20000}', 'SM_Shaft_Bridge', x, y, z, yaw=yaw)
    # A half that is left of a broken bridge hangs on ropes from its wall, two at its end and two half way, or it floats
    if there and p.mesh('SM_Shaft_Bridge'):
        wide = p.mesh('SM_Shaft_Bridge').get_bounding_box().max.y - 12
        first = next((i for i in range(20) if i not in there), None)
        last = next((i for i in reversed(range(20)) if i not in there), None)
        for wall, end in ((-HALF, first), (HALF, last)):
            long = 0 if end is None else (end * 1000 if wall < 0 else (19 - end) * 1000)
            for part in (1.0, 0.5):
                run, up = long * part - 60, max(long, 4000) * 0.45
                if long < 2000:
                    continue
                for side in (-wide, wide):
                    u = wall + math.copysign(run, -wall)
                    a = (u, offset + side, z + 10) if along_x else (offset + side, u, z + 10)
                    b = (wall, offset + side, z + up) if along_x else (offset + side, wall, z + up)
                    points = [tuple(a[k] + (b[k] - a[k]) * j / 20 for k in range(3)) for j in range(1, 20)]
                    if not keep.free_path(points, 20, 700, views=True) or any(in_home([v - 20 for v in q], [v + 20 for v in q]) for q in points):
                        left.append(f'rope of a bridge from {a} to {b}')
                        continue
                    p.add(f'Bridges/Ropes_{int(z - Z_MIN) // 20000}', 'SM_Cable', *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(up - 10, run)),
                          scale=(math.dist(a, b) / 1000, 2.0, 2.0))

# --- The hook --------------------------------------------------------------------------------------
# It goes up and down in the depth for ever. The first opening of the long lift looks at it, 60 m away

HOOK, HOOK_LOW, HOOK_WAY, HOOK_K = (-5200, -4650), -11300, 2000, 1.45      # the upper end of its block at the lowest place, how far it goes up (not more: it has to be in the opening of the long lift at any time), size
thing = p.drifter('Shaft_Hook', 'SM_Shaft_Hook', *HOOK, HOOK_LOW, travel=(0, 0, HOOK_WAY), speed=130.0, phase=0.2, scale=(HOOK_K, HOOK_K, HOOK_K))
for i in range(3):                              # these go with it, and above its highest place they run inside of those that stand still
    a = p.single(f'Shaft_Hook_Ropes_{i}', 'SM_Shaft_Ropes', *HOOK, HOOK_LOW - 250 + 2000 * i, scale=(HOOK_K, HOOK_K, 1))
    if thing:
        p.attach(a, thing, 'mesh')
# Small lamps on the side one sees from the long lift: at the ends of the railing and on the block, and below the platform a work lamp that shines on the hook
if thing:
    for i, (x, y, z, wide, high) in enumerate(((-397, -700, -1010, 0.10, 1.4), (-397, 700, -1010, 0.10, 1.4), (-304, -560, -290, 0.08, 1.2), (-304, 560, -290, 0.08, 1.2), (-400, 0, -1156, 0.55, 1.6))):
        p.attach(p.single(f'Shaft_Hook_Lamp_{i}', 'SM_LightStrip_Warm', HOOK[0] + HOOK_K * x, HOOK[1] + HOOK_K * y, HOOK_LOW + HOOK_K * z, 180, scale=(2, wide, high)), thing, 'mesh')
    light = p.attach(p.lamp('Shaft_Hook_Work', HOOK[0] - HOOK_K * 560, HOOK[1], HOOK_LOW - HOOK_K * 1450, 1500, 3200, strip=0), thing, 'mesh')
    p.light_area(light, ['Here_descent_0'])      # only from the lift. Rust and old paint are dark, so it takes a strong one
z = HOOK_LOW + HOOK_WAY - 60
while z < Z_MAX:
    p.add('Hook/Ropes', 'SM_Shaft_Ropes', *HOOK, z, scale=(HOOK_K * 1.02, HOOK_K * 1.02, 1))
    z += 2000

# --- Cables and hoses ------------------------------------------------------------------------------


def span(name, a, b, s=1.0, sag=2700, space=800.0):
    """Something that hangs between two points about 200 m apart, with a plate and a sleeve where it goes into the wall."""
    length, flat = math.dist(a, b), math.hypot(b[0] - a[0], b[1] - a[1])
    points = [tuple(a[k] + (b[k] - a[k]) * i / 40 - (sag * s * 4 * (i / 40) * (1 - i / 40) if k == 2 else 0) for k in range(3)) for i in range(41)]
    if not keep.free_path(points[1:-1], 130 * s, space, views=True) or any(in_home([v - 130 * s for v in q], [v + 130 * s for v in q]) for q in points):
        left.append(f'{name} from {a} to {b}')
        return
    for x, y, z in (a, b):
        k = 0 if abs(x) >= abs(y) else 1
        out = -math.copysign(1, (x, y)[k])
        for half, far in ((230 * s, 90), (150 * s, 260)):
            low, high = [x - half, y - half, z - half], [x + half, y + half, z + half]
            low[k], high[k] = sorted(((x, y)[k] - out * 60, (x, y)[k] + out * far))
            p.block('Grown/Sockets', low[0], high[0], low[1], high[1], low[2], high[2], collide=False)
    p.add('Grown/Spans', name, *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(length / 20000, s, s))


for _ in range(9):
    a, b = r.sample(list(SIDES), 2)
    (x0, y0, _), (x1, y1, _) = on_face(a, r.uniform(-8500, 8500), 50), on_face(b, r.uniform(-8500, 8500), 50)
    z = r.choice((r.uniform(-20000, -6000), r.uniform(6000, 36000)))
    if math.dist((x0, y0), (x1, y1)) > 9000:
        span('SM_Span_Hose', (x0, y0, z), (x1, y1, z + r.uniform(-2500, 2500)), r.uniform(1.0, 1.7), 2700)
for face in SIDES:
    for z in (-7400, -2300, 3700, 9300, 13800):
        drop = 0
        for u in range(-9000, 8000, 2000):
            if r.random() < 0.3:
                drop = r.choice((-420, -260, -120, 0, 150, 300))
            if r.random() < 0.45:
                continue
            x, y, yaw = on_face(face, u if SIDES[face][1] in (0, -90) else u + 2000, 45)
            if not any(s0 == face and u0 < u + 2000 and u1 > u and z0 < z + drop + 100 and z1 > z + drop - 600 for s0, u0, u1, z0, z1 in WORKED):
                grow('SM_Shaft_Garland', x, y, z + drop, yaw, r.uniform(0.92, 1.0), space=450, group=f'Grown/Garlands_{face}')

# --- Light --------------------------------------------------------------------------------------------

# Pale mist deep in three corners, behind the masses, so that these stand in front of it as black shapes. Two soft volumes each: a single one shows its outline
for label, x, y, z, rx, ry, rz, pitch, k in (('A', 5000, -9700, 2500, 6200, 2500, 14500, 7, 0.85), ('A_Low', 3600, -9600, -7200, 7200, 2600, 6500, -9, 0.68),
                                             ('B', -6600, -9300, 9000, 5400, 2600, 13000, -8, 0.6), ('B_Low', -4500, -9500, -10800, 7000, 2700, 6000, 10, 0.64),
                                             ('C', 6300, 9700, 600, 6400, 2400, 12500, -7, 0.42), ('C_Low', 3600, 9700, -9000, 7600, 2600, 6400, 8, 0.52)):
    p.haze(f'Shaft_{label}', x, y, z, rx, ry, rz, (0.082 * k, 0.119 * k, 0.166 * k), noise=-1.3 if label.endswith('Low') else -2.2, pitch=pitch)
# Behind the pillar and behind the hook, as seen from the first opening of the long lift. Two that are wider than the shaft: small ones side by side are round patches with black between them
p.haze('Shaft_Deep', 6300, 500, -11500, 3300, 17000, 5700, (0.050, 0.073, 0.101))         # not higher: the crane rides over them, and whoever is inside of one does not see it
p.haze('Shaft_Hook', 2600, -3500, -13000, 2400, 13000, 6800, (0.034, 0.049, 0.068))
p.haze('Shaft_Above', -4500, -4300, 30000, 4000, 4000, 21000, (0.12, 0.175, 0.25), top=1.0)
p.haze('Shaft_Thin', 4200, 5200, 32000, 1900, 1900, 17000, (0.085, 0.125, 0.18), top=1.0, pitch=6)
for i, (x, y, z, reach, flat) in enumerate(((3000, -5200, -13500, 6000, 1300), (4500, 3500, -14500, 7000, 1700), (-1500, -4500, -19000, 8000, 2400), (3000, -4500, -25000, 8500, 3000),
                                            (-2500, -4200, -33000, 9000, 3600), (5000, 5000, 19500, 5200, 1100), (-5500, -5000, 25500, 4800, 1200))):
    p.haze(f'Shaft_Mist_{i}', x, y, z, reach, reach, flat * (1.7 if z < 0 else 1.0), tuple(c * (1 + max(0, -z - 12000) / 14000) for c in (0.050, 0.070, 0.097)), noise=0.35 if z < 0 else 1.0, size=4.0 + i * 0.7)
for i, (x, y, z) in enumerate(((3500, -8400, -13500), (8400, 6200, -12000), (4000, 9700, 16500), (-3500, -9700, 21000), (-9700, 7600, 6400))):
    p.lamp(f'Shaft_Lamp_{i}', x, y, z, 1500, 14000, color=COLD, glow=3400, strip=400 if i > 1 else 0)          # the first two hang free, close to a wall they burn a white patch into it
for _ in range(60):                     # single cold lamps, only their glow
    face, u, z = r.choice(list(SIDES)), r.uniform(-9000, 9000), r.uniform(Z_MIN, Z_MAX)
    if not left_out(face, u, z):
        x, y, yaw = on_face(face, u, 70)
        p.add('Light', 'SM_LightStrip', x, y, z, yaw=yaw)
        fx, fy = forward(yaw)
        p.turned('Light', x - fx * 40, y - fy * 40, z + 5, 76, 10, 10, yaw, collide=False)      # its arm
for _ in range(34):                     # windows of something that is still awake, far away from the way
    face, u0, z0 = r.choice(list(SIDES)), r.uniform(-9000, 7000), r.choice((r.uniform(Z_MIN, -9000), r.uniform(15500, Z_MAX - 2000)))
    for _ in range(r.randint(3, 11)):
        x, y, yaw = on_face(face, u0 + r.randrange(0, 9) * 240, 60)
        p.add('Light', 'SM_LightStrip_Warm', x, y, z0 + r.randrange(0, 5) * 380, yaw=yaw, scale=(1, r.choice((0.15, 0.3, 0.3, 0.6)), 1.8))
awake = random.Random('awake')          # and a few smaller ones where one looks straight across. Without them nothing there tells how far away the other wall is
for i in range(16):
    face, u0, z0 = list(SIDES)[i % 4], awake.uniform(-9000, 7600), awake.uniform(-8200, 15000)
    for k in range(awake.randint(2, 6)):
        u, z = u0 + awake.randrange(0, 7) * 190, z0 + awake.randrange(0, 4) * 340
        x, y, yaw = on_face(face, u, 58)
        if not left_out(face, u, z) and keep.free((x - 80, y - 80, z - 80), (x + 80, y + 80, z + 80), 2500, views=False):
            p.add('Light', 'SM_LightStrip_Warm', x, y, z, yaw=yaw, scale=(1, awake.choice((0.12, 0.2, 0.28)), 1.3))

# --- What one sees when the first door opens: cold air behind the pillar, and left of it a gap in the far wall with a second space behind --------------------

p.haze('Shaft_Pillar', 8900, 300, 1700, 1000, 6000, 8000, (0.036, 0.053, 0.074), noise=-1.4)      # fades out before the lamps below the ring
G0, G1, GZ0, GZ1 = GAP
# First a throat of 40 m with walls that one sees well, then a hall that is so deep that the mist hides its end. In it towers in three rows with mist between them, and a wheel
# as large as a house block behind everything. From the first door one looks to the left into it, from the crane to the right and up. Its random numbers are its own
THROAT, HALL_X, HALL_Y, HALL_Z = HALF + 4700, HALF + 32000, (-17000, -1500), (-9000, 15000)
gap_r = random.Random(1508)


def edge_piece(mesh, along, at):
    """One piece of the frame. `along`: which edge of the opening, `at`: y or z where the piece begins. The wall goes on away from the opening"""
    y, z, away = {'left': (G0, at, (0, -1, 0)), 'right': (G1, at + 1000, (0, 1, 0)), 'top': (at, GZ1, (0, 0, 1)), 'bottom': (at + 1000, GZ0, (0, 0, -1))}[along]
    turn = unreal.MathLibrary.make_rot_from_xy(unreal.Vector(-1, 0, 0), unreal.Vector(*away))
    p.add('Gap/Edge' if mesh == 'SM_Gap_Frame' else 'Gap/Torn', mesh, HALF, y - 2 * away[1], z - 2 * away[2], yaw=turn.yaw, pitch=turn.pitch, roll=turn.roll)       # 2 cm into the opening, in one plane with the wall panels it flickers


TORN = (('left', GZ1 - 1000), ('top', G0), ('right', GZ0 + 1000))        # here it broke off
for along, a, b in (('left', GZ0, GZ1), ('right', GZ0, GZ1), ('top', G0, G1), ('bottom', G0, G1)):
    for at in range(a, b, 1000):
        edge_piece('SM_Gap_Torn' if (along, at) in TORN else 'SM_Gap_Frame', along, at)
for y0, y1, z0, z1 in ((G0 - 480, G0 + 20, GZ0 - 480, GZ0 + 20), (G1 - 20, G1 + 480, GZ0 - 480, GZ0 + 20), (G1 - 20, G1 + 480, GZ1 - 20, GZ1 + 480)):      # heavy corners, one is missing
    p.block('Gap/Edge', HALF - 270, HALF + 690, y0, y1, z0, z1, collide=False)
    p.block('Gap/Edge', HALF - 310, HALF - 200, y0 + 70, y1 - 70, z0 + 70, z1 - 70, collide=False)
p.block('Gap/Edge', HALF - 20, HALF + 690, G0 - 480, G0 - 60, GZ1 + 60, GZ1 + 480, collide=False)
for y, reach in ((G0 + 620, 1.0), (G0 + 2350, 0.8)):            # what hangs out of the broken edge
    p.add('Gap/Torn', 'SM_Shaft_Drape', HALF + 200, y, GZ1 + 20, yaw=90 * reach, scale=(0.55, 0.55, 0.5 * reach))
for k in range(2):                              # below it a ledge with a railing on brackets, for the size
    p.add('Gap/Ledge', 'SM_Gap_Walk', HALF - 420, G0 - 500 + 2500 * k, GZ0 - 560, yaw=90, scale=(1.25, 1.1, 1.0))
for y in range(G0 - 400, G1 + 500, 800):
    p.turned('Gap/Ledge', HALF - 270, y, GZ0 - 800, 760, 30, 34, 0, pitch=-32, collide=False)
    p.block('Gap/Ledge', HALF - 560, HALF - 20, y - 16, y + 16, GZ0 - 616, GZ0 - 584, collide=False)
    p.add('Gap/Lights', 'SM_LightStrip', HALF - 262, y + 240, GZ0 - 330, yaw=180, scale=(1.4, 0.3, 1.2))

# The throat
for z in range(GZ0 - 1000, GZ1 + 2000, 1000):
    for y, yaw in ((G0 - 1500, 90), (G1 + 1500, -90)):
        for k in range(4):
            p.add('Gap/Walls', PANELS[(z // 1000 + k) % 3], HALF + 700 + 500 + 1000 * k, y, z, yaw=yaw)
p.block('Gap/Shell', HALF + 60, THROAT + 250, G0 - 1600, G1 + 1600, GZ1 + 2000, GZ1 + 2300, collide=False)
p.block('Gap/Shell', HALF + 60, THROAT + 250, G0 - 1600, G1 + 1600, GZ0 - 1300, GZ0 - 1000, collide=False)
for x in range(HALF + 1500, THROAT, 1000):      # beams below its ceiling
    p.block('Gap/Shell', x - 60, x + 60, G0 - 1590, G1 + 1590, GZ1 + 1740, GZ1 + 2010, collide=False)
for y in (G0 - 1500, G1 + 1500):                # two pillars where it opens into the hall
    p.block('Gap/Columns', THROAT - 260, THROAT + 240, y - 260, y + 260, GZ0 - 1010, GZ1 + 2010, collide=False)
    for z in range(GZ0 - 200, GZ1 + 1900, 1900):
        p.block('Gap/Columns', THROAT - 300, THROAT + 280, y - 300, y + 300, z, z + 130, collide=False)
p.add('Gap/Masses', 'SM_Overgrown_B', HALF + 2900, G0 - 1500, -3600, yaw=90, scale=(0.85, 0.85, 0.85))
p.add('Gap/Masses', 'SM_Overgrown_A', HALF + 3000, G1 + 1500, 700, yaw=-90, scale=(0.8, 0.8, 0.8))
for x, y, k in ((HALF + 960, G1 + 1330, 1.0), (HALF + 1130, G1 + 1380, 0.6), (HALF + 1000, G0 - 1340, 0.9)):
    for i in range(3):
        p.add('Gap/Pipes', 'SM_Pipe', x, y, GZ0 - 1000 + 4000 * i, scale=(k, k, 4.0))
WALKS = []                                      # (from, to, a lamp every ... cm). Everything about them is 1.5 times as large as for people, or it would glitter
for y, z in ((G1 + 1270, -1500), (G1 + 1270, 5300), (G0 - 1270, 1500)):
    WALKS.append(((HALF + 720, y, z), (THROAT - 280, y, z), 1300))
    side = 1 if y > G0 else -1
    for x in (HALF + 1750, HALF + 3500):        # doors on it, one always has light
        wall = y + side * 168
        p.block('Gap/Doors', x - 250, x + 250, *sorted((wall, wall + side * 70)), z, z + 470, collide=False)
        if (x + z) % 500 == 0:
            p.add('Gap/Doors', 'SM_Door_Glow', x, wall - side * 6, z + 10, yaw=-90 * side)
WALKS += [((HALF + 2600, G0 - 1450, 900), (HALF + 2600, G1 + 1450, 900), 1500), ((HALF + 3900, G0 - 1450, 4200), (HALF + 3900, G1 + 1450, 4200), 0)]
for y, z, k in ((-7900, 4000, 0.6), (-5300, 4000, 0.45), (-6500, 700, 0.4)):
    p.add('Gap/Masses', 'SM_Shaft_Drape', HALF + (3900 if z > 3000 else 2600), y, z, yaw=y % 360, scale=(k, k, k))

# The hall
for box in ((THROAT, HALL_X, HALL_Y[0] - 100, HALL_Y[1] + 100, HALL_Z[1], HALL_Z[1] + 100), (THROAT, HALL_X, HALL_Y[0] - 100, HALL_Y[1] + 100, HALL_Z[0] - 100, HALL_Z[0]),
            (THROAT, HALL_X, HALL_Y[0] - 100, HALL_Y[0], *HALL_Z), (THROAT, HALL_X, HALL_Y[1], HALL_Y[1] + 100, *HALL_Z), (HALL_X, HALL_X + 100, HALL_Y[0] - 100, HALL_Y[1] + 100, *HALL_Z)):
    p.block('Gap/Shell', *box, collide=False)
for i in range(70):                             # what sticks out of its walls and hangs from its ceiling
    x, wide, high, out = gap_r.uniform(THROAT + 1200, HALL_X - 1500), gap_r.uniform(500, 2300), gap_r.uniform(700, 4200), gap_r.uniform(200, 900)
    z = gap_r.uniform(HALL_Z[0] + 2500, HALL_Z[1] - high)
    if i % 5 == 4:
        y = gap_r.uniform(HALL_Y[0] + 1500, HALL_Y[1] - 1500)
        p.block('Gap/Relief', x, x + wide, y - out, y + out, HALL_Z[1] - 0.6 * high, HALL_Z[1] + 40, collide=False)
    else:
        a, b = (HALL_Y[1] - out, HALL_Y[1] + 40) if i % 5 < 3 else (HALL_Y[0] - 40, HALL_Y[0] + out)
        p.block('Gap/Relief', x, x + wide, a, b, z, z + high, collide=False)
for mesh, x, y, k, yaw in (('A', HALF + 14000, -10500, 1.0, 0), ('C', HALF + 12500, -4700, 1.0, 90), ('B', HALF + 21000, -7700, 1.5, 0), ('A', HALF + 19200, -14300, 1.2, 180)):
    for i in range(round((HALL_Z[1] - HALL_Z[0]) / (4000 * k))):        # the same piece again and again, but always turned
        p.add('Gap/Towers', f'SM_Gap_Tower_{mesh}', x, y, HALL_Z[0] + 4000 * k * i, yaw=yaw + (0, 180, 90, 270)[i % 4], scale=(0.1 * k,) * 3)
for x, y, z, k in ((HALF + 8300, -5600, 12600, 1.2), (HALF + 17500, -9900, 11900, 1.6), (HALF + 9000, -12500, 13000, 1.2)):
    p.add('Gap/Towers', 'SM_Gap_Mass', x, y, z, yaw=x % 360, scale=(0.1 * k,) * 3)
WX, WY, WZ = HALF + 26000, -9000, 3800          # the wheel, its axle and what carries it
p.add('Gap/Wheel', 'SM_Shaft_Gear', WX, WY, WZ, pitch=90, scale=(8, 8, 6))
p.block('Gap/Wheel', WX - 1100, HALL_X, WY - 420, WY + 420, WZ - 420, WZ + 420, collide=False)
p.block('Gap/Wheel', WX + 1000, WX + 1900, WY - 1300, WY + 1300, HALL_Z[0], WZ + 900, collide=False)
WALKS += [((HALF + 2720, -6600, 900), (HALF + 11400, -4900, 900), 1450), ((THROAT + 200, -9200, -1300), (HALF + 12900, -10350, -1300), 1400), ((HALF + 13600, -5300, 4200), (HALF + 19700, -7100, 4200), 1500),
          ((HALF + 15100, -11100, 2400), (HALF + 18100, -13500, 2400), 1500), ((HALF + 12700, -5800, 6900), (HALF + 13700, -9500, 6900), 0)]
for (x0, y0, z), (x1, y1, _), step in WALKS:
    long, yaw = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
    c, q = (x1 - x0) / long, (y1 - y0) / long
    n = max(1, round(long / 2900))
    for i in range(n):
        p.add('Gap/Walks', 'SM_Gap_Walk', x0 + c * long * i / n, y0 + q * long * i / n, z, yaw=yaw, scale=(long / n / 2000, 1.3, 1.5))
    for i in range(int(long / step) if step else 0):        # white, orange lamps are only where the player walks. Every lamp on a post, and a smaller one below for whoever looks from the crane
        t = (i + 0.5) * step
        x, y = x0 + c * t - q * 150, y0 + q * t + c * 150
        p.turned('Gap/Walks', x, y, z + 330, 12, 12, 400, yaw, collide=False)
        p.add('Gap/Lights', 'SM_LightStrip', x, y, z + 330, yaw=yaw + 90, scale=(1.6, 0.55, 1.6))
        p.add('Gap/Lights', 'SM_LightStrip', x0 + c * t, y0 + q * t, z - 330, yaw=yaw + 90, scale=(1.6, 0.4, 1.2))
for a, b, k in (((HALF + 900, -9300, 6900), (HALF + 11500, -5000, 8300), 0.5), ((THROAT, -2700, 7500), (HALF + 13400, -9600, 9900), 0.5), ((THROAT, -9300, 3200), (HALF + 11600, -4300, 2600), 0.45)):
    long = math.dist(a, b)
    p.add('Gap/Spans', 'SM_Span_Cables_A', *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.asin((b[2] - a[2]) / long)), scale=(long / 20000, k, k))
# Mist between the rows, thin in front and brightest around the wheel. Each row stands dark in front of the next one
p.haze('Gap_Veil', HALF + 8600, -7000, 3000, 2000, 9000, 10500, (0.012, 0.0175, 0.024), noise=-0.4)
p.haze('Gap_Middle', HALF + 17000, -8700, 3400, 2600, 11000, 12500, (0.028, 0.040, 0.055), noise=-0.4)
p.haze('Gap', HALF + 26300, -8800, 4200, 4200, 13000, 14000, (0.066, 0.095, 0.130), noise=0.3, size=5.0)
p.lamp('Gap_Lamp', HALF + 16500, -8600, 6300, 1500, 13000, color=COLD, strip=0)
# Two white lamps on the frame, weak, or they would be the brightest thing in the first view of the shaft. The light of the third lies on the walkways in the throat
for i, (y, z, roll) in enumerate(((-5300, GZ1 + 190, 0), (G0 - 190, -700, 90))):
    p.add('Gap/Lights', 'SM_LightStrip', HALF - 396.6, y, z, yaw=180, roll=roll, scale=(1.1, 1.635, 1.5))        # as large as the glass of SM_Shaft_Lamp, which is orange
    p.add('Gap/Ledge', 'SM_Shaft_Lamp_Case', HALF - 390, y, z, yaw=180, roll=roll, scale=(0.6, 0.6, 0.6))
    p.lamp(f'Gap_Frame_{i}', HALF - 560, y, z - (0 if roll else 60), 165, 3000, color=COLD, strip=0, glow=280)
p.lamp('Gap_Walk', HALF + 2300, -6300, 1500, 360, 4300, color=COLD, strip=0)

# --- A tower of pipes and stairs in front of the far wall, left of the ring as seen from the station in the pillar. The mist behind it makes it a black shape ---------------

RISER_X, RISER_Y, RISER_DOOR = 8280, 600, 3000          # from the first door it stands behind the pillar. At Y = 1000 and more it gets in the way of SIGHTS
for i in range(12):
    z = -9000 + 2000 * i
    if keep.free((RISER_X - 420, RISER_Y - 360, z), (RISER_X + 220, RISER_Y + 360, z + 2000), 900):
        p.add('Riser', 'SM_Shaft_Riser', RISER_X, RISER_Y, z, yaw=180)
        if i % 2 == 0:
            p.add('Riser', 'SM_Shaft_Riser_Arm', RISER_X, RISER_Y, z, yaw=180)
        if i % 3 == 1:                          # somebody left the light on
            p.add('Riser/Light', 'SM_LightStrip_Warm', RISER_X - 176, RISER_Y + 60, z + 1230, yaw=180, scale=(1, 0.3, 1.3))
    else:
        print('Riser: no room at', z)

# --- Doors for scale: at the lower rim of the ring, halfway up, beside the gap. Somebody left the light on --------------------------------------

for u, z in ((RING_Y - 3560, RING_Z - 1500), (RISER_Y, RISER_DOOR), (RING_Y - 1750, 2600), (RING_Y + 2300, 5200), (G1 + 900, 900), (G0 - 1100, 3300)):
    p.add('Lost/Scale', 'SM_Door_Blind', HALF - 62, u, z, yaw=180, scale=(1.4, 1, 1))
    p.add('Lost/Scale', 'SM_Door_Glow', HALF - 78, u, z, yaw=180)
    p.block('Lost/Scale', HALF - 420, HALF - 10, u - 330, u + 330, z - 46, z - 1, collide=False)
    carried('Lost/Scale', HALF, u, z - 46, 180, 420, 660)
    for y0, y1, x0, x1 in ((u - 330, u + 330, -420, -396), (u - 330, u - 306, -396, -10), (u + 306, u + 330, -396, -10)):
        for top, thick in ((110, 12), (62, 9)):
            p.block('Lost/Scale', HALF + x0, HALF + x1, y0, y1, z + top - thick, z + top, collide=False)
        for k in range(3):
            q = (k + 0.5) / 3
            px, py = (x0 + x1) / 2 if x1 - x0 < 60 else x0 + (x1 - x0) * q, (y0 + y1) / 2 if y1 - y0 < 60 else y0 + (y1 - y0) * q
            p.block('Lost/Scale', HALF + px - 6, HALF + px + 6, py - 6, py + 6, z - 2, z + 104, collide=False)
    p.haze(f'Shaft_Door_{int(u)}_{int(z)}', HALF - 260, u, z + 190, 240, 330, 300, (0.050, 0.030, 0.012), noise=-1.2)

# --- The dark ring in the +X wall, the goal one sees in the first minute ------------------------------------------------
# A pipe 44 m wide that lies on its side, closed far inside. What is in it comes with the place `ring`

RING_K = 0.88


def lying(group, mesh, x, angle, radius, up, out=1, scale=(1, 1, 1), collide=False):
    """A piece of a round wall whose axis runs along X. `up`: 1 if the top of the piece points into the wall (+X). `out`: 1 if its front looks at the axis."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    turn = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(up, 0, 0), unreal.Vector(0, -out * c, -out * s))
    p.add(group, mesh, x, RING_Y + radius * c, RING_Z + radius * s, yaw=turn.yaw, pitch=turn.pitch, roll=turn.roll, scale=scale, collide=collide)


def hoop(group, r0, r1, x0, x1, n, uneven=0.0, skip=None):
    """A flat ring of straight blocks around the axis."""
    middle, wide = (r0 + r1) / 2, 2 * r1 * math.tan(math.pi / n)
    for i in range(n):
        a = 360 / n * (i + 0.5)
        if skip and skip(a):
            continue
        front = x0 - r.uniform(0, uneven) - 1.5 * (i % 2)
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        turn = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(0, c, s), unreal.Vector(1, 0, 0))
        p.add(group, 'SM_Block', (front + x1) / 2, RING_Y + middle * c, RING_Z + middle * s, yaw=turn.yaw, pitch=turn.pitch, roll=turn.roll,
              scale=((x1 - front) / 100, wide / 100, (r1 - r0 + 1.5 * (i % 2)) / 100), collide=False)


for k in range(24):
    a = 15 * (k + 0.5)
    for j, x in enumerate((-900, 100, 1100, 2100)):         # inside
        if (k, j) in ((0, 3), (11, 2), (5, 3), (6, 3)):     # the ways of `ring` go through here
            continue
        lying('Ring/Inside', f'SM_Wall_In_25_Iron_{"ABD"[(k + j) % 3]}', HALF + x, a, RING_R, 1, scale=(RING_K, RING_K, 1))
    lying('Ring/Inside', 'SM_Dome_25', HALF + 3100, a, RING_R, 1, scale=(RING_K, RING_K, RING_K))
hoop('Ring/Lip', 2170, 2560, HALF - 1050, HALF - 780, 48)
hoop('Ring/Collar', 2230, 2480, HALF - 790, HALF - 180, 48, 0)
hoop('Ring/Lip', 2230, 2720, HALF - 560, HALF - 420, 48)
hoop('Ring/Flange', 2230, 3050, HALF - 190, HALF + 60, 24, 60)
hoop('Ring/Rays', 2230, 4400, HALF + 150, HALF + 330, 72, 110, skip=lambda a: 40 < a < 55 or 145 < a < 155)      # the gate and the lookout of `ring`
for a in range(15, 360, 30):                    # what holds it
    lying('Ring/Arms', 'SM_Block', HALF - 330, a, 2760, 1, scale=(5.4, 1.1, 4.2))
    lying('Ring/Arms', 'SM_Block', HALF - 90, a, 3120, 1, scale=(6.0, 1.7, 2.4))
for a in (-62, -90, -118):                      # and what feeds it, from below
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    p.add('Ring/Feed', 'SM_Pipe', HALF - 330, RING_Y + 2300 * c, RING_Z + 2300 * s - 1950, scale=(1.5, 1.5, 1.95))
p.block('Ring/Sill', HALF - 1000, HALF + 3000, RING_Y - 900, RING_Y + 900, RING_Z - 2120, RING_Z - 2040)
p.lamp('Ring_Cold', HALF - 700, RING_Y - 420, RING_Z - 1850, 40, 2600, yaw=90, color=COLD, strip=90, post=190, glow=420)
p.haze('Ring_Inside', HALF + 2300, RING_Y, RING_Z, 1500, 1900, 1900, (0.030, 0.042, 0.058), noise=-1.0)

p.mood('Shaft', -HALF - 200, HALF + 200, -HALF - 200, HALF + 200, Z_MIN, Z_MAX, second_fog_density=0.04, second_fog_height_falloff=0.3, second_fog_height_offset=-26000.0 - (Z_MIN + Z_MAX) / 2)

# --- What the foot of the shaft looks through, see `Foot` in place_descent.py --------------------------------------
# From there one sees the ring, 600 m further up, and the column of lamps that climbs to it. All of this only after the random numbers, so everything else stays as it was

def extent(name, row):
    b, (x, y, z, yaw, pitch, roll, s) = p.mesh(name).get_bounding_box(), row
    return keep_out.turned_box(x, y, z, yaw, [v * k for v, k in zip((b.min.x, b.min.y, b.min.z), s)], [v * k for v, k in zip((b.max.x, b.max.y, b.max.z), s)], pitch, roll)


FOOT_EYES = ((-9300, 9300, -48400), (-8300, 8800, -48900), (-9780, 4000, -48900))
FOOT = keep_out.KeepOut((), (), [('foot', a, tuple(a[k] + 0.9 * (b[k] - a[k]) for k in range(3)), 700) for a in FOOT_EYES
                                 for b in ((9500, RING_Y, -7000), (9500, RING_Y, 0), (9500, RING_Y, 7000), (9500, RING_Y - 1900, RING_Z), (9500, RING_Y + 1900, RING_Z))], step=300)
gone = []
for (group, name, _), rows in p.batches.items():
    if group in ('Grown/Floors', 'Grown/Hanging'):      # two torn floors go over to the side of -Y, with all that hangs from them
        for row in rows:
            if min(abs(row[2] + 22000), abs(row[2] + 31000)) < 200:
                row[1] -= 10100
    elif group.startswith('Mega/') or re.match(r'Grown/-?\d|Grown/Below', group):
        for row in list(rows):
            low, high = extent(name, row)
            if group.startswith('Mega/North') or not name.startswith('SM_Layer'):
                column = high[0] > HALF - 900 and low[1] < RING_Y + 700 and high[1] > RING_Y - 700 and low[2] < -7300 and group != 'Grown/Below'
                if column or FOOT.hides(low, high):
                    rows.remove(row)
                    gone.append((group, row))
            elif high[0] > HALF and low[1] < RING_Y + 700 and high[1] > RING_Y - 700 and low[2] < -7300 and low[0] < HALF - 170:
                row[6] = (row[6][0] * 170 / (HALF - low[0]), *row[6][1:])       # a layer behind the lamps only comes less far out of the wall
for (group, name, _), rows in p.batches.items():        # nothing hangs from a mass that is gone
    if group == 'Grown/Below':
        rows[:] = [q for q in rows if not any(g.startswith('Mega/') and 0 < q[2] - m[2] < 170 and math.dist(q[:2], m[:2]) < 3000 * m[6][1] for g, m in gone)]

# --- Panels that nobody can see any more: behind solid masses and closed layers ------------------------

hidden = {side: [] for side in SIDES}
cover = growth_shapes.Cover()
for (group, name, _), rows in p.batches.items():
    for x, y, z, yaw, pitch, roll, (_, s, _) in rows:           # not the first one: a layer behind the mast of Lift_Home is flatter
        if group.startswith('Mega/'):
            u = y if group[5:] in ('South', 'North') else x
            hidden[group[5:]].append((u - 2500 * s, u + 2500 * s, z, z + 5000 * s))
        elif name in growth_shapes.LAYERS:
            turn = unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
            cover.add(name, (x, y, z), *([v.x, v.y, v.z] for v in (turn.get_forward_vector(), turn.get_right_vector(), turn.get_up_vector())), s)
removed = 0
for (group, name, _), rows in p.batches.items():
    side = group[6:].split('_')[0] if group.startswith('Walls/') else None
    if side in hidden and (name.startswith('SM_Wall_') or name == 'SM_Pipe'):
        half, kept = 520 if name != 'SM_Pipe' else 90, []
        along = (0, 1, 0) if side in ('South', 'North') else (1, 0, 0)
        for row in rows:
            u, z = row[1] if side in ('South', 'North') else row[0], row[2]
            if any(u - half >= a and u + half <= b and z - 10 >= c and z + 1010 <= d for a, b, c, d in hidden[side]) or (
                    name != 'SM_Pipe' and cover.hides((row[0] - 520 * along[0], row[1] - 520 * along[1], z - 20), along)):
                removed += 1
            else:
                kept.append(row)
        rows[:] = kept

# --- Streams of air: the first one stays clear of the name and of the ring, as seen from the first door --------------------------------------------------

p.stream('Shaft_Stream_Rise', 10, (0, 0, -14000, 261))
p.stream('Shaft_Stream_Across', 5, ((-8000, -6500, 9500), (-3000, -7500, 7500), (3500, -6500, 8800), (8500, -2000, 12500)), speed=8)

RESULT = p.finish()
RESULT['panels removed'], RESULT['left out'], RESULT['gone for the foot'] = removed, len(left), len(gone)
