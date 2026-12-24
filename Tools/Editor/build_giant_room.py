"""Builds /Game/Stratum/Maps/L_GiantRoom: one view into a room so large that a planet hangs in its middle. Units are cm. Safe to run again.
Run build_kit_giant.py first (once, it takes about a minute), then this.

The player starts in a short dark corridor, turns a corner and enters an abandoned control center on its highest level, at the back. Rows of desks
go down from there to a window 14 m wide, and the planet is behind it. Its middle opens onto a balcony with a railing and the last lever.
+X points out of the window, the floor there is at z = 0, the wall of the giant room at x = 0. What is outside is described in build_kit_giant.py.
"""
import importlib
import math
import os
import random
import sys
import types

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_giant as kit
import map_lib
importlib.reload(map_lib)       # an open editor would keep the old versions
importlib.reload(kit)

# --- Numbers to tune ---------------------------------------------------------

PLANET_LIGHT = 760.0            # candela of the light that falls in through the window
AMBIENT = 0.05                  # light without a direction. L_Demo has 0.08
HIGH, LOW = 900, 570            # ceiling at the window and above the last tier
STEP = -1250                    # where it gets higher
SILL, TOP = 95, 770             # the window: height of the wall below it, and its upper edge. An invisible pane closes it
WINDOW, SIDE, BACK = 700, 1080, -2000       # half the width of the window and of the hall, and its back wall
TIERS = ((0, -1000, 0), (-1000, -1300, 80), (-1300, -1600, 160), (-1600, BACK, 240))        # from x, to x, floor. The player enters on the last one
ENTRY = 240
AISLE = 130                     # half the width of the way down in the middle
BALCONY = 262                   # how far it sticks out
CORNER = -2000                  # y of the corner in the corridor

WORLD = globals().get('WORLD')   # from build_world.py: this place is one part of L_World then
m = map_lib.Map('L_World', 'Giant', offset=WORLD['giant'], far_tag='Far_Giant') if WORLD else map_lib.Map('L_GiantRoom', 'Giant')
rng = random.Random(61)

# --- Corridor ----------------------------------------------------------------

C = 'Corridor'
CX0, CX1, CX2 = -2500, -1990, -1790                         # where it begins, and the part after the corner
m.room(C, CX0, CX2, CORNER - 200, CORNER, ENTRY, ENTRY + 240, [('+y', CX1, CX2, 0)] + ([('-x', CORNER - 200, CORNER, 0)] if WORLD else []))
m.room(C, CX1, CX2, CORNER, -SIDE - 100, ENTRY, ENTRY + 240, sides='-x+x')
if WORLD:                                                   # beside the open end, up to the walls of way_to_the_center in build_world.py
    m.block(C, CX0 - 102, CX0, CORNER - 300, CORNER - 200, ENTRY, ENTRY + 240)
    m.block(C, CX0 - 102, CX0, CORNER, CORNER + 100, ENTRY, ENTRY + 240)
else:
    m.player_start(CX0 + 120, CORNER - 100, ENTRY)
for x in (-2420, -2010):                                    # frames
    m.block(C, x - 12, x + 12, CORNER - 200, CORNER - 188, ENTRY, ENTRY + 240)
    m.block(C, x - 12, x + 12, CORNER - 12, CORNER, ENTRY, ENTRY + 240)
    m.block(C, x - 12, x + 12, CORNER - 188, CORNER - 12, ENTRY + 226, ENTRY + 240)
for y in (-1800, -1400):
    m.block(C, CX1, CX1 + 12, y - 12, y + 12, ENTRY, ENTRY + 240)
    m.block(C, CX2 - 12, CX2, y - 12, y + 12, ENTRY, ENTRY + 240)
    m.block(C, CX1 + 12, CX2 - 12, y - 12, y + 12, ENTRY + 226, ENTRY + 240)
for i in range(3):                                          # cables below the ceiling, all the way into the hall
    m.add(C, 'SM_Cable', CX0 + 10, CORNER - 176 + 15 * i, ENTRY + 234.5, scale=((CX1 + 24 - CX0 - 10) / 1000 + 0.015 * i, 0.8, 0.8))
    m.add(C, 'SM_Cable', CX1 + 24 + 15 * i, CORNER - 176 + 15 * i, ENTRY + 234.5, yaw=90, scale=((-SIDE - 60 - CORNER + 176) / 1000, 0.8, 0.8))
m.lamp('Light_Corridor', -2210, CORNER - 100, ENTRY + 205, 7, 1200, True, 90, strip=140)

# --- Control center ----------------------------------------------------------
# A hall like an amphitheater: rows of desks on four levels, and all of them look out of the window.

R = 'Room'
for x1, x0, z in TIERS:
    m.block(R, x0 if x0 > BACK else BACK - 100, x1, -SIDE - 100, SIDE + 100, -100, z)
m.block(R, BACK - 100, STEP, -SIDE - 100, SIDE + 100, LOW, HIGH + 100)              # ceiling, low part
m.block(R, STEP, -100, -SIDE - 100, SIDE + 100, HIGH, HIGH + 100)
m.block(R, BACK - 100, BACK, -SIDE, SIDE, ENTRY, LOW)                               # back
m.block(R, BACK - 100, -100, SIDE, SIDE + 100, 0, HIGH)                             # sides, the left one with the door
m.block(R, BACK - 100, CX1, -SIDE - 100, -SIDE, 0, HIGH)
m.block(R, CX2, -100, -SIDE - 100, -SIDE, 0, HIGH)
m.block(R, CX1, CX2, -SIDE - 100, -SIDE, ENTRY + 230, HIGH)
# Front: inner plates, then the bays of the window. The middle one reaches the floor
for side in (-1, 1):
    m.block(R, -112, -100, *sorted((side * WINDOW, side * SIDE)), 0, HIGH)
    m.block(R, -40, 0, *sorted((side * 103, side * WINDOW)), 0, SILL)
    m.block(R, -112, -40, *sorted((side * 117, side * WINDOW)), 0, 58)                      # a bench along the window
    m.block(R, -52, 6, *sorted((side * 103, side * WINDOW)), SILL - 6, SILL)                # window board
    for y in (110, 402, 692):
        m.block(R, -36, -10, side * y - 8, side * y + 8, SILL if y > 110 else 0, TOP)       # posts
    m.block(map_lib.CLIP, -30, -14, *sorted((side * 103, side * WINDOW)), SILL, TOP)        # like glass: from the sill one could jump over the railing
m.block(R, -112, -100, -WINDOW, WINDOW, TOP, HIGH)
m.block(R, -32, -14, -WINDOW, WINDOW, 436, 448, collide=False)
for x in range(-1100, -150, 230):                                                           # beams below the high ceiling
    m.block(R, x - 14, x + 14, -SIDE, SIDE, HIGH - 46, HIGH, collide=False)
for y in (-560, 0, 560):
    m.block(R, STEP, -112, y - 22, y + 22, HIGH - 76, HIGH - 46, collide=False)
for x in (-1850, -1600, -1350):
    m.block(R, x - 12, x + 12, -SIDE, SIDE, LOW - 26, LOW, collide=False)
m.block(R, STEP, STEP + 14, -SIDE, SIDE, LOW - 40, LOW + 60, collide=False)
plates = random.Random(64)
for side in (-1, 1):                                                                        # plates and pipes on the side walls
    wall = side * SIDE
    x = -160.0
    while x > BACK + 260:
        w = plates.choice((130, 170, 220))
        floor = next(z for x1, x0, z in TIERS if x0 < x - w <= x1 or x0 == BACK)
        at = floor + 14
        while at < (HIGH if x > STEP + 40 else LOW) - 130:
            h = plates.choice((90, 120, 170, 210))
            top = min(at + h, (HIGH if x - w > STEP else LOW) - 80)
            if top - at > 40 and not (side < 0 and CX1 - 20 < x and x - w < CX2 + 20 and at < ENTRY + 260):
                m.block(R, x - w, x, *sorted((wall, wall - side * plates.uniform(3, 8))), at, top, collide=False)
            at += h + 9
        x -= w + 10
    for i, z in enumerate((HIGH - 120, HIGH - 158)):
        m.add(R, 'SM_Pipe', -120, wall - side * 26, z, yaw=180, pitch=-90, scale=(0.3 - 0.06 * i, 0.3 - 0.06 * i, 1.13))
for y0, y1, z0, z1 in ((-640, -420, 254, 420), (-400, -180, 254, 330), (-400, -180, 340, 480), (-160, 60, 254, 420)):
    m.block(R, BACK, BACK + 5, y0, y1, z0, z1, collide=False)
m.block(R, BACK, BACK + 22, -SIDE, SIDE, LOW - 56, LOW - 42, collide=False)                 # cable tray

# Ways down: in the middle and along both sides. The steps are only seen, the feet go over a slope, which is calmer in VR
RUN = 45
for (x1, _, z), (_, _, low) in zip(TIERS[1:], TIERS):
    for y0, y1 in ((-AISLE, AISLE), (890, SIDE), (-SIDE, -890)):
        for i in range(3):
            m.block(R, x1 + RUN * i, x1 + RUN * (i + 1), y0, y1, low, z - 20 * (i + 1), collide=False)
        long = 4 * RUN - 14
        m.turned(map_lib.CLIP, x1 + long / 2 - 4, (y0 + y1) / 2, z - 40, math.hypot(long, 80) + 6, y1 - y0, 12, 0, -math.degrees(math.atan2(80, long)))
        m.block(R, x1 - 4, x1 + 1.5, y0, y1, z - 5, z + 0.6, collide=False)
        for y in (y0, y1):                                                                  # what the steps end at
            if abs(y) < SIDE:
                m.block(R, x1 - 12, x1 + 3 * RUN + 8, y - 5, y + 5, low, z + 6, collide=False)

# Desks. x of the row, floor. What is on them stays dark until the last lever: only a few screens never went out
ROWS = ((-480, 0), (-820, 0), (-1095, 80), (-1395, 160), (-1695, 240))
ALIVE = {(0, -230, -42): 0, (0, 416, 42): 2, (1, -602, 42): 1, (2, 230, -42): 2, (3, -416, -42): 0, (4, -230, 42): 1}
desks = random.Random(65)
screens = {0: [], 1: [], 2: []}


def screen(kind, x, y, z, yaw, size=1.0):
    """One that comes on with the lever, a bit in front of the dark one."""
    out = 1.3 * size
    screens[kind].append(unreal.Transform(location=[x - out * math.cos(math.radians(yaw)), y - out * math.sin(math.radians(yaw)), z], rotation=unreal.Rotator(yaw=yaw), scale=[1, size, size]))


for r, (x, floor) in enumerate(ROWS):
    for y in (-788, -602, -416, -230, 230, 416, 602, 788):
        turn = desks.uniform(-1.2, 1.2)
        m.add(R, 'SM_Giant_Console', x, y, floor, yaw=turn, collide=True)
        for across in (-42, 42):
            if desks.random() < 0.08 and (r, y, across) not in ALIVE:
                continue                                                                    # somebody needed it elsewhere
            yaw = turn + across * 0.14 + desks.uniform(-3, 3)
            at = x + 50, y + across, floor + 121
            m.add(R, 'SM_Giant_Monitor', *at, yaw=yaw)
            front = at[0] - math.cos(math.radians(yaw)), at[1] - math.sin(math.radians(yaw)), at[2]
            kind = ALIVE.get((r, y, across))
            if kind is None:
                m.add(R, 'SM_Giant_Screen_Dead', *front, yaw=yaw)
                if desks.random() < 0.9:
                    screen(desks.choice((0, 1, 1, 2, 2)), *front, yaw)
            else:
                m.single(f'Screen_{r}_{y}', 'SM_Giant_Screen', *front, yaw, data=(kind,), folder='Room')
        if desks.random() < 0.55:
            side = desks.uniform(-34, 34)
            m.add(R, 'SM_Chair', x - desks.uniform(42, 92), y + side, floor, yaw=desks.uniform(-34, 34), collide=True)
# Large displays: beside the window and high on the side walls
for x, y, z, yaw, size, kind in ((-118, -890, 520, 0, 5.8, 1), (-118, 890, 520, 0, 5.8, 0), (-560, SIDE - 16, 560, 90, 7.0, 2), (-1010, SIDE - 16, 560, 90, 7.0, 1),
                                 (-560, -SIDE + 16, 560, -90, 7.0, 0), (-1010, -SIDE + 16, 560, -90, 7.0, 2)):
    c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    m.add(R, 'SM_Giant_Screen_Dead', x, y, z, yaw=yaw, scale=(1, size, size))
    m.turned(R, x + 7 * c, y + 7 * d, z + 17 * size + 9, 12, 54 * size + 26, 34 * size + 18, yaw, collide=False)
    for k in (-1, 1):
        m.turned(R, x - 1.5 * c - d * k * (27 * size + 6), y - 1.5 * d + c * k * (27 * size + 6), z + 17 * size + 9, 9, 11, 34 * size + 18, yaw, collide=False)
        m.turned(R, x - 1.5 * c, y - 1.5 * d, z + (17 * size + 9 if k > 0 else -17 * size), 9, 54 * size, 9, yaw, collide=False)
    screen(kind, x, y, z, yaw, size)
for y in (150, 245, 340, 440, 535, 640, 735, 830):
    m.add(R, 'SM_Giant_Cabinet', BACK + 58, y, ENTRY, yaw=180 if y != 440 else 175, collide=True)

# Lamps on the ceiling. They were switched off when the last one left
strips = [(x, y) for x in (-330, -790, -1210 + 5) for y in (-620, 0, 620)]
for x, y in strips:
    m.add('Light/Dead', 'SM_LightStrip_Dead', x, y, HIGH - 90, scale=(1.4, 0.8, 0.7))
    for k in (-130, 130):
        m.block(R, x - 2, x + 2, y + k - 2, y + k + 2, HIGH - 82, HIGH - 40, collide=False)

# Somebody worked here, and somebody only looked
m.add(R, 'SM_Cup', -1660, -262, ENTRY + 77.1, yaw=200)
m.add(R, 'SM_Blanket', -80, 560, 58, yaw=80)
m.add(R, 'SM_Cup', -84, 470, 58, yaw=80)
m.add(R, 'SM_Chair', 118, 330, 0, yaw=-7, collide=True)
m.add(R, 'SM_Cup', 122, 372, 0, yaw=40)
m.lamp('Light_Entry', -1890, -600, LOW - 60, 13, 1300, False, 90, strip=120)
m.lamp('Light_Desks', -1300, 900, 430, 13, 1500, False, 0, strip=0)
m.lamp('Light_Wall', -700, -900, 330, 9, 1300, False, 0, strip=0)
m.add('Light', 'SM_LightStrip_Warm', -700, -SIDE + 10, 340, scale=(1, 0.16, 0.6), yaw=90)
m.add('Light', 'SM_LightStrip_Warm', -1300, SIDE - 10, 440, scale=(1, 0.16, 0.6), yaw=90)
if WORLD:                                                   # for whoever came here without one, see AStratumLampPickup::bSpare
    m.lamp_to_take('Lamp_Spare_Center', -1677, -380, ENTRY + 86.2, 200)

# --- Balcony and the wall around it ------------------------------------------

B = 'Balcony'
m.block(B, 0, BALCONY, -705, 705, -40, 0)
for y in (-600, -200, 200, 600):
    m.block(B, 0, 215, y - 14, y + 14, -115, -40)
    m.block(B, 0, 90, y - 12, y + 12, -190, -115)
m.rail(B, BALCONY - 10, -696, BALCONY - 10, 696, 0)
for y in (-696, 696):
    m.rail(B, 0, y, BALCONY - 10, y, 0, post=125)
m.add('Light', 'SM_LightStrip_Warm', 6, 655, 262, scale=(1, 0.16, 0.6))
m.lamp('Light_Balcony', 40, 655, 245, 9, 900, strip=0)

# The last lever, in front of the planet. Its lamps climb the towers left and right, first the near ones, then those behind them.
LEVER_Y = -330
m.block(B, 216, 250, LEVER_Y - 36, LEVER_Y + 36, 0, 128, collide=True)
m.block(B, 208, 216, LEVER_Y - 30, LEVER_Y + 30, 0, 14, collide=False)
m.block(map_lib.CLIP, 216, 262, LEVER_Y - 40, LEVER_Y + 40, 128, 460)               # nobody climbs over the railing here
dead = random.Random(62)         # after all this time some lamps are gone, and nobody hung them up with a ruler
kit.TOWER_BLOCKS.clear()
kit.columns(types.SimpleNamespace(add=lambda *_: None))      # only for the places of the blocks


def on_the_tower(x, y, inwards, z, width):
    """A place on the front of the tower, near the edge of the block that is at this height, or None between two blocks."""
    blocks = [b for b in kit.TOWER_BLOCKS[(x, y)] if abs(b[0][2] - z) < b[1][2] / 2]
    trunk = [b for b in blocks if b[2]]
    if not trunk:
        return None
    (cx, cy, _), (d, w, _), _ = min(trunk, key=lambda b: b[1][1])           # the narrower one where two overlap
    py = cy + inwards * (w / 2 - 0.07 * width * kit.KM)
    front = min(bx - bd / 2 for (bx, by, _), (bd, bw, _), _ in blocks if abs(by - py) < bw / 2)
    return [front, py, z]


effects = []


def effect(target, delay, action=unreal.StratumControlAction.POWER_ON):
    e = unreal.StratumControlEffect()
    for key, value in (('target', target), ('action', action), ('delay', float(delay))):
        e.set_editor_property(key, value)
    effects.append(e)


# 1. The hall behind the player: screens from the window up to the last row, then the lamps on the ceiling
for kind, lamps in screens.items():
    row = m.spawn(unreal.StratumLightRow, f'Row_Screens_{kind}', f'{m.tag}/Light', 0, 0, 0)
    row.set_editor_property('lamp_mesh', m.mesh('SM_Giant_Screen'))
    row.set_editor_property('lamps', sorted(lamps, key=lambda t: -t.translation.x))
    row.get_editor_property('lamp_instances').set_default_custom_primitive_data_float(0, float(kind))
    m.put(row, interval=0.16, thud=False, max_lights=0, power_sound='Power_Up' if kind == 0 else '')
    effect(row, 0.7 + 0.05 * kind)
row = m.spawn(unreal.StratumLightRow, 'Row_Hall', f'{m.tag}/Light', 0, 0, 0)
row.set_editor_property('lamp_mesh', m.mesh('SM_LightStrip'))
row.set_editor_property('lamps', [unreal.Transform(location=[x, y, HIGH - 96], scale=[1, 0.72, 0.5]) for x, y in strips])
m.put(row, interval=0.45, thud=True, max_lights=3, light_intensity=30.0, light_radius=1500.0, light_color=unreal.Color(r=205, g=225, b=255, a=255))
effect(row, 1.6)
# 3. (2 are the towers below) The planet: its lights spread from one place
fader = m.spawn(unreal.StratumFader, 'Fader_Planet', f'{m.tag}/Light', 1500, 300, 100)
effect(fader, 7.5)
for name, mesh, delay, interval, towers in (
        ('Row_Towers_Near', 'SM_Giant_Beacon', 3.0, 0.14, ((2.65, -3.2, 0.95, 1), (2.9, 5.0, 1.15, -1))),
        ('Row_Towers_Far', 'SM_Giant_Beacon_Far', 6.0, 0.10, ((7.6, -5.9, 1.5, 1), (6.4, 7.3, 1.5, -1)))):
    row = m.spawn(unreal.StratumLightRow, name, f'{m.tag}/Light', 200, LEVER_Y, 100)
    row.set_editor_property('lamp_mesh', m.mesh(mesh))
    step = 0.045 * math.hypot(*towers[0][:2])                                       # the same distance for the eye on all towers
    lamps = []
    for k in range(-14, 34):
        x, y, width, inwards = towers[k % 2]
        if dead.random() < 0.3:
            continue
        place, size = on_the_tower(x, y, inwards, step * (k + dead.uniform(-0.45, 0.45)) * kit.KM, width), dead.uniform(0.85, 1.45)
        if place:
            place[0] -= (900 if mesh == 'SM_Giant_Beacon' else 1800) * size          # most of it in front of the wall
            lamps.append(unreal.Transform(location=place, scale=[size, size, size]))
    row.set_editor_property('lamps', lamps)
    m.put(row, interval=interval, thud=False, max_lights=0, power_sound='None')
    effect(row, delay)
# 4. Something answers: a platform with half a town on it comes up out of the depth, close to the balcony, and goes on to where it is needed
cx, cy = kit.CARRIER
m.single('Guides', 'SM_Giant_Guides', cx, cy, 0, folder='Far')
carrier = m.spawn(unreal.StratumMover, 'Carrier', f'{m.tag}/Far', cx, cy, -17000)
body = carrier.get_editor_property('moving_mesh')
body.set_static_mesh(m.mesh('SM_Giant_Carrier'))
map_lib.quiet(body)
m.put(carrier, end_offset=unreal.Vector(0, 0, 40000), speed=1150.0, acceleration=140.0, loop_sound='Weight_Loop', start_sound='Weight_Start', stop_sound='Weight_Stop', sound_radius=26000.0)
slow = unreal.StratumSlowPart()
for key, value in (('from_', 14500.0), ('to', 18300.0), ('speed', 620.0)):          # past the balcony it takes its time
    slow.set_editor_property(key, value)
m.put(carrier, slow_parts=[slow])
effect(carrier, 9.0, unreal.StratumControlAction.MOVE_TO_END)
last_lever = m.spawn(unreal.StratumLever, 'Lever_Towers', f'{m.tag}/Mechanisms', 216, LEVER_Y, 104, 180)
last_lever.get_editor_property('mesh').set_static_mesh(m.mesh('SM_Lever_Base'))
last_lever.get_editor_property('handle').set_static_mesh(m.mesh('SM_Lever_Handle'))
m.put(last_lever, effects=effects)
m.last_lever = last_lever        # the end card in build_world.py waits for it

F = 'Front'
for side in (-1, 1):
    m.block(F, -100, 0, *sorted((side * WINDOW, side * 1000)), -200, 800)
m.block(F, -100, 0, -WINDOW, WINDOW, TOP, 800)
m.block(F, -100, 0, -WINDOW, WINDOW, -200, -100)
for _ in range(46):
    w, h, d = rng.choice((40, 60, 110, 180)), rng.choice((25, 40, 80, 140)), rng.uniform(5, 38)
    y, z = rng.choice((-1, 1)) * rng.uniform(720 + w / 2, 990 - w / 2), rng.uniform(-190 + h / 2, 790 - h / 2)
    m.block(F, 0, d, y - w / 2, y + w / 2, z - h / 2, z + h / 2, collide=False)
for y in range(-3500, 4000, 1000):
    for z in range(-3200, 3000, 1000):
        if abs(y) != 500 or z != -200:
            m.add('Panels', rng.choice(('SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C')), 0, y, z, collide=abs(y) < 2000 and abs(z) < 1500)

# The same kind of balcony 42 m away, with its lamp on. Nobody is there either, and no way leads there.
x1, y0, z0 = kit.NEIGHBOR
N = 'Neighbor'
m.block(N, 300, x1 - 60, y0, y0 + 170, z0 - 24, z0, collide=False)
m.block(N, 320, 900, y0 - 10, y0 + 2, z0 - 24, z0 + 340, collide=False)              # shows the light of its lamp
m.rail(N, 306, y0 + 164, x1 - 66, y0 + 164, z0)
m.rail(N, 306, y0 + 164, 306, y0, z0)
m.rail(N, x1 - 66, y0 + 164, x1 - 66, y0, z0)
m.block(N, 560, 690, y0 - 10, y0 + 6, z0, z0 + 232, collide=False)
m.block(N, 550, 560, y0 - 10, y0 + 16, z0, z0 + 244, collide=False)
m.block(N, 690, 700, y0 - 10, y0 + 16, z0, z0 + 244, collide=False)
m.block(N, 550, 700, y0 - 10, y0 + 16, z0 + 232, z0 + 244, collide=False)
m.add(N, 'SM_Chair', 430, y0 + 95, z0, yaw=60)
m.add('Light', 'SM_LightStrip_Warm', 625, y0 + 8, z0 + 285, yaw=90, scale=(1, 0.3, 0.8))
m.lamp('Light_Neighbor', 625, y0 + 60, z0 + 265, 26, 1500, strip=0)

# --- Outside -----------------------------------------------------------------

px, py, pz = kit.PLANET
m.put(fader, target=m.single('Planet', 'SM_Giant_Planet', px, py, pz, data=(0,), folder='Far'), time=22.0, start_sound='Wake')
for name in ('Lines', 'Columns', 'Wall', 'Hoses', 'Lights'):
    m.single(name, f'SM_Giant_{name}', folder='Far')
turned = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(*kit.AXIS), unreal.Vector(*kit.SIDE_U))
m.drifter('Harvester', 'SM_Giant_Harvester', px, py, pz, rotation=turned)             # stands still, one turn would take years

m.backdrop(20000 * kit.KM, 'M_Giant_Mist')        # behind the planet
# Mist that drifts below. Everything else is in the materials.
m.haze('Below', 3.0 * kit.KM, -0.6 * kit.KM, -2.3 * kit.KM, 2.4 * kit.KM, 3.6 * kit.KM, 0.55 * kit.KM, (0.017, 0.025, 0.035), noise=0.8, size=4.0)

# --- Light, sound, tests -----------------------------------------------------

m.spot('Light_Planet', 4200, -260, 1500, (-800, 0, 60), PLANET_LIGHT, 8200, 24, 17, color=(210, 222, 240))
m.lamp('Light_Corner', CX2 - 100, -1300, ENTRY + 215, 1.6, 900, color=map_lib.COLD, strip=0)       # what falls into the corridor from the hall
if not WORLD:
    m.ambient(AMBIENT)
    m.exposure()
m.reflection('Room', -520, 0, 260, 1700)
m.reflection('Room_Back', -1700, 0, 420, 1100)
m.reflection('Corridor', -2210, CORNER - 100, ENTRY + 130, 900)
m.reflection('Balcony', 160, 0, 190, 1500)

m.sound('Corridor', 'Hum_Loop', -2210, CORNER - 100, ENTRY + 215, 0.25, 1500, 0.96)
m.sound('Desk', 'Hum_Loop', -430, -230, 100, 0.22, 700, 1.22)
m.sound('Window', 'Wind_Open_Loop', 60, 0, 250, 0.45, 1800, 0.86)
m.sound('Cabinets', 'Rumble_Loop', BACK + 40, 480, ENTRY + 60, 0.35, 900, 1.1)

m.zone('Way to the control center' if WORLD else 'Corridor', CX0 - 80, CX2, CORNER - 250, -SIDE - 50, ENTRY - 50, ENTRY + 260)
m.zone('Control center', BACK - 20, 0, -SIDE - 50, SIDE + 50, -50, HIGH)
m.zone('Balcony', 0, BALCONY + 50, -720, 720, -50, 400)

for _name, *_view in (('01_Room', -1890, -300, ENTRY + 165, 12, -6), ('02_Window', -230, 0, 165, 0, 5), ('03_BalconyLeft', 200, -300, 165, -58, -4), ('04_BalconyDown', 215, 250, 165, 22, -38),
                      ('05_HallFromWindow', -160, 200, 165, 176, 8)):
    m.bench(('3' if WORLD else '') + _name, *_view)

if WORLD:
    WORLD['in_giant'](m)
RESULT = m.finish(reflections=not WORLD and '-NoReflections' not in unreal.SystemLibrary.get_command_line())
