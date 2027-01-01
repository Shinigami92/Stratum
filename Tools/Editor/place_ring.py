"""The end: back at the shaft of the first hour, in the dark ring that was its first goal. Units are cm, coordinates are those of the map, as in the other places of the shaft.
Needs build_kit_ring.py, build_kit_maglev.py, build_kit_shaft2.py, build_kit_power.py, build_kit_crane.py, build_kit_round.py and build_kit_controls.py.

Way: a train without a view (its first station stands in the ceiling at the end of `rise`) -> through a door into the pipe of the ring, half up in its wall. Out of the round
mouth one sees where everything began -> over the broken bridge across the pipe -> into the wall, up around a well, past an oriel above the gantry -> the hall over the pipe,
where the bridge hangs from -> Crank_Ring lifts a shutter -> out onto the wall of the shaft, along ledges and around a pillar -> down on Ring_Lift -> the pier. Lever_Ring.
Then home: Lift_Home comes up by itself, down to the balcony of `rim` with the chair, over the bridge, around the tank, to the first door. There the end card waits (Ending_6).

The shaft went on without the player: the bridge that was broken is whole, a wall stands in front of the ledges with the drops, and a new way leads around the tank. What one can walk
on waits far inside the rock and jumps into place with Ring_Arrival (appears()). The rest are rows of light that nobody sees yet (a mesh instead of a lamp, no collision): Ring_Arrival
switches them on, and so does Sphere_Ring.
Lift_Home hangs beside the balcony from the beginning, without power. Whoever finds it in the fourth minute only gets the sound of a dead button.
"""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
importlib.reload(place_lib)
import build_kit_maglev as train_kit
import build_kit_ring as kit
import rope_lib
import round_place as rp
import strata
for module in (train_kit, kit, rope_lib, rp, strata):
    importlib.reload(module)
from place_lib import ACT, CLIP, COLD, L, WARM, quiet

p = place_lib.Place('ring')
r = p.rng
RX, RY, RZ = strata.RING                    # 10000, 5200, 11000: the middle of the opening, in the plane of the wall
W = 10000                                   # the walls of the shaft
PIPE = 2200                                 # the pipe behind the ring, from x 8950 to its dome at 13100
MOVABLE = unreal.ComponentMobility.MOVABLE
CANDLE = (236, 240, 255)                    # the lamps in the cabin, as in the train of `line`

# The train. Home lies 10.8 km along -X, away from the planet, and that is where the lamps outside show it going. Its cabins are the ones of `line` in a mirror (AHEAD), so the lever is
# in front again. The player changes from one cabin into the other in the middle of the tunnel, where all pieces (FAST) look the same, so nobody notices: they stand for the kilometers
AHEAD = -1
TRAIN = {'A': (1087600.0, -61100.0, float(RZ)), 'B': (12600.0, 8200.0, float(RZ))}        # A: 700 behind the exit of `rise`
PIECES, FAST = 9, 7
LENGTH = 2 * kit.STUB + PIECES * kit.PIECE
SPEED, ACCELERATION, SOFT_TIME = 2500.0, 48.0, 4.0                                         # 101 s


def d(angle, reach=1.0):
    return reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle))


# --- Walls that are not plain -------------------------------------------------------------------------------------------

SKIN = ('SM_Wall_Shaft_A', 'SM_Wall_Shaft_B', 'SM_Wall_Shaft_C')


def wall(group, side, plane, u0, u1, z0, z1, holes=(), thick=100, skin=0.35):
    """A wall whose face lies at `plane` and looks towards `side`. `holes`: (u0, u1, z0, z1). `skin`: how deep the panels of the shaft stand out of its face, 0: none."""
    out, yaw = 1 if side[0] == '+' else -1, {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    us = sorted({u0, u1, *(u for h in holes for u in h[:2])})
    for a, b in zip(us, us[1:]):
        at = z0
        for low, high in sorted((h[2], h[3]) for h in holes if h[0] <= a and b <= h[1]) + [(z1, z1)]:
            if low - at > 1:
                q = sorted((plane - out * (6 if skin else 0), plane - out * thick))
                p.block(group, *((*q, a, b) if side[1] == 'x' else (a, b, *q)), at, low)
                if skin:
                    nu, nz = max(1, round((b - a) / 900)), max(1, round((low - at) / 900))
                    for i in range(nu):
                        for k in range(nz):
                            u = a + (b - a) * (i + 0.5) / nu
                            p.add(group + '_Skin', r.choice(SKIN), *((plane, u) if side[1] == 'x' else (u, plane)), at + (low - at) * k / nz, yaw=yaw,
                                  scale=(skin, (b - a) / nu / 1000, (low - at) / nz / 1000), collide=True)
            at = max(at, high)


def frame(group, axis, plane0, plane1, u0, u1, z0, z1, wide=26, out=16, collide=True):
    """Around an opening in a wall between two planes: it stands out on both sides."""
    a, b = plane0 - out, plane1 + out
    for lo, hi, low, high in ((u0 - wide, u0 + 0.8, z0 - 2, z1 + 1), (u1 - 0.8, u1 + wide, z0 - 2, z1 + 1), (u0 - wide, u1 + wide, z1 - 0.8, z1 + wide)):
        e = 0 if high > z1 + 2 else 1.0
        p.block(group, *((a + e, b - e, lo, hi) if axis == 'x' else (lo, hi, a + e, b - e)), low, high, collide)


def pipes(group, side, plane, us, z0, z1, k=0.32, away=26):
    """Thin pipes that run up a wall."""
    out, yaw = 1 if side[0] == '+' else -1, {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    for i, u in enumerate(us):
        s = k * (1, 0.6, 0.8)[i % 3]
        q = plane + out * away
        n = max(1, round((z1 - z0) / 1000))
        for j in range(n):
            p.add(group, 'SM_Pipe', *((q, u) if side[1] == 'x' else (u, q)), z0 + (z1 - z0) * j / n, yaw=yaw, scale=(s, s, (z1 - z0) / n / 1000))


# --- 1. The train ---------------------------------------------------------------------------------------------------------

scenery, behind = {'A': [], 'B': []}, {'A': [], 'B': []}


def stay(a):
    """Always loaded, unlike other scenery: it belongs to a train whose player may be 10 km away from the rest of the place."""
    if a in p.scenery:
        p.scenery.remove(a)
    return a


def moves(end, a):
    """Passes the train together with this station. Moving things must not touch the distance map of the scene."""
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c:
        c.set_mobility(MOVABLE)
        for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting'):
            c.set_editor_property(key, False)
    scenery[end].append(stay(a))
    return a


for end, (x, y, z) in TRAIN.items():
    # A cabin that stands still, exactly like the other one
    for name in ('Deck', 'Cabin', 'Trim', 'Seats', 'Lights', 'Hull', 'Lights_Front'):
        a = stay(p.single(f'Ring_Cabin_{end}_{name}', f'SM_Maglev_{name}', x, y, z, folder='Train', scale=(AHEAD, 1, 1), only_seen=name in ('Trim', 'Lights', 'Hull', 'Lights_Front')))
        if name not in ('Trim', 'Seats'):           # only what one walks past inside throws a shadow in the lamp of the player. The shell around it has nothing behind it that one sees
            a.static_mesh_component.set_editor_property('cast_shadow', False)
    a = stay(p.single(f'Ring_Cabin_{end}_Caps', 'SM_Ring_Caps', x, y, z, folder='Train'))
    a.static_mesh_component.set_editor_property('cast_shadow', False)
    for i, dx in enumerate((-190, 190)):
        stay(p.lamp(f'Ring_Cabin_{end}_{i}', x + dx, y, z + 205, 2.6, 620, strip=0, color=CANDLE))
    # Six small lamps above the door: one more comes on every 14 s, so one sees that this ride goes somewhere
    p.light_row(f'Ring_Ride_{end}', [(x + AHEAD * (80 * k - 200), y - 149, z + 226, 90) for k in range(6)], fix=None, length=46, high=0.3, interval=14.0, thud=False, max_lights=0)
    # A small relay clicks for each of them, once like the lamp. It has no mesh, only what it does is heard
    for k in range(6):
        relay = p.mover(f'Ring_Ride_Relay_{end}_{k}', 'SM_Block', x + AHEAD * (80 * k - 200), y - 149, z + 226, (0, 0, 1), 1.0e6, sounds=None, loop_sound='None', start_sound='Button', stop_sound='None', sound_radius=700.0)
        relay.get_editor_property('moving_mesh').set_static_mesh(None)
    p.lever('Lever_Dark' if end == 'A' else 'Lever_Dark_B', x + AHEAD * train_kit.CABIN_X, y + 104, z + 115, 180 if AHEAD > 0 else 0,
            [(L('Ring_Train'), ACT.TOGGLE, 0), (L('Ring_Ride_A'), ACT.POWER_ON, 9.0), (L('Ring_Ride_B'), ACT.POWER_ON, 9.0),
             *((L(f'Ring_Ride_Relay_{e}_{k}'), ACT.MOVE_TO_END, 9.0 + 14.0 * k) for k in range(6) for e in TRAIN)], once=False)
    p.reflection(f'Ring_Cabin_{end}', x, y, z + 150, 420)
    stay(p.sound(f'Ring_Cabin_{end}', 'Hum_Loop', x, y, z + 225, 0.16, 700, 0.8))
    # The station: what one sees of the tunnel, and a short passage to the door of the place
    moves(end, p.single(f'Ring_{end}_Stub', 'SM_Ring_Stub', x, y, z, folder=f'Station {end}'))
    moves(end, p.single(f'Ring_{end}_Station', 'SM_Ring_Station', x, y, z, folder=f'Station {end}', only_seen=False))
    moves(end, p.single(f'Ring_{end}_Strip', 'SM_LightStrip_Warm', x - 143, y - 476, z + 192, 0, folder=f'Station {end}', scale=(1, 0.3, 0.6)))
    moves(end, p.lamp(f'Ring_{end}_Light', x - 108, y - 476, z + 192, 9, 900, strip=0))
moves('A', p.door('Ring_Door_A', TRAIN['A'][0], TRAIN['A'][1] - 750, RZ, 90, areas=['rise', 'ring'], reach=430))
moves('B', p.door('Ring_Door', TRAIN['B'][0], TRAIN['B'][1] - 750, RZ, 90, areas=['ring', 'shaft', 'rim', 'power', 'crane'], stays=True, reach=430))

train = p.spawn(unreal.StratumMaglev, 'Ring_Train', f'{p.tag}/Mechanisms', *TRAIN['A'])
p.put(train, length=float(LENGTH), speed=SPEED, acceleration=ACCELERATION, soft_time=SOFT_TIME, tunnel_piece=float(kit.PIECE), draw_distance=2500.0, reveal_distance=9000.0,
      tunnel_mesh=p.mesh('SM_Ring_Tunnel'), door_mesh=p.mesh('SM_Maglev_Door'), door_mesh_front=p.mesh('SM_Maglev_Door_B'), ride_sound='Maglev_Loop', ride_volume=0.7, depart_sound='Maglev_Start', arrive_sound='Maglev_Stop',
      door_sound='Door_Loop', door_stop_sound='Door_Stop', real_places=True, to_minus_x=AHEAD < 0, fast_tunnel_mesh=p.mesh('SM_Ring_Tunnel_Fast'), fast_pieces=FAST)
for end in TRAIN:
    station = unreal.StratumMaglevStation()
    away = [b - a for a, b in zip(TRAIN['A'], TRAIN[end])]
    for key, value in (('scenery', scenery[end]), ('behind', behind[end]), ('placed', unreal.Vector(*away)), ('tunnel_at', float(kit.STUB)), ('glow', unreal.LinearColor(0, 0, 0, 0))):
        station.set_editor_property(key, value)
    p.put(train, **{f'station_{end.lower()}': station})

# --- 2. The pipe: 44 m wide, one comes out half up in its wall ---------------------------------------------------------------

BX, DOOR_B = 12600, RY + PIPE               # the bridge and the first door
AX, DOOR_A = 11600, RY - PIPE               # the way into the wall, on the other side
p.add('Pipe/Gates', 'SM_Ring_Gate_Thin', BX, DOOR_B, RZ, collide=True)         # behind its door the train goes by, see THIN in build_kit_ring.py
p.add('Pipe/Gates', 'SM_Ring_Gate', AX, DOOR_A, RZ, yaw=180, collide=True)
p.ledge('Pipe/Balcony', '-y', DOOR_B, BX - 360, BX + 360, RZ, 430, every=240)
p.ledge('Pipe/Landing', '+y', DOOR_A, BX - 360, BX + 360, RZ, 430, every=240)
p.block(CLIP, BX - 360, BX + 360, DOOR_A - 80, DOOR_A + 34, RZ, RZ + 420)          # the wall of the pipe behind it is only for the eyes
SIDE_Y = {1: DOOR_B - 421, -1: DOOR_A + 421}        # the railings along their edges
for s, y in SIDE_Y.items():
    wall_y = DOOR_B - 8 if s > 0 else DOOR_A + 8
    p.rail('Pipe/Rail', BX - 360, y, BX - 112, y, RZ)
    p.rail('Pipe/Rail', BX + 112, y, BX + 351, y, RZ)
    p.rail('Pipe/Rail', BX + 351, y, BX + 351, wall_y, RZ)
p.rail('Pipe/Rail', BX - 351, SIDE_Y[1], BX - 351, DOOR_B - 8, RZ)
# The bridge. Its middle is gone, one piece still hangs on the edge
EDGES = {1: DOOR_B - 430, -1: DOOR_A + 430}
TORN = {1: RY + 140, -1: RY - 135}
for s in (1, -1):
    yaw, whole = -90 * s, 1000
    rest = abs(EDGES[s] - TORN[s]) - whole
    p.add('Pipe/Deck', 'SM_Walkway', BX, EDGES[s], RZ, yaw=yaw, scale=(1, 0.55, 1), collide=True)
    p.add('Pipe/Deck', 'SM_Walkway', BX, EDGES[s] - s * whole, RZ, yaw=yaw, scale=(rest / 1000, 0.55, 1), collide=True)
    for k, (at, long) in enumerate(((20, 0.76), (860, 0.70))):
        p.add('Pipe/Trusses', 'SM_Truss', BX, EDGES[s] - s * at, RZ - 136, yaw=yaw, scale=(long, 0.5, 0.48))
    for x in (BX - 116, BX + 116):          # its ropes: those at the end go up through the hole in the ceiling, onto the drum, see Ring_Rope in 4
        for y in (1180, 1560):
            q = RY + s * y
            p.add('Pipe/Ropes', 'SM_Cable', x, q, RZ - 30, pitch=90, scale=((math.sqrt((PIPE - 20) ** 2 - y ** 2) + 30) / 1000, 0.6, 0.6))
            p.block('Pipe/Ropes', x - 12, x + 12, q - 9, q + 9, RZ - 44, RZ + 26, collide=False)
        p.block('Pipe/Ropes', x - 12, x + 12, RY + s * 262 - 9, RY + s * 262 + 9, RZ - 44, RZ + 26, collide=False)
p.add('Pipe/Torn', 'SM_Walkway_Open', BX + 4, TORN[1] + 12, RZ - 36, yaw=-90, pitch=-74, scale=(0.46, 0.54, 1))
p.add('Pipe/Torn', 'SM_Truss', BX, TORN[-1] - 40, RZ - 150, yaw=90, pitch=-24, scale=(0.24, 0.46, 0.44))
# From the landing over a second gap to the way into the wall
LEDGE = (AX - 560, BX - 360 - 268)
p.ledge('Pipe/Ledge', '+y', DOOR_A, *LEDGE, RZ, 340, rails=[(LEDGE[0] + 6, AX - 330), (AX + 140, LEDGE[1] - 110)], every=250)
p.rail('Pipe/Rail', LEDGE[0] + 9, DOOR_A + 12, LEDGE[0] + 9, DOOR_A + 330, RZ)
p.add('Pipe/Broken', 'SM_Cable', LEDGE[1] - 4, DOOR_A + 300, RZ - 24, yaw=12, pitch=-58, scale=(0.2, 0.5, 0.5))
# It is an old pipe: collars where it was joined, and lines along it that fit between the ways
for x, deep in ((10640, 90), (12060, 70), (13060, 110)):
    n = 40
    for k in range(n):
        a = 360 / n * (k + 0.5)
        c, s = d(a)
        if (abs(a - 90) < 16 and x > 12000) or min(a, 360 - a, abs(a - 180)) < 17 or abs(a - 270) < 24:
            continue            # the hole above the bridge, the two doors, the floor
        turn = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(1, 0, 0), unreal.Vector(0, -c, -s))
        m = PIPE - 30 - deep / 2
        p.add('Pipe/Collars', 'SM_Block', x, RY + m * c, RZ + m * s, yaw=turn.yaw, pitch=turn.pitch, roll=turn.roll,
              scale=(deep / 100 + 0.01 * (k % 2), 2 * PIPE * math.tan(math.pi / n) / 100, 0.62 + 0.012 * (k % 2)), collide=False)
for a, k in ((208, 0.6), (214, 0.4), (326, 0.7), (152, 0.35), (31, 0.42), (36, 0.3)):
    c, s = d(a, PIPE - 78)
    for i in range(4):
        p.add('Pipe/Lines', 'SM_Pipe', 9200 + 975 * i, RY + c, RZ + s, pitch=-90, scale=(k, k, 0.975))

# --- 3. Inside the wall: a well with stairs around it --------------------------------------------------------------------------

X0, X1, Y0, Y1 = 10350, 11750, 1100, 2500           # the well inside
FLIGHT, LAND = 500, 300
C = (AX - 120, AX + 120)                            # the doors in it lie one above the other
TOP = RZ + 4 * FLIGHT
p.block('Well/Floor', X0 - 100, X1 + 100, Y0 - 100, Y1 + 100, RZ - 90, RZ)
p.block('Well/Ceiling', X0 - 100, X1 + 100, Y0 - 100, Y1 + 100, TOP + 310, TOP + 410)
ORIEL = (2216, 2484, RZ + 3 * FLIGHT, 290)          # the opening of the oriel: y from and to, floor, height
wall('Well/Walls', '+x', X0, Y0 - 100, Y1 + 100, RZ - 10, TOP + 320, [(ORIEL[0], ORIEL[1], ORIEL[2] - 40, ORIEL[2] + ORIEL[3])])
wall('Well/Walls', '-x', X1, Y0 - 100, Y1 + 100, RZ - 10, TOP + 320)
wall('Well/Walls', '+y', Y0, X0, X1, RZ - 10, TOP + 320)
wall('Well/Walls', '-y', Y1, X0, X1, RZ - 10, TOP + 320, [(*C, RZ - 10, RZ + 260), (*C, TOP, TOP + 260)])
for z in (RZ, TOP):
    frame('Well/Frames', 'y', Y1, Y1 + 100, *C, z, z + 260)
for i in range(4):                                  # one flight and its landing after the other
    z = RZ + i * FLIGHT
    x, y, yaw = ((AX - 22, Y1 - LAND, -90), (X1 - LAND, Y0 + LAND / 2 + 22, 180), (X0 + LAND / 2 + 22, Y0 + LAND, 90), (X0 + LAND, Y1 - LAND / 2 - 22, 0))[i]        # away from the wall, or its railing stands in it
    p.add('Well/Stairs', 'SM_Stair', x, y, z, yaw=yaw, scale=(1, 0.94, 1), collide=True)
    cx, cy = ((X1 - LAND, Y0), (X0, Y0), (X0, Y1 - LAND), (X1 - LAND, Y1 - LAND))[i]
    p.block('Well/Landings', cx, cx + LAND, cy, cy + LAND, z + FLIGHT - 44, z + FLIGHT)
    for e in (0.2, 0.8):                            # it hangs on beams that go into the wall
        along = i % 2 == 0
        q = (cx + 20, cx + LAND - 20, cy + LAND * e - 12, cy + LAND * e + 12) if along else (cx + LAND * e - 12, cx + LAND * e + 12, cy + 20, cy + LAND - 20)
        p.block('Well/Landings', *q, z + FLIGHT - 74, z + FLIGHT - 43, collide=False)
for x, y, dx, dy in ((X0, Y0, 1, 1), (X1, Y0, -1, 1), (X0, Y1, 1, -1), (X1, Y1, -1, -1)):      # pilasters in the corners
    for wide, z0, z1 in ((44, RZ - 1, TOP + 312), (60, RZ + 1460, RZ + 1492), (60, TOP + 270, TOP + 311)):
        p.block('Well/Ribs', *sorted((x, x + dx * wide)), *sorted((y, y + dy * wide)), z0, z1, collide=False)
# Only in two of the corners: there they go through a landing, everywhere else through the steps
pipes('Well/Pipes', '+y', Y0, (X0 + 72, X0 + 112, X0 + 142), RZ, TOP + 310)
pipes('Well/Pipes', '-x', X1, (Y0 + 72, Y0 + 110), RZ, TOP + 310)
for x0, x1, y0, y1, z in ((X0 + 46, X0 + 164, Y0 + 1, Y0 + 52, RZ + 2 * FLIGHT), (X1 - 52, X1 - 1, Y0 + 46, Y0 + 130, RZ + FLIGHT)):
    p.block('Well/Collars', x0, x1, y0, y1, z - 50, z + 5, collide=False)
p.room('Well/Pass', AX - 160, AX + 160, Y1 + 100, DOOR_A - 100, RZ, RZ + 286, sides='-x+x', wall=60)        # between the door in the pipe and the well
p.block('Well/Pass', AX - 121, AX + 121, Y1 - 12, Y1 + 112, RZ - 60, RZ - 0.5)
# Something still runs in the middle of it
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2
weight = p.mover('Ring_Weight', 'SM_Shaft_Weight', CX, CY, RZ + 420, (0, 0, 1380), 46.0, sounds='weight', scale=(0.52, 0.52, 0.52), acceleration=12.0, cycle_pause=7.0, sound_radius=1800.0)
weight.get_editor_property('moving_mesh').set_editor_property('cast_shadow', False)
for dx, dy in ((-170, 0), (170, 0)):
    p.block('Well/Guides', CX + dx - 6, CX + dx + 6, CY - 9, CY + 9, RZ, TOP + 312, collide=False)
p.add('Well/Ropes', 'SM_Works_Sheave', CX, CY, TOP + 312, scale=(0.6, 0.6, 0.6))
for dy in (-18, 18):
    a = p.single(f'Ring_Weight_Rope_{dy > 0}', 'SM_Cable', CX, CY + dy, RZ + 455, pitch=90, scale=(2.0, 0.4, 0.4))
    p.attach(a, weight)
p.block('Well/Foot', CX - 210, CX + 210, CY - 150, CY + 150, RZ - 1, RZ + 42)
p.block('Well/Foot', CX - 180, CX + 180, CY - 120, CY + 120, RZ + 41, RZ + 74)

# The oriel: a small room on the outside of the wall. From here one sees down to the gantry and to the pillar
OX, (OA, OB, OZ, OH) = 9760, ORIEL
p.block('Oriel/Floor', OX, X0 - 0.3, OA - 30, OB + 30, OZ - 60, OZ)
p.add('Oriel/Frame', 'SM_Center_Bar', X0 - 49, (OA + OB) / 2, OZ + 0.6, scale=(0.96, (OB - OA - 2) / 100, 0.016))           # a sill of steel over the joint
p.block('Oriel/Floor', OX - 14, OX + 420, OA - 44, OB + 44, OZ - 24, OZ - 4, collide=False)
p.block('Oriel/Roof', OX, X0 - 90, OA - 30, OB + 30, OZ + OH, OZ + OH + 50)
p.block('Oriel/Roof', OX - 22, OX + 420, OA - 52, OB + 52, OZ + OH + 14, OZ + OH + 34, collide=False)
p.block('Oriel/Wall', OX, X0 - 90, OB, OB + 30, OZ - 1, OZ + OH + 1)                 # towards the ring it is closed
p.block('Oriel/Wall', RX + 40, X0 - 90, OA - 30, OA, OZ - 1, OZ + OH + 1)
p.block('Oriel/Sill', OX, OX + 16, OA - 30, OB + 1, OZ - 1, OZ + 12)                 # open down to the floor, with one bar
p.block('Oriel/Sill', OX + 15, RX + 41, OA - 30, OA - 14, OZ - 1, OZ + 12)
p.add('Oriel/Bars', 'SM_Ring_Bars', OX, OA - 27, OZ, collide=True)                  # no post up to the roof, it would stand right in front of the gantry
p.block('Oriel/Posts', RX + 14, RX + 34, OA - 29, OA - 9, OZ + 10, OZ + OH + 1)
for k, (deep, low) in enumerate(((520, 130), (380, 210), (230, 300))):                # what carries it
    for y in (OA + 14, OB - 44):
        p.block('Oriel/Corbels', X0 - 90 - deep, X0 - 88, y + 2 * k, y + 30 - 2 * k, OZ - low, OZ - low + 92, collide=False)
p.add('Oriel/Trace', 'SM_Ring_Pack', OX + 180, OB - 3, OZ, yaw=-90, collide=True)       # the first thing somebody left
frame('Oriel/Frame', 'x', X0 - 100, X0, OA, OB, OZ, OZ + OH, wide=24, out=12, collide=False)

# On from the top landing, over the back of the pipe
HALL = RZ + 2500
wall('Up/Walls', '+x', AX - 150, Y1 + 100, 4400, TOP - 70, HALL + 400, skin=0.22)
wall('Up/Walls', '-x', AX + 150, Y1 + 100, 4400, TOP - 70, HALL + 400, skin=0.22)
UP = 3600                                            # where the last flight begins, it ends at the wall of the hall
p.block('Up/Floor', AX - 160, AX + 160, Y1 + 99, UP, TOP - 60, TOP)
p.block('Up/Ceiling', AX - 160, AX + 160, Y1 + 99, UP - 160, TOP + 300, TOP + 400)
p.block('Up/Ceiling', AX - 160, AX + 160, UP - 200, 4401, HALL + 330, HALL + 420)
p.block('Up/Ceiling', AX - 160, AX + 160, UP - 200, UP - 160, TOP + 399, HALL + 340)
p.add('Up/Stairs', 'SM_Stair', AX, UP, TOP, yaw=90, scale=(1, 0.86, 1), collide=True)
for i in range(4):                                  # the pipe lies right below
    p.block('Up/Floor', AX - 158, AX + 158, UP + 200 * i, UP + 201 + 200 * i, TOP - 60 + 100 * i, TOP - 45 + 125 * i, collide=False)
for y in (2960, 3330):
    p.block('Up/Ribs', AX - 150, AX - 122, y, y + 36, TOP - 1, TOP + 301, collide=False)
    p.block('Up/Ribs', AX + 122, AX + 150, y, y + 36, TOP - 1, TOP + 301, collide=False)
    p.block('Up/Ribs', AX - 123, AX + 123, y + 1, y + 35, TOP + 272, TOP + 301, collide=False)
pipes('Up/Pipes', '-x', AX + 150, (3140, 3180, 3214), TOP, TOP + 300, 0.2, 18)

# --- 4. The hall over the pipe: the bridge hangs from here ------------------------------------------------------------------------

CX0, CX1, CY0, CY1, HIGH = 11300, 13300, 4500, 6900, HALL + 820
HX0, HX1, HY0, HY1 = 12130, 13070, 4662, 5738                    # the hole, a little smaller than the two panels that are missing in the pipe
for x0, x1, y0, y1 in ((CX0 - 100, HX0, CY0 - 100, CY1 + 100), (HX1, CX1 + 100, CY0 - 100, CY1 + 100), (HX0, HX1, CY0 - 100, HY0), (HX0, HX1, HY1, CY1 + 100)):
    p.block('Hall/Floor', x0, x1, y0, y1, HALL - 110, HALL)
for x0, x1, y0, y1 in ((HX0 - 40, HX0, HY0 - 40, HY1 + 40), (HX1, HX1 + 40, HY0 - 40, HY1 + 40), (HX0 - 1, HX1 + 1, HY0 - 40, HY0), (HX0 - 1, HX1 + 1, HY1, HY1 + 40)):
    p.block('Hall/Hole', x0 + 1.5, x1 - 1.5, y0 + 1, y1 - 1, HALL - 420, HALL + 7)            # down to the back of the pipe, and up as a curb
LOOK = (4706, 4866, HX0 + kit.LOOK[0])                          # a short step out over the hole, beside the ropes: y from and to, and its end
for a in ((HX0 - 20, HY0 - 20, HX0 - 20, LOOK[0] - 8), (HX0 - 20, LOOK[1] + 8, HX0 - 20, HY1 + 20), (HX0 - 20, HY0 - 20, HX1 + 20, HY0 - 20), (HX0 - 20, HY1 + 20, HX1 + 20, HY1 + 20)):
    p.rail('Hall/Rail', *a, HALL + 5)
p.add('Hall/Look', 'SM_Ring_Look', HX0, sum(LOOK[:2]) / 2, HALL, collide=True)        # a grating: the bridge hangs straight below
IN = (AX - 150, AX + 150)
OUT = (AX - 120, AX + 120)
wall('Hall/Walls', '+y', CY0, CX0, CX1, HALL - 1, HIGH + 1, [(*IN, HALL - 1, HALL + 330)])
wall('Hall/Walls', '-y', CY1, CX0, CX1, HALL - 1, HIGH + 1, [(*OUT, HALL - 1, HALL + 260)])
wall('Hall/Walls', '+x', CX0, CY0 - 100, CY1 + 100, HALL - 1, HIGH + 1)
wall('Hall/Walls', '-x', CX1, CY0 - 100, CY1 + 100, HALL - 1, HIGH + 1)
p.block('Hall/Ceiling', CX0 - 100, CX1 + 100, CY0 - 100, CY1 + 100, HIGH, HIGH + 100)
frame('Hall/Frames', 'y', CY0 - 100, CY0, *IN, HALL, HALL + 330, out=14)
frame('Hall/Frames', 'y', CY1, CY1 + 100, *OUT, HALL, HALL + 260)
for i, x in enumerate((11360, 12040, 12640, 13240)):                                     # beams, two rows of them
    p.block('Hall/Beams', x - 30, x + 30, CY0, CY1, HIGH - 96, HIGH + 1, collide=False)
for y in (4880, 5560, 6300):
    p.block('Hall/Beams', CX0, CX1, y - 22, y + 22, HIGH - 150, HIGH - 95, collide=False)
    for x, dx in ((CX0, 1), (CX1, -1)):
        p.block('Hall/Beams', *sorted((x, x + dx * 50)), y - 34, y + 34, HALL, HIGH - 95)
# The drum on the axis of the hole. Its ropes hold both ends of the bridge
AXIS, DRUM_X = HALL + 400, BX - 27                                # so far to the side that all of them lie between its discs
p.single('Ring_Drum', 'SM_Crane_Drum', DRUM_X, RY, AXIS, pitch=90, scale=(0.985, 0.985, 0.8), folder='Hall')
for x in (DRUM_X - 588, DRUM_X + 588):
    p.add('Hall/Winch', 'SM_Crane_Bearing', x, RY, HALL - 1, scale=(0.72, 0.8, (AXIS - HALL + 1) / 600), collide=True)
assert rope_lib.RING['long'] == AXIS - RZ + 30
for yaw in (0, 180):                                              # each is one piece: from the drum, where it goes around nearly five times, down to the end of the bridge. See rope_lib.py
    c = 1 if yaw == 0 else -1
    for name, outer in (('A', True), ('B', False)):
        first = rope_lib.ring(outer).parts[0][0][0]
        p.single(f'Ring_Rope_{name}_{yaw}', f'SM_Rope_Ring_{name}', BX + c * (rope_lib.RING['apart'] + first[0]), RY + c * first[1], AXIS + first[2], yaw, folder='Hall')
p.add('Hall/Winch', 'SM_Crane_Sheave', CX0 + 60, 6110, HALL + 120, yaw=90, roll=12, scale=(1.2, 1.2, 1.2), collide=False)       # a spare wheel leans on the wall, with a wedge on each side
p.block(CLIP, CX0 + 8, CX0 + 104, 6000, 6220, HALL, HALL + 236)
for y in (6040, 6158):
    p.block('Hall/Winch', CX0 + 66, CX0 + 98, y, y + 22, HALL - 1, HALL + 9, collide=False)
p.add('Hall/Winch', 'SM_Power_Board_B', CX0 + 24, 5640, HALL, yaw=0, scale=(1, 1, 0.8), collide=True)
for i, (x, y, long, yaw) in enumerate(((13130, 6480, 300, 86), (13096, 6470, 340, 91), (13160, 6300, 260, 88))):        # beams that were never used
    p.turned('Hall/Things', x, y, HALL + 16 + 0.5 * i, long, 15, 15, yaw, collide=False)
pipes('Hall/Pipes', '+y', CY0, (12180, 12240, 12290, 12900), HALL, HIGH - 95)
pipes('Hall/Pipes', '-x', CX1, (4660, 4712, 6640), HALL, HIGH - 95)
p.add('Hall/Steam', 'SM_Drops', 12350, 5010, HALL + 420, scale=(0.25, 0.25, 1.0))

# --- 5. The shutter ---------------------------------------------------------------------------------------------------------------

SX0, SX1, SY0, SY1, SH = 10350, 11900, CY1 + 100, 8000, 360
GATE = (7300, 7780)                                 # the opening towards the shaft
p.block('Out/Floor', SX0 - 100, SX1 + 100, SY0 - 1, SY1 + 100, HALL - 80, HALL - 0.6)
p.block('Out/Ceiling', SX0 - 100, SX1 + 100, SY0 - 1, SY1 + 100, HALL + SH, HALL + SH + 100)
wall('Out/Walls', '+x', SX0, SY0, SY1 + 100, HALL - 1, HALL + SH + 20, [(*GATE, HALL - 1, HALL + SH - 4)], skin=0)
wall('Out/Walls', '-x', SX1, SY0, SY1 + 100, HALL - 1, HALL + SH + 1, skin=0.3)
wall('Out/Walls', '-y', SY1, SX0, SX1, HALL - 1, HALL + SH + 1, skin=0.3)
p.block('Out/Walls', SX0 - 100, CX0 - 100, SY0 - 99, SY0, HALL - 1, HALL + SH + 1)
for x in (10640, 11080, 11860):
    p.block('Out/Ribs', x - 22, x + 22, SY1 - 40, SY1 + 1, HALL - 1, HALL + SH + 1, collide=False)
    p.block('Out/Ribs', x - 21, x + 21, SY0, SY1, HALL + SH - 46, HALL + SH + 1, collide=False)
pipes('Out/Pipes', '-y', SY1, (10820, 10874, 10920, 11300, 11352), HALL, HALL + SH - 45)
p.block('Out/Panel', SX0 - 1, SX0 + 18, 7086, 7214, HALL + 40, HALL + 236)
p.block('Out/Panel', SX0 + 17, SX0 + 24, 7100, 7200, HALL + 196, HALL + 226, collide=False)
p.mover('Ring_Shutter', 'SM_Ring_Shutter', SX0 - 50, sum(GATE) / 2, HALL, (0, 0, 338), 60.0, yaw=90, sounds='weight', start_sound='None', sound_radius=2200.0)
p.crank('Crank_Ring', SX0 + 18, 7150, HALL + 118, 0, driven=L('Ring_Shutter'), turns=3.0)
for y in GATE:                                      # its guides, on both sides of the wall
    s = -1 if y == GATE[0] else 1
    for x in (SX0 - 118, SX0 - 18):
        p.block('Out/Guides', x, x + 36, y - (22 if s < 0 else 0.5), y + (0.5 if s < 0 else 22), HALL - 1, HALL + SH + 30, collide=False)
p.block('Out/Guides', SX0 - 126, SX0 - 90, GATE[0] - 40, GATE[1] + 40, HALL + SH - 4, HALL + SH + 60, collide=False)
# Behind the rays of the ring, where some of them had to go (see place_shaft.py: 40 to 55 and 145 to 155 degrees)
PX = (RX + 200, RX + 326)
for y0, y1, z0, z1 in ((6420, GATE[0], 12380, 14700), (GATE[1], 8620, 12380, 14700), (GATE[0] - 1, GATE[1] + 1, 12381, HALL - 1), (GATE[0] - 1, GATE[1] + 1, HALL + SH - 4, 14699),
                       (2600, 3420, 11880, 13000), (1160, 2602, 13290, 13580), (1160, 1002, 11400, 13580)):
    p.block('Out/Patches', *PX, *sorted((y0, y1)), z0, z1, collide=False)
for y in (6700, 7020, 8060, 8330):
    p.block('Out/Patches', PX[0] - 34, PX[0] + 5, y - 30, y + 30, 12400, 14690, collide=False)

# --- 6. Outside, 135 m above the first door ------------------------------------------------------------------------------------------

F1, F2, F3, F4, LOWER = HALL, HALL - 100, HALL - 300, HALL - 380, 9000
WY = W - 100                                        # in front of the panels
p.block('Ledges/Step', 9500, SX0 - 99, 7180, 7900, F1 - 50, F1)
p.block('Ledges/Step', 9512, 9550, 7192, 7888, F1 - 92, F1 - 49, collide=False)
for y in (7260, 7560, 7830):
    p.turned('Ledges/Step', 9790, y, F1 - 238, 580, 30, 34, 180, pitch=32, collide=False)
    p.block('Ledges/Step', 9520, SX0 - 99, y - 15, y + 15, F1 - 86, F1 - 49, collide=False)
p.rail('Ledges/Rail', 9560, 7189, 10080, 7189, F1)          # nothing stands between the player and the depth in front
p.block('Ledges/Step', 9500, 9514, 7180, 7899, F1 - 6, F1 + 7)
for mesh in ('SM_Mist_Trench', 'SM_Mist_Trench_Pit'):          # where the water of the hall runs off, or the slab one looks down from is a blank sheet
    p.add('Ledges/Step', mesh, 9580, 7540, F1, yaw=90)
p.ledge('Ledges/A', '-x', WY, 7899, 8860, F1, 340, rails=[(7905, 8520)])
p.ledge('Ledges/B', '-x', WY, 9130, 9561, F2, 340, every=200)
p.ledge('Ledges/C', '-y', WY, 8560, WY + 60, F2, 340, rails=[(8640, 9560)])             # around the corner of the shaft
p.ledge('Ledges/D', '-y', WY, 7440, 8570, F3, 340)
# A pillar stands in the way. It goes on up into the dark, the way around it is a walkway on brackets
MX0, MX1, MY = 7000, 7460, 9240
p.block('Pillar', MX0, MX1, MY, W, 11900, 16400)
p.block('Pillar', MX0 + 40, MX1 - 40, MY + 60, W, 11300, 11901, collide=False)
p.block('Pillar', MX0 + 90, MX1 - 90, MY + 140, W, 10820, 11301, collide=False)
wall('Pillar/Front', '-y', MY, MX0 + 20, MX1 - 20, 11960, 16300, thick=30, skin=0.3)
for x in (MX0 - 12, MX1 - 24):
    p.block('Pillar/Edges', x, x + 36, MY - 26, MY + 30, 11880, 16380, collide=False)
for z in (12080, 12820, 13760, 14700, 15640):
    p.block('Pillar/Edges', MX0 - 20, MX1 + 20, MY - 34, W, z, z + 46, collide=False)
pipes('Pillar/Pipes', '-x', MX0, (9420, 9480, 9530), 11900, 16380, 0.3, 30)
WALK = (MY - 330, MY - 40)
for x0, x1, y0, y1 in ((MX1 + 60, MX1 + 380, WALK[0], WY - 339), (MX0 - 360, MX1 + 61, *WALK), (MX0 - 360, MX0 - 40, WALK[1] - 1, WY - 339)):
    p.block('Ledges/Deck_Around', x0, x1, y0, y1, F3 - 14, F3 - 0.4 * (y1 > 9500))
for x, y, yaw in ((MX0 + 60, MY + 2, -90), (MX1 - 60, MY + 2, -90), (MX0 + 230, MY + 2, -90)):
    p.add('Ledges/Brackets', 'SM_Works_Bracket', x, y, F3 - 15, yaw=yaw, scale=(0.82, 1, 0.8))
for x in (MX1 + 220, MX0 - 200):
    for y in (9000, 9500):
        p.block('Ledges/Brackets', x - 150, x + 150, y - 12, y + 12, F3 - 40, F3 - 13, collide=False)
    p.turned('Ledges/Brackets', x, 9470, F3 - 300, 1050, 24, 26, 90, pitch=-32, collide=False)
p.rail('Ledges/Rail', MX0 - 354, WALK[0] + 6, MX1 + 374, WALK[0] + 6, F3)
p.rail('Ledges/Rail', MX1 + 374, WALK[0] + 6, MX1 + 374, 9520, F3)
p.rail('Ledges/Rail', MX0 - 354, WALK[0] + 6, MX0 - 354, 9560, F3)
p.ledge('Ledges/E', '-y', WY, 6520, MX0 + 1, F3, 340)
p.ledge('Ledges/F', '-y', WY, 5560, 6240, F4, 340, rails=[(5640, 5960)])
# Cables that go around the pillar as well, in a duct in the floor. Without it all of this is bare slabs
p.duct('Ledges/Ducts', 9500, WY - 44, 8580, WY - 44, F2)
p.duct('Ledges/Ducts', 8550, WY - 44, MX1 + 138, WY - 44, F3)
p.duct('Ledges/Ducts', MX1 + 106, WY - 44, MX1 + 106, WALK[1] - 10, F3, missing=0.2)
p.duct('Ledges/Ducts', MX1 + 138, WALK[1] - 42, MX0 - 110, WALK[1] - 42, F3, missing=0.2)
p.duct('Ledges/Ducts', MX0 - 78, WALK[1] - 10, MX0 - 78, WY - 44, F3)
p.duct('Ledges/Ducts', MX0 - 46, WY - 44, 6540, WY - 44, F3)

# --- 7. Down, and the pier ----------------------------------------------------------------------------------------------------------

LX = 5300
lift = p.lift('Ring_Lift', LX, 9600, F4, LOWER - F4, speed=380, acceleration=70.0, inside=(0, 218, 0), calls=[(5690, WY - 44, -90, 'start'), (4790, WY - 44, -90, 'end')])
for x, z in ((5690, F4), (4790, LOWER)):
    p.block('Ledges/Boxes', x - 36, x + 36, WY - 43, WY + 40, z + 82, z + 178)
    p.block('Ledges/Boxes', x - 8, x + 8, WY - 24, WY - 8, z, z + 83, collide=False)
for x in (LX - 160, LX + 160):
    for i in range(6):
        p.add('Lift/Rails', 'SM_Works_Rail', x, WY + 6, LOWER - 700 + 960 * i, yaw=-90, scale=(1, 1, 0.96))
p.block('Lift/Head', LX - 260, LX + 260, WY - 180, WY + 60, F4 + 1300, F4 + 1400, collide=False)
p.block('Lift/Head', LX - 40, LX + 40, WY - 320, WY - 179, F4 + 1310, F4 + 1380, collide=False)
p.add('Lift/Head', 'SM_Works_Sheave', LX, WY - 250, F4 + 1311, yaw=90, scale=(0.7, 0.7, 0.7))
HX, HY, HOME = 3660, 9270, -30                      # the platform that goes home: its middle, and the floor of the balcony where it hangs
EDGE = HX + kit.HOME['half'] + 15                   # the landing ends in front of it
p.ledge('Landing', '-y', WY, EDGE, LX - 262, LOWER, 600, every=280)
PIER_X, PIER_Y = 4650, WY - 602
p.block('Landing/Lip', EDGE, 4180, 9046, PIER_Y + 3, LOWER - 40, LOWER - 0.5)          # a wider end, so that one steps onto the middle of the platform
p.block('Landing/Lip', EDGE + 6, 4174, 9060, 9098, LOWER - 74, LOWER - 39, collide=False)
for x in (EDGE + 40, 4140):
    p.block('Landing/Lip', x - 20, x + 20, 9070, PIER_Y + 60, LOWER - 100, LOWER - 39, collide=False)
OPEN = kit.HOME['gate']
p.rail('Landing/Rail', EDGE + 9, 9055, EDGE + 9, HY - OPEN - 6, LOWER)
p.rail('Landing/Rail', EDGE + 9, HY + OPEN + 6, EDGE + 9, WY - 8, LOWER)
p.rail('Landing/Rail', EDGE + 9, 9055, 4171, 9055, LOWER)
p.rail('Landing/Rail', 4171, 9055, 4171, PIER_Y + 11, LOWER)
p.rail('Landing/Rail', 4180, PIER_Y + 11, PIER_X - 116, PIER_Y + 11, LOWER)
p.rail('Landing/Rail', PIER_X + 116, PIER_Y + 11, LX - 262, PIER_Y + 11, LOWER)
p.single('Ring_Pier', 'SM_Ring_Deck_Pier', PIER_X, PIER_Y, LOWER, -90, only_seen=False, folder='Pier')
p.block('Landing/Foot', PIER_X - 150, PIER_X + 150, PIER_Y - 2, PIER_Y + 60, LOWER - 800, LOWER - 39, collide=False)
p.block('Landing/Foot', PIER_X - 130, PIER_X + 130, PIER_Y + 59, W, LOWER - 780, LOWER - 640, collide=False)
p.add('Landing/Trace', 'SM_Ring_Scarf', PIER_X + kit.PIER[2] - 5, PIER_Y - kit.PIER[0] + 36, LOWER + 110, yaw=90, collide=False)      # where its railing ends: the second thing


def on_pier(x, y):
    """From the coordinates of the mesh to those of the map."""
    return PIER_X + y, PIER_Y - x


LVX, LVY = on_pier(*kit.STAND[:2])
END = on_pier(kit.PIER[1] - 64, 0)                  # where one stands
EYE = (*END, LOWER + 165)

# --- 8. What has changed below while the player was away -------------------------------------------------------------------------------


ROWS = {}


def big_row(label, mesh, lamps, interval=0.0, sound='None', lights=0, **more):
    """A row of light made of any mesh. lamps: (x, y, z, yaw, roll, scale), or a Rotator in the place of yaw."""
    x0, y0, z0 = lamps[0][:3]
    a = p.spawn(unreal.StratumLightRow, label, f'{p.tag}/Light', x0, y0, z0)
    p.put(a, lamp_mesh=p.mesh(mesh), lamps=[unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=yaw if isinstance(yaw, unreal.Rotator) else unreal.Rotator(roll=roll, pitch=0, yaw=yaw),
                                                             scale=scale if isinstance(scale, (tuple, list)) else [scale] * 3) for x, y, z, yaw, roll, scale in lamps],
          interval=float(interval), thud=False, power_sound=sound, max_lights=lights, **more)
    ROWS[label] = a
    return label


SEEN = []           # only for this visit
ARRIVES = []        # the same for what one walks on


def appears(label, mesh, x, y, z, yaw=0.0, away=(0, 0, 0), scale=None, by_lever=False):
    """Something with a collision that is not there yet: it waits `away` inside the rock and jumps to its place in one or two frames."""
    a = p.mover(label, mesh, x + away[0], y + away[1], z + away[2], tuple(-v for v in away), 1.0e6, yaw, scale=scale, acceleration=1.0e8, loop_sound='None', start_sound='None', stop_sound='None')
    if not by_lever:
        ARRIVES.append(label)
    return a


# The bridge over the corner (the same numbers as in place_rim.py). The gap has been closed with new steel, and everything old is still there: the torn floor, the ladder, the piece on its
# ropes and the hoses. One sees all of it through the gratings, or nobody would believe that it is the same place
way = rp.way((-9560, 6330, 480), 55, (2300, -30), 3280)
turns = [q for q in rp.layout(way, 'bridge', 80)[0] if q[0] == 'turn']
gone = turns[1]
_, x, y, z, yaw, *_ = rp.piece_on_turn('SM_Ring_Mend', *gone[1:5])
appears('Ring_New_Bridge', 'SM_Ring_Mend', x, y, z, yaw, (-4000, 4000, 0))
for u, side, turn, mesh in ((1240, -146, 12, 'SM_Toolbox'), (1296, -150, 60, 'SM_Bucket')):            # they have left this behind, on the old floor
    a = math.radians(yaw) + u / kit.MEND['radius']
    m = kit.MEND['radius'] - side
    q = (m * math.sin(u / kit.MEND['radius']), kit.MEND['radius'] - m * math.cos(u / kit.MEND['radius']))
    c, s = d(yaw)
    SEEN.append(big_row(f'Ring_New_{mesh[3:]}', mesh, [(x + q[0] * c - q[1] * s, y + q[0] * s + q[1] * c, z, math.degrees(a) + turn, 0, 1.0)]))
# The way up out of the gap comes out in the middle of the new floor: rim's `Ladder_Break`, whose rails go on for one meter. A closed hatch belongs to it now.
# Nothing here has a collision, and nothing but the rails is higher than a step
LAD_WAY = math.degrees(math.atan2(gone[4][1] - gone[1][1], gone[4][0] - gone[1][0]))                    # the numbers of place_rim.py
LAD_AT = [gone[1][k] + d(LAD_WAY, math.dist(gone[1], gone[4]) - 5 - 14)[k] for k in (0, 1)]
hatch = []
for f0, f1, s0, s1, z0, z1 in ((5, 101, 43, 51, 0, 7), (5, 101, -51, -43, 0, 7), (93, 101.5, -50, 50, 0, 7.4), (5.5, 13, -50, 50, 0, 7.4), (12, 94, -44, 44, 0, 4.6),       # frame and lid
                               (32, 37, -41, 41, 4, 6.6), (68, 73, -41, 41, 4, 6.6), (86, 98, -31, -20, 4, 10), (86, 98, 20, 31, 4, 10),                                # ribs and hinges
                               (19, 21, -8, 8, 7.4, 9.4), (19.2, 20.8, -8, -6.2, 4, 8), (19.2, 20.8, 6.2, 8, 4, 8)):                                                    # handle
    f, s = -(f0 + f1) / 2, (s0 + s1) / 2                                                            # it lies on the side of the climber, away from the end of the gap
    c, n = d(LAD_WAY)
    hatch.append((LAD_AT[0] + f * c - s * n, LAD_AT[1] + f * n + s * c, z + (z0 + z1) / 2, LAD_WAY, 0, ((f1 - f0) / 100, (s1 - s0) / 100, (z1 - z0) / 100)))
for s in (-1, 1):                                                                                   # a brace on each rail
    a, b = (0.0, s * 27.0, 84.0), (-62.0, s * 47.0, 5.0)
    a, b = ([LAD_AT[0] + q[0] * d(LAD_WAY)[0] - q[1] * d(LAD_WAY)[1], LAD_AT[1] + q[0] * d(LAD_WAY)[1] + q[1] * d(LAD_WAY)[0], z + q[2]] for q in (a, b))
    hatch.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, unreal.Rotator(roll=0, pitch=math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2]))), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), 0, (math.dist(a, b) / 100, 0.035, 0.035)))
SEEN.append(big_row('Ring_New_Hatch', 'SM_Center_Bar', hatch))
# A wall stands in front of the ledges with the drops. Through the tank one still gets behind it
NEW = (4420, 5930, 560, 1560)
GAP = (-W + 25, -W + 345, 930)                      # its opening towards the bridge: x from and to, upper edge
SEEN.append(big_row('Ring_New_Wall', 'SM_Wall_Shaft_A', [(-W + 420, NEW[0] + 377.5 + 755 * i, NEW[2] + 500 * k, 0, 0, (0.6, 0.755, 0.5)) for i in range(2) for k in range(2)]))
boxes = [(-W - 40, -W + 460, NEW[0], NEW[1] + 30, NEW[3] - 15, NEW[3] + 55), (-W - 35, -W + 455, NEW[0] + 5, NEW[1] + 25, NEW[2] - 50, NEW[2] + 10),       # roof and foot
         (-W - 20, GAP[0], NEW[1] - 60, NEW[1], NEW[2], NEW[3]), (GAP[1], -W + 420, NEW[1] - 60, NEW[1], NEW[2], NEW[3]), (GAP[0] - 1, GAP[1] + 1, NEW[1] - 59, NEW[1] - 1, GAP[2], NEW[3])]
boxes += [(-W + 407, -W + 457, NEW[0] + 1480 / 6 * k, NEW[0] + 30 + 1480 / 6 * k, NEW[2] + 10, NEW[3] - 10) for k in range(7)]
boxes += [(GAP[0] - 30, GAP[1] + 30, NEW[1] - 1, NEW[1] + 14, GAP[2] - 2, GAP[2] + 34), (-W + 60, -W + 380, NEW[1] - 1, NEW[1] + 10, 1240, 1290)]
SEEN.append(big_row('Ring_New_Wall_Sides', 'SM_Block', [((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, 0, 0, ((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100)) for x0, x1, y0, y1, z0, z1 in boxes]))
SEEN.append(big_row('Ring_New_Wall_Lamps', 'SM_LightStrip_Warm', [(-W + 470, NEW[0] + 360 + 760 * k, NEW[3] + 90 - 60 * k, 0, 0, (1.4, 0.7, 1.4)) for k in range(2)], lights=1, light_intensity=60.0, light_radius=1700.0))
appears('Ring_New_Lining', 'SM_Block', -W + 348, (4600 + NEW[1] - 62) / 2, (NEW[2] + 10 + NEW[3] - 15) / 2, 0, (-4000, 0, 0), ((24 / 100, (NEW[1] - 62 - 4600) / 100, (NEW[3] - NEW[2] - 25) / 100)))
# In front of it a new way leads from the bridge down to the first ledge, around the tank. It also saves the ladder inside
TANK = (-W, 3200)
for part in 'AB':
    appears(f'Ring_Round_{part}', f'SM_Ring_Round_{part}', *TANK, 0, 0, (-9000, 6000, 0))
# Planks over the two gaps of the ledge at +Y: the second one is too high to jump back
appears('Ring_Plank_1', 'SM_Ring_Plank_52', -300, W - 190, 418, 0, (0, 3000, 0))
appears('Ring_Plank_2', 'SM_Ring_Plank_60', -960, W - 190, 418, 180, (0, 3000, 0))
# Lamps on both: the way home can be read from the pier
line = [way[0]]
for b in rp.curve_points(way, 'bridge', 80, 40)[1:]:
    a, n = line[-1], max(1, math.ceil(math.dist(line[-1], b) / 40))
    line += [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(1, n + 1)]
run = [0.0]
for a, b in zip(line, line[1:]):
    run.append(run[-1] + math.dist(a, b))
start = run[min(range(len(line)), key=lambda i: math.dist(line[i], gone[1]))]
posts = []
for at in (-1020, -430, 160, 750, 1340, 1930, 2520):
    i = min(range(1, len(line) - 1), key=lambda i: abs(run[i] - start - at))
    yaw = math.degrees(math.atan2(line[i + 1][1] - line[i - 1][1], line[i + 1][0] - line[i - 1][0]))
    c, s = d(yaw)
    posts.append((line[i][0] + 184 * s, line[i][1] - 184 * c, 480, yaw))           # on its left side, or it stands in front of the shaft
for at in kit.ROUND_LAMPS:
    (x, y, z), yaw = kit.round_at(at, -kit.ROUND['half'] - 5)
    posts.append((TANK[0] + x, TANK[1] + y, z, yaw))
SEEN.append(big_row('Ring_New_Posts', 'SM_Ring_Lamp_Post', [(*q, 0, 1.0) for q in posts]))
SEEN.append(big_row('Ring_New_Lamps', 'SM_LightStrip_Warm', [(x - kit.POST[0] * d(yaw)[1], y + kit.POST[0] * d(yaw)[0], z + kit.POST[1], yaw + 90, 0, (1.8, 0.45, 1.0)) for x, y, z, yaw in posts],
                    lights=4, light_intensity=36.0, light_radius=1700.0))

# The first opening of the long lift, 200 m below the pier in the wall at -X. `descent` is not loaded here, so one looked through the hole into nothing, and it was a pale plate. This is what stands behind
# it instead: the same tunnel, a little smaller than the real one, for the case that both are there. It ends in front of the lift shaft
G = 'Far/Lift_View'
Q0, Q1, FAR_X, LOW_Z, TOP_Z = -4892, -3108, -11070, -12692, -10112
for box in ((FAR_X, -W - 12, Q0, Q1, LOW_Z - 60, LOW_Z), (FAR_X, -W - 12, Q0, Q1, TOP_Z, TOP_Z + 60), (FAR_X, -W - 12, Q0 - 60, Q0, LOW_Z - 60, TOP_Z + 60), (FAR_X, -W - 12, Q1, Q1 + 60, LOW_Z - 60, TOP_Z + 60),
            (-W - 90, -W - 14, -5004, Q0 - 60, -13004, -9996), (-W - 90, -W - 14, Q1 + 60, -2996, -13004, -9996),                        # what is left of the panel around it
            (-W - 90, -W - 14, Q0 - 60, Q1 + 60, -13004, LOW_Z - 60), (-W - 90, -W - 14, Q0 - 60, Q1 + 60, TOP_Z + 60, -9996),
            (FAR_X, FAR_X + 20, Q0, Q1, LOW_Z, TOP_Z), (FAR_X + 20, FAR_X + 84, Q0, -4350, LOW_Z, TOP_Z), (FAR_X + 20, FAR_X + 84, -3650, Q1, LOW_Z, TOP_Z),       # the gate of the lift
            (FAR_X + 20, FAR_X + 84, -4350, -3650, -11300, TOP_Z), *((x - 14, x + 14, Q0, Q1, LOW_Z, LOW_Z + 18) for x in (-10250, -10490, -10730, -10950))):
    p.block(G, *box, False)
for y in (-4430, -3570):
    p.add(G, 'SM_LightStrip_Warm', FAR_X + 92, y, -11900, yaw=0, roll=90, scale=(1.6, 2.2, 1.6), collide=False)

# --- 9. The lamps on the player's own way ----------------------------------------------------------------------------------------------------

# What can be seen from the shaft stays dark until the train has come
SEEN.append(big_row('Ring_Way_Pipe', 'SM_LightStrip_Warm', [(BX, DOOR_B - 40, RZ + 297, -90, 0, (1, 0.5, 0.6)), (AX, DOOR_A + 40, RZ + 297, 90, 0, (1, 0.5, 0.6))], lights=2, light_intensity=20.0, light_radius=1900.0))
SEEN.append(big_row('Ring_Way_Bridge', 'SM_LightStrip_Warm', [(BX - 104, RY - 262, RZ + 236, 0, 0, (1, 0.3, 0.6))], lights=1, light_intensity=16.0, light_radius=1500.0))     # on a rope, at the far side of the gap
p.block('Pipe/Ropes', BX - 122, BX - 108, RY - 330, RY - 194, RZ + 244, RZ + 250, collide=False)
# The pipe wakes up rib after rib, from the door to the mouth: that shows how long it is
ribs = [(x, a, PIPE - 30 - deep) for x, deep in ((13060, 110), (12060, 70), (10640, 90)) for a in (48, 70, 110, 132, 228, 312) + ((90,) if x < 12000 else ())]
strips = []
for x, a, inner in ribs:
    c, s = d(a)
    turn = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(1, 0, 0), unreal.Vector(0, -c, -s))
    strips.append((x, RY + (inner - 8) * c, RZ + (inner - 8) * s, turn, 0, (1.6, 0.85, 1.1)))
SEEN.append(big_row('Ring_Way_Ribs', 'SM_LightStrip_Warm', strips, 0.16, lights=2, light_intensity=34.0, light_radius=2600.0))
OUTSIDE = [(PX[0] - 12, sum(GATE) / 2, HALL + SH + 84, 180, 0, (1, 0.8, 0.7)), (WY - 8, 9350, F2 + 260, 180, 0, (1, 0.5, 0.7)), (8000, WY - 8, F3 + 270, -90, 0, (1, 0.5, 0.7)),
           (MX0 + 230, MY - 40, F3 + 300, -90, 0, (1, 0.45, 0.7)), (6020, WY - 8, F4 + 270, -90, 0, (1, 0.5, 0.7)), (4480, WY - 8, LOWER + 280, -90, 0, (1, 0.5, 0.7))]
for i, (x, y, z, yaw, _, s) in enumerate(OUTSIDE):             # comes on lamp by lamp while the player climbs down, each before they are at the next edge
    c, sn = d(yaw)
    p.on_trail(f'Out_{i + 1}', 'SM_Lamp_Trail', (x, y, z), (x + 40 * c, y + 40 * sn, z), 28.9, 1400, yaw, scale=s, reach=1600)
p.add('Ledges/Holders', 'SM_Block', PX[0] - 10, sum(GATE) / 2, HALL + SH + 100, scale=(0.5, 3.6, 0.12))
for x, y, z, yaw, _, s in OUTSIDE[1:]:
    c, sn = d(yaw)
    p.add('Ledges/Holders', 'SM_Block', x - 40 * c, y - 40 * sn, z + 12, yaw=yaw, scale=(1.1, 0.16, 0.10))
    p.add('Ledges/Holders', 'SM_Block', x + 2 * c, y + 2 * sn, z + 13, yaw=yaw, scale=(0.24, s[1] * 4.3, 0.08))
p.trigger('Ring_Arrival', BX - 380, BX + 380, DOOR_B - 430, TRAIN['B'][1] + 150, RZ - 40, RZ + 300,
          [(L(label), ACT.POWER_ON, 0.0) for label in SEEN] + [(L(label), ACT.MOVE_TO_END, 0.0) for label in ARRIVES])
p.sphere('Sphere_Ring', 12296, DOOR_B - 50, RZ, -90, view=-163, later=[(L('Crank_Ring'), -163)], touch=480, lamps=SEEN)

p.wall_lamp('Well_1', X1 - 60, 1330, RZ + 290, 180, 12, 1500, 150, trail=True, reach=900)
p.wall_lamp('Well_2', X0 + 60, 1720, RZ + 1330, 0, 14, 1500, 150, trail=True, reach=800)
p.wall_lamp('Well_3', X1 - 60, 2100, TOP + 240, 180, 13, 1400, 130, trail=True, reach=800)
p.wall_lamp('Up', AX - 140, 3180, TOP + 226, 0, 9, 1000, 120, trail=True)
p.wall_lamp('Hall_1', 11900, CY0 + 60, HALL + 420, 90, 13, 2000, 180, trail=True, reach=1000)
p.wall_lamp('Hall_2', 12100, CY1 - 60, HALL + 360, -90, 13, 1900, 170, trail=True, reach=1000)
p.lamp('Ring_Hall_Cold', BX, RY, HIGH - 190, 20, 2000, strip=0, color=COLD)          # above the drum, so that its ropes stand out
p.add('Light', 'SM_LightStrip', BX, RY, HIGH - 160, scale=(0.7, 1.0, 0.6))
p.wall_lamp('Room', 11080, SY1 - 60, HALL + 250, -90, 11, 1500, 170, trail=True, reach=900)
p.lamp('Ring_Crank', SX0 + 60, 7150, HALL + 268, 7, 620, strip=0)
p.add('Light', 'SM_LightStrip_Warm', SX0 + 22, 7150, HALL + 258, scale=(1, 0.22, 0.6))
p.lamp('Ring_Lever', LVX - 60, LVY + 20, LOWER + 190, 1.4, 300, strip=0)              # only the lever, or it takes the dark from what lies below
p.haze('Ring_Hole', BX, RY, HALL - 700, 420, 480, 900, (0.020, 0.028, 0.038), noise=0.4)
p.haze('Ring_Shutter_Air', 9900, 7540, HALL + 160, 420, 420, 300, (0.028, 0.040, 0.056))
p.haze('Ring_Well', CX, CY, RZ + 700, 640, 640, 900, (0.016, 0.014, 0.012), noise=0.3)

# --- 10. The lever: the lamps finish their way ------------------------------------------------------------------------------------------------

# Everything follows Music_Ring (58 s). Its bars begin at 4.6, 9.6, 14.6, 19.6, 24.6, 29.6 (the loudest), 34.8 and 40.2 s
WALL = 255                                          # as for the lamps of place_power.py
steps = []                                          # (label, seconds after the lever)


def lamps_on(label, spots, at, interval, lamp='SM_Shaft_Lamp', glow='SM_Shaft_Glow', wide=1.0, bright=1.0, sound='None'):
    """Large lamps on the walls and their light behind them, both with the same rhythm. spots: (x, y, z, yaw, roll)."""
    out = []
    for x, y, z, yaw, roll in spots:
        c, s = d(yaw)
        out.append((x - 120 * c, y - 120 * s, z, yaw, roll, (1, wide * bright, bright)))
    if lamp:
        steps.append((big_row(label, lamp, [(*q, (1, wide, max(wide, 1.0))) for q in spots], interval, sound), at))
    steps.append((big_row(f'{label}_Glow', glow, out, interval, 'None' if lamp else sound), at))


# 0 s: the ring lights up at last. More lamps between the twelve that had failed
wreath = []
for k in range(12):
    a = 270 - 30 * k
    c, s = d(a, 2440)
    wreath.append((W - 1285, RY + c, RZ + s, 180, math.degrees(math.atan2(-c, s))))
steps += [('Row_Power_Crown', 0.5), ('Row_Power_Crown_Glow', 0.5)]      # they went out again an hour ago, now they stay. In place_power.py
lamps_on('Row_Ring_Wreath', wreath, 0.5, 0.33, wide=0.42, bright=0.8, sound='Power_Up')
# 4.6 s: down on both sides of the old row, to where it had begun
for side, name in ((-1, 'Left'), (1, 'Right')):
    lamps_on(f'Row_Ring_Down_{name}', [(W - WALL, RY + side * 940, 6925 - 950 * i, 180, 0) for i in range(15)], 4.6, 0.62, wide=0.4, bright=0.75)
steps.append(('Row_Thread_Power', 4.6))              # and the line beside them, in place_power.py
# 14.6 s: and on into the depth, once around the shaft
around = [(W - WALL, u, 180) for u in (5200, 3300, 1500, -400, -2600, -4500, -6400, -8300)]
around += [(u, -W + WALL, 90) for u in (8200, 6300, 4300, 2500, 500, -1300, -3300, -5200, -7000, -8700)]
around += [(-W + WALL, u, 0) for u in (-8200, -6400, -4400, -2600, -600, 1200, 3200, 5000)]
spots, z = [], -7700.0
for i, (x, y, yaw) in enumerate(around):
    if i in (6, 13, 19):                            # broken ones
        continue
    spots.append((x, y, z - 95 * i - (0, 260, 120)[(i // 3) % 3], yaw, 0))
lamps_on('Row_Ring_Around', spots, 14.6, 0.32, wide=0.8)
# Then others answer. 19.6 s, amber: two shafts of lamps, one above the other, as over the weights
lamps_on('Row_Ring_Amber', [(x, -W + WALL, z, 90, 0) for x, z in ((6900, -10100), (4700, -10500), (6900, -10900), (4700, -11300), (6900, -11700), (4700, -12100), (6900, -12500), (4700, -12900))],
         19.6, 0.5, wide=1.1, bright=1.15, sound='Structure_Groan_2')
# 24.6 s, teal: lines that lie as still as water
lamps_on('Row_Ring_Teal', [(x, -W + WALL, z, 90, 0) for x, z in ((2600, -10900), (1300, -10900), (0, -10900), (-1300, -10900), (-2000, -11650), (-700, -11650), (600, -11650), (1900, -11650), (200, -12400))],
         24.6, 0.42, 'SM_Ring_Lamp_Teal', 'SM_Ring_Glow_Teal', wide=1.12, bright=1.1)
# 29.6 s, the loudest moment: somebody welds. White flashes at once in many places, and sparks that fall from them
arcs = [(-W + WALL, y, z, 0, 0) for y, z in ((-7400, -12700), (-8500, -14300), (-6100, -13600), (-7000, -15600), (-5300, -11800), (-8300, -11600), (-5700, -15200))]
lamps_on('Row_Ring_Arc', arcs, 29.6, 0.22, None, 'SM_Ring_Glow_Arc', wide=0.8, bright=0.9)
steps.append((big_row('Row_Ring_Arc_Lamps', 'SM_LightStrip', [(x + 60, y, z + 60, 0, 40 * i, (3, 0.5, 9)) for i, (x, y, z, *_) in enumerate(arcs)], 0.22), 29.6))
steps.append((big_row('Row_Ring_Sparks', 'SM_Sparks', [(x + 90, y, z + 40, 0, 0, 7.0) for x, y, z, *_ in arcs], 0.22), 29.6))
# 34.8 s, pale: tall windows open side by side, as in front of the planet
lamps_on('Row_Ring_Pale', [(-W + WALL, y, -12950, 0, 90) for y in (-3300, -2700, -2100, -1500, -900, -300, 300)], 34.8, 0.7, 'SM_Ring_Lamp_Pale', 'SM_Ring_Glow_Pale', wide=1.7, bright=1.25)
# Meanwhile small lamps run home along the ledge at +Y, from the balcony to the bridge. The last one of all is that above the first door: 40.2 s, the last bar
home = [(x, W - 58, z) for x, z in ((2380, 262), (1330, 330), (640, 770), (-640, 730), (-1720, 780), (-3650, 780), (-5500, 780), (-6120, 780))]
steps.append((big_row('Row_Ring_Home', 'SM_LightStrip_Warm', [(*q, -90, 0, (1.4, 0.5, 0.9)) for q in home], 0.52, lights=5, light_intensity=16.0, light_radius=1500.0), 35.4))
steps.append(('Row_Thread_Rim', 35.4))               # over them the line, in place_rim.py
for x, y, z in home:                                # what holds them
    p.add('Home/Holders', 'SM_Block', x, y + 22, z + 13, yaw=-90, scale=(0.60, 0.16, 0.10))
    p.add('Home/Holders', 'SM_Block', x, y - 1, z + 14, yaw=-90, scale=(0.22, 2.12, 0.07))
DOOR = (-W + 150, 500, 640)
p.add('Home/Case', 'SM_Shaft_Lamp_Case', *DOOR, scale=(1, 0.42, 1))
steps.append((big_row('Row_Ring_Last', 'SM_Shaft_Lamp', [(*DOOR, 0, 0, (1, 0.42, 1))], sound='Light_Thud', lights=1, light_intensity=60.0, light_radius=1900.0), 40.2))
steps.append((big_row('Row_Ring_Last_Glow', 'SM_Shaft_Glow', [(-W + 60, 500, 640, 0, 0, (1, 0.6, 0.7))]), 40.2))

# --- 10b. The way home ---------------------------------------------------------------------------------------------------------------------------

# The platform. It has no power until the lever, and comes up when the last lamp is on
lift = p.lift('Lift_Home', HX, HY, HOME, LOWER - HOME, speed=600, acceleration=80.0, powered=False, mesh='SM_Ring_Lift', sound_radius=6000.0,
              calls=[(3379, HY + 150, 180, 'start'), (4060, WY - 44, -90, 'end')])
p.add('Home/Call', 'SM_Post_Pipes', 3380, HY + 150, HOME, yaw=180, collide=True)            # on the balcony, in the line of its railing. The torn cable at its foot belongs to place_rim.py
p.block('Home/Call', 4060 - 36, 4060 + 36, WY - 43, WY + 40, LOWER + 82, LOWER + 178)
p.block('Home/Call', 4060 - 8, 4060 + 8, WY - 24, WY - 8, LOWER, LOWER + 83, collide=False)
p.attach(p.single('Lift_Home_Glass', 'SM_LightStrip_Dead', HX, HY + 62, HOME + 303, 90, scale=(1.5, 0.34, 0.45), folder='Home'), lift)
big_row('Lift_Home_Lamp', 'SM_LightStrip_Warm', [(HX, HY + 62, HOME + 303, 90, 0, (1.7, 0.35, 0.5))], sound='Power_Up', lights=1, light_intensity=15.0, light_radius=1100.0)
p.attach(ROWS['Lift_Home_Lamp'], lift)
MAST = HY + kit.HOME['mast']
n = 10
low, high = HOME - 160, LOWER + 412
for i in range(n):
    p.add('Home/Mast', 'SM_Ring_Mast', HX, MAST, low + (high - low) * i / n, scale=(1, 1, (high - low) / n / 1000))
for z in (2350, 3850, 5350, 6850, 8250, LOWER + 380):           # not lower: there the gangway of the hoist goes up and down behind it
    p.add('Home/Mast', 'SM_Ring_Mast_Arm', HX, MAST, z)
p.add('Home/Ends', 'SM_Ring_Mast_Foot', HX, HY, HOME, collide=True)
p.add('Home/Ends', 'SM_Ring_Mast_Head', HX, HY, LOWER, collide=True)

# At the first door, where one stool stood beside the fishing pole: a second one, and a candle on it
SX, SY = -W + 292, 652
stool = appears('Ring_Home_Stool', 'SM_Stool', SX, SY, 0, 75, (-600, 0, -6000), by_lever=True)
for part in ('SM_Candle', 'SM_Candle_Plate'):
    p.attach(p.single(f'Ring_Home_{part[3:]}', part, SX - 600, SY, 45 - 6000, 40, folder='Home'), stool)
steps.append((big_row('Ring_Home_Flame', 'SM_Ring_Flame', [(SX, SY, 45 + 6.6, 0, 0, 1.0)], lights=1, light_intensity=1.6, light_radius=420.0), 0.0))

music = p.spawn(unreal.StratumMusicMoment, 'Ring_Music', f'{p.tag}/Mechanisms', *EYE)
p.put(music, music='Music_Ring', volume=1.0, fade_in=0.0, duck=0.65)
p.lever('Lever_Ring', LVX, LVY, LOWER + 125, kit.STAND[2] - 90,
        [(L('Ring_Music'), ACT.POWER_ON, 0.0), *((L(label), ACT.POWER_ON, at) for label, at in steps), (L('Ring_Home_Stool'), ACT.MOVE_TO_END, 0.0),
         (L('Lift_Home'), ACT.POWER_ON, 43.6), (L('Lift_Home_Lamp'), ACT.POWER_ON, 43.6), (L('Row_Home'), ACT.POWER_ON, 43.6), (L('Rim_Trail_Return'), ACT.POWER_ON, 43.6), (L('Lift_Home'), ACT.MOVE_TO_END, 44.4)])
# The card comes at home, in the first room, see place_cell.py. Whoever stays on the pier has the lamps and the music

# --- 11. Sound, zones -----------------------------------------------------------------------------------------------------------------------------

p.sound('Ring_Pipe', 'Cavern_Loop', 11800, RY, RZ + 200, 0.5, 4200, 0.8)
p.sound('Ring_Well', 'Chains_Loop', CX, CY, RZ + 900, 0.35, 1700, 0.8)
p.sound('Ring_Hall', 'Hum_Loop', BX, RY, AXIS, 0.4, 2000, 0.6)
p.sound('Ring_Out', 'Wind_Loop', 7200, 9000, F3 + 200, 0.5, 5000, 0.9)
p.reflection('Ring_Pipe', 11900, RY, RZ + 300, 2100)
p.reflection('Ring_Well', CX, CY, RZ + 1000, 1400)
p.reflection('Ring_Hall', 11800, 5700, HALL + 300, 1700)

p.fall_zone('Ring_Fall_Bridge', 8000, 13980, RY - 900, DOOR_B + 60, RZ - 2200, RZ - 250, (BX, DOOR_B - 200, RZ), -90)
p.fall_zone('Ring_Fall_Ledge', 8000, 13980, DOOR_A - 60, RY - 900, RZ - 2200, RZ - 250, (BX, DOOR_A + 210, RZ), 180)
p.fall_zone('Ring_Fall_Oriel', 8000, W, 1000, 3600, 7000, OZ - 300, (X0 + 150, 2350, OZ), 180)
p.fall_zone('Ring_Fall_Step', 8500, W, 6900, W, 7000, F1 - 260, (9740, 7700, F1), 90)
p.fall_zone('Ring_Fall_Walk', MX0 - 360, 8500, 8300, W, 7000, F1 - 460, (9300, WY - 170, F2), 180)
p.fall_zone('Ring_Fall_Gap', LX + 260, MX0 - 360, 8300, W, 7000, F1 - 540, (MX0 - 200, WY - 170, F3), 180)
p.fall_zone('Ring_Fall_Pier', 3000, LX + 260, 6500, W, 5000, LOWER - 200, (4800, WY - 260, LOWER), 180)

p.fall_zone('Ring_Fall_Home', 3300, 4000, 8900, W, -70, 5000, (3000, 9400, HOME), 180)           # from the platform. Higher up Ring_Fall_Pier takes care of it

T = TRAIN['B']
p.here(BX - 700, BX + 700, DOOR_B, T[1] + 260, RZ - 100, RZ + 400, 'ring train')
p.here(8000, 14000, DOOR_A - 60, DOOR_B, RZ - 2300, RZ + 2300, 'ring pipe')
p.here(9700, 11900, 1000, DOOR_A - 60, RZ - 150, HALL + 100, 'ring well')
p.here(11350, 13400, 2500, 6990, TOP - 100, HIGH, 'ring hall')
p.here(9400, 12000, 6890, 8100, HALL - 100, HALL + 460, 'ring shutter')
p.here(2900, W, 6400, W, 1500, HALL + 600, 'ring outside')                 # lower down begins 'rim east'
CABIN = dict(like='inside', fog_density=0.0, blend=1.0, priority=3)
for end, (x, y, z) in TRAIN.items():                 # both alike, or the change of cabins would show
    p.mood(f'Cabin_{end}', x - 420, x + 420, y - 172, y + 172, z - 60, z + 300, fog_z=z, **CABIN)
p.mood('Pipe', W, 14000, DOOR_A - 100, T[1] - 180, RZ - 2300, RZ + 2300, ambient_intensity=0.075, fog_density=0.006)
p.mood('Well', X0 - 100, X1 + 100, Y0 - 100, DOOR_A - 95, RZ - 100, TOP + 320, 'inside', priority=1, blend=2.0, fog_density=0.004)
p.mood('Up', AX - 160, AX + 160, Y1 + 100, CY0 - 50, TOP - 70, HALL + 420, 'inside', priority=2, blend=2.0, fog_density=0.004)
p.mood('Hall', CX0 - 60, CX1 + 60, CY0 - 50, CY1 + 50, HALL - 60, HIGH, 'inside', priority=1, blend=2.0, fog_density=0.004)
p.mood('Shutter', SX0 - 60, SX1 + 60, SY0 - 50, SY1 + 60, HALL - 60, HALL + SH, 'inside', priority=1, blend=2.0, fog_density=0.004)

# --- 12. The route of the automatic player -----------------------------------------------------------------------------------------------------------

(ax, ay, az), (bx, by, bz) = TRAIN['A'], TRAIN['B']
go = p.go
go('walk', ax, ay - 620, az)
go('walk', ax, ay - 300, az)
go('walk', ax, ay - 20, az)
go('walk', ax + AHEAD * 285, ay + 104, az)
go('use', 'Lever_Dark')
go('sleep', 14)
go('shot', '01_Dark', 90 + AHEAD * 82, 0)
go('train', 'Ring_Train', round((kit.STUB + 1.5 * kit.PIECE) / LENGTH, 4))
go('shot', '01b_Faster', 90 - AHEAD * 60, 2)
go('train', 'Ring_Train', 0.45)
go('shot', '01c_OnlyALine', 90 - AHEAD * 60, 2)
go('train', 'Ring_Train', 1)
go('walk', bx, by - 20, bz)
go('walk', bx, by - 400, bz)
go('wait', 'Ring_Door', 1)
go('walk', bx, DOOR_B - 190, RZ)
go('expect', 'Sphere_Ring')
go('shot', '02_Pipe', -90, 4)
go('walk', BX - 20, RY + 720, RZ)
go('shot', '03_ThroughTheRing', -165, -20)
go('jump', BX, TORN[1] + 25, BX, TORN[-1] - 110, RZ)
go('walk', BX, DOOR_A + 250, RZ)
go('shot', '04_BackAcross', 92, 6)
go('walk', BX - 250, DOOR_A + 180, RZ)
go('jump', BX - 340, DOOR_A + 180, LEDGE[1] - 90, DOOR_A + 180, RZ)
go('walk', AX, DOOR_A + 180, RZ)
go('walk', AX, DOOR_A - 200, RZ)
go('walk', AX, Y1 - 150, RZ)
go('shot', '05_Well', -125, 18)
go('walk', AX, Y1 - 280, RZ)
go('walk', AX, Y0 + 160, RZ + FLIGHT)
go('walk', X0 + 150, Y0 + 150, RZ + 2 * FLIGHT)
go('walk', X0 + 150, Y1 - 150, RZ + 3 * FLIGHT)
go('walk', OX + 330, 2350, OZ)
go('walk', OX + 58, OA + 92, OZ)
go('shot', '07_Gantry', -178, -44)
go('walk', X0 + 150, Y1 - 150, OZ)
go('walk', AX, Y1 - 150, TOP)
go('walk', AX, UP - 60, TOP)
go('walk', AX, CY0 + 120, HALL)
go('shot', '09_Hall', 32, 6)
go('walk', 11880, 4790, HALL)
go('walk', HX0 - 85, 4786, HALL)
go('walk', LOOK[2] - 62, 4786, HALL + 8)
go('shot', '10_Hole', 58, -75)
go('walk', HX0 - 85, 4786, HALL)
go('walk', 11860, 4860, HALL)
go('walk', AX, 6500, HALL)
go('walk', AX, SY0 + 200, HALL)
go('walk', SX0 + 130, 7150, HALL)
go('crank', 'Crank_Ring')
go('wait', 'Ring_Shutter', 1)
go('walk', SX0 + 180, 7540, HALL)
go('walk', 9640, 7540, F1)
go('shot', '12_TheBridgeIsWhole', 171, -35)
go('walk', WY - 170, 7840, F1)
go('jump', WY - 170, 8845, WY - 170, 9220, F2)
go('walk', WY - 170, WY - 170, F2)
go('shot', '13_Corner', -140, -14)
go('jump', 8580, WY - 170, 8330, WY - 170, F3)
go('walk', MX1 + 220, WY - 170, F3)
go('walk', MX1 + 220, MY - 190, F3)
go('shot', '14_AroundThePillar', -110, -40)
go('walk', MX0 - 200, MY - 190, F3)
go('walk', MX0 - 200, WY - 170, F3)
go('walk', 6640, WY - 170, F3)
go('jump', 6535, WY - 170, 6150, WY - 170, F4)
go('walk', LX, 9600, F4)
go('walk', LX, 9700, F4)
go('use', 'Button_Ring_Lift')
go('ride', 'Ring_Lift', 0.45, '15_Down', -52, -14)
go('wait', 'Ring_Lift', 1)
go('walk', 4860, 9600, LOWER)
go('walk', PIER_X, PIER_Y + 120, LOWER)
go('walk', PIER_X, PIER_Y - kit.PIER[0] - 60, LOWER)
go('shot', '16_Before', -32, -22)
go('walk', *END, LOWER)
go('shot', '17_BeforeDown', -88, -44)
go('use', 'Lever_Ring')
go('sleep', 11)
go('shot', '18_LampsDown', -32, -30)
go('sleep', 11)
go('shot', '19_Amber', -82, -44)
go('sleep', 21)
go('shot', '20_Answers', -112, -45)
go('shot', '21_Pale', -146, -44)
go('shot', '22_FirstDoor', -153, -30)
# Home. The platform comes by itself
go('walk', PIER_X, PIER_Y + 150, LOWER)
go('walk', 4280, 9440, LOWER)
go('walk', 3965, HY, LOWER)
go('sleep', 12)                                  # it is there 67.6 s after the lever
go('shot', '23_ItComes', 184, -58)
go('wait', 'Lift_Home', 1)
go('walk', HX + 60, HY + 60, LOWER)
go('use', 'Button_Lift_Home')
go('walk', HX - 60, HY - 170)
go('sleep', 5)
go('shot', '24_Down', -118, -34)
go('sleep', 5)
go('shot', '25_TheWholeShaft', -150, -16)
go('sleep', 5)
go('shot', '26_TheWayHome', 176, -10)
go('wait', 'Lift_Home', 0)
go('walk', HX - 120, HY, HOME)
go('walk', 3230, HY, HOME)
go('shot', '27_TheChairAgain', 180, -6)
go('walk', 3100, 9420, HOME)
go('walk', 3000, W - 190, HOME)
go('walk', 1480, W - 190, HOME)
go('walk', 560, W - 190, 470)
go('walk', -640, W - 190, 418)
go('walk', -1700, W - 190, 478)
go('walk', -2100, 9850, 478)
go('walk', -3500, W - 190, 478)
go('walk', -5200, W - 190, 478)
for x, y, z in reversed(rp.curve_points(way, 'bridge', 80, 500)):
    if y < W - 260:
        go('walk', x, y, z)
        if abs(y - 8680) < 200:
            go('shot', '28_TheBridge', 222, -4)
go('walk', -9400, 6120, 480)
for i in range(11):
    (x, y, z), _ = kit.round_at(60 + (kit.round_way()[1] - 60) * i / 10)
    go('walk', TANK[0] + x, TANK[1] + y, z)
    if i in (0, 5):
        go('shot', *(('29_AroundTheTank', -64, -4) if i == 0 else ('30_Below', -20, 4)))
go('walk', -W + 185, 1680, 0)
go('jump', -W + 185, 1545, -W + 185, 1220, 0)
go('walk', -W + 185, 880, 0)
go('walk', -W + 170, 440, 0)
go('shot', '31_TwoStools', 52, -26)
go('shot', '32_TheRing', 14, 28)

p.bench('640_RingArrival', BX - 20, RY + 720, RZ + 165, -165, -20)
p.bench('641_RingHall', AX, CY0 + 120, HALL + 165, 32, 6)
p.bench('642_RingOriel', OX + 58, OA + 92, OZ + 165, -178, -44)
p.bench('643_RingStep', 9640, 7540, F1 + 165, 171, -35)
p.bench('644_RingPier', *EYE, -36, -22)                 # before the lever, and once more with the rows on (Row_Ring_*)
p.bench('645_RingDepth', *EYE, -100, -45)
p.bench('646_RingLift', LX, 9500, F4 + 165, -60, -30)
p.bench('647_RingHome', HX - 60, HY - 170, 4500, -150, -16)             # from the platform, with the rows on
p.bench('648_RingRound', TANK[0] + kit.round_at(1500)[0][0], TANK[1] + kit.round_at(1500)[0][1], kit.round_at(1500)[0][2] + 165, -64, -4)
p.bench('649_RingEnd', -W + 170, 440, 165, 14, 28)
RESULT = p.finish()
