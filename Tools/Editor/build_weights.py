"""The hall of counterweights, a part of L_World (run by build_world.py). Units are cm, in the hall's own coordinates.

Its weights once balanced lifts of the structure and still go up and down by themselves. The maglev line has no power. Its lever is high up on the far
side, and the only way there is over the decks of the weights: 8 m up on the first one, then from the second to the third where both stand still for a
moment, 18 m up over the pit. The lever also gives power to a weight that works as a lift, so the way back is short.

  Entrance    x -900 to 400, y -800 to 0, z 0     behind a corridor from the hall below the shaft
  Weight_1    z 0 to 800
  First ledge x -2700 to -1560, z 800, with a pier into the hall
  Weight_2    z 800 to 1800, Weight_3 z 1800 to 2800, always against each other
  Lever       x -2250, y -6000, z 2800            seen from the entrance, the only warm light up there
  Weight_Lift x 0, y -1065, z 2800 to 0
"""
import importlib
import os
import random
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import map_lib
importlib.reload(map_lib)

O = WORLD['weights']                            # where the origin of the hall is in the map
ACT = unreal.StratumControlAction
m = map_lib.Map('L_World', 'Weights', offset=O, far_tag='Far_Weights')
rng = random.Random(4711)

X0, X1, Y0, Y1, Z0, Z1 = -6000, 400, -6000, 0, -6000, 4000
UP, HIGH = 800, 2800                            # floor of the first ledge and of the lever
W1 = (-1230, -400)
W2, W3 = (-2250, -2230), (-2250, -2830)
LIFT = (0, -1065)
PAUSE, SPEED = 4.5, 250.0
H = 'Hall'

# --- Walls ---------------------------------------------------------------------

# Cells of 10 x 10 m without a relief panel, because something is built onto the wall there: side, start along the wall, floor
PLAIN = {('y1', -1000, 0), ('x1', -1000, 0), ('x1', -2000, 2000), ('y0', -3000, 2000), ('y0', -3000, 3000)}
for z in range(Z0, Z1, 1000):
    for u in range(-6000, 0, 1000):
        near = -1000 <= z <= 3000
        for side, x, y, yaw in (('x0', X0, u + 500, 0), ('x1', X1, u + 500, 180), ('y0', u + 500, Y0, 90), ('y1', u + 500, Y1, -90)):
            if (side, u, z) not in PLAIN:
                m.add(f'Walls/{side}', rng.choice(('SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C')), x, y, z, yaw=yaw, collide=near)
    m.block(H, 0, X1 + 100, Y0 - 100, Y0, z, z + 1000)                       # the hall is 64 m wide
    if z != 0:
        m.block(H, 0, X1 + 100, Y1, Y1 + 100, z, z + 1000)
m.block(H, X1, X1 + 100, -1000, 0, 0, 1000)
m.block(H, X1, X1 + 100, -2000, -1000, 2000, 3000)
m.block(H, -3000, -2000, Y0 - 100, Y0, 2000, 4000)
for x0, x1, z0, z1 in ((-1000, -120, 0, 1000), (120, X1 + 100, 0, 1000), (-120, 120, 260, 1000)):     # the door
    m.block(H, x0, x1, Y1, Y1 + 100, z0, z1)
for i in range(4):
    for j in range(4):
        x0, y0 = X0 - 100 + 1650 * i, Y0 - 100 + 1550 * j
        m.block('Hall/Bottom', x0, x0 + 1650, y0, y0 + 1550, Z0 - 100, Z0, collide=True)
        if (i, j) != (2, 1):                                                # light comes in through one hole
            m.block('Hall/Top', x0, x0 + 1650, y0, y0 + 1550, Z1, Z1 + 100 + 40 * ((i * 3 + j) % 4), collide=False)
# Older structure that sticks out of the walls, away from the way of the player
for x, y, z, yaw, kind, s in ((X0, -4300, -4200, 0, 'A', 0.42), (X0, -1500, 700, 0, 'B', 0.36), (-4700, Y0, -900, 90, 'B', 0.40), (-1000, Y0, -5200, 90, 'A', 0.45),
                              (-4400, Y1, -3600, -90, 'A', 0.44), (-4900, Y1, 1500, -90, 'B', 0.3), (X1, -4200, -3900, 180, 'B', 0.40)):
    m.add('Hall/Masses', f'SM_Mega_{kind}', x, y, z, yaw=yaw, scale=(s, s, s))
for x, y in ((X0 + 130, -2800), (X0 + 130, -2500), (-3500, Y0 + 130), (-5600, Y1 - 130), (X1 - 130, -3200)):
    for z in range(Z0, Z1, 1000):
        m.add('Hall/Pipes', 'SM_Pipe', x, y, z)

# --- Corridor from the hall below the shaft ----------------------------------------

C = 'Corridor'
m.block(C, -220, 220, 100, 1180, -100, 0)
m.block(C, -220, 220, 100, 1180, 260, 360)
m.block(C, -220, -120, 100, 1180, 0, 260)
m.block(C, 120, 220, 100, 1180, 0, 260)
for y in (240, 640, 1040):
    for a, b in ((-120, -106), (106, 120)):
        m.block(C, a, b, y - 13, y + 13, 0, 260, collide=False)
    m.block(C, -106, 106, y - 13, y + 13, 244, 260, collide=False)

# --- Ledges --------------------------------------------------------------------

L = 'Ledges'
m.block(L, -900, X1, -800, 100, -120, 0)                                     # entrance
m.block(L, -700, X1, -700, 0, -320, -120, collide=False)
m.block(L, -2700, -1560, -800, 0, UP - 120, UP)                              # first ledge
m.block(L, -2600, -1700, -640, 0, UP - 300, UP - 120, collide=False)
m.block(L, -2400, -2100, -1900, -800, UP - 60, UP)                           # pier
for y in (-1700, -1250):
    m.block(L, -2330, -2170, y - 40, y + 40, UP - 150, UP - 60, collide=False)
m.block(L, -2400, -2100, -4700, -3160, HIGH - 60, HIGH)                      # bridge to the lever
for y in (-3300, -3900, -4500):
    m.block(L, -2330, -2170, y - 40, y + 40, HIGH - 150, HIGH - 60, collide=False)
m.block(L, -3100, -1400, Y0, -4700, HIGH - 140, HIGH)                        # platform of the lever
m.block(L, -2900, -1600, Y0, -4950, HIGH - 420, HIGH - 140, collide=False)
m.block(L, -1400, X1, Y0, -5650, HIGH - 90, HIGH)                            # gallery along two walls
m.block(L, -170, X1, -5650, -1330, HIGH - 90, HIGH)
for x in (-900, -400):
    m.block(L, x - 45, x + 45, Y0, -5700, HIGH - 210, HIGH - 90, collide=False)
for y in range(-5200, -1400, 650):
    m.block(L, -110, X1, y - 45, y + 45, HIGH - 210, HIGH - 90, collide=False)

m.rail(L, -895, -795, -260, -795, 0)
m.rail(L, 260, -795, 395, -795, 0)
m.rail(L, -2695, -795, -2400, -795, UP)
m.rail(L, -2100, -795, -1565, -795, UP)
m.rail(L, -2695, -795, -2695, 0, UP)
m.rail(L, -3095, -4705, -2400, -4705, HIGH)
m.rail(L, -2100, -4705, -1405, -4705, HIGH)
m.rail(L, -3095, -5995, -3095, -4705, HIGH)
m.rail(L, -1405, -5650, -1405, -4705, HIGH)
m.rail(L, -1400, -5655, -170, -5655, HIGH)
m.rail(L, -165, -5650, -165, -3700, HIGH)                                   # then it ends, somebody took it away
m.rail(L, -165, -2300, -165, -1335, HIGH)

# --- Weights -------------------------------------------------------------------

SOUNDS = dict(loop_sound='Weight_Loop', start_sound='Weight_Start', stop_sound='Weight_Stop', sound_radius=4500.0)


def weight(label, mesh, x, y, z, travel, yaw=0.0, **more):
    w = m.spawn(unreal.StratumMover, label, 'Weights/Mechanisms', x, y, z, yaw)
    w.get_editor_property('moving_mesh').set_static_mesh(m.mesh(mesh))
    m.put(w, end_offset=unreal.Vector(0, 0, travel), **SOUNDS, **more)
    return w


def guides(x, y, yaw, columns, lattice=False):
    """Rails on both sides, and what holds them. `yaw` as for the weight. `lattice`: columns that one can look through."""
    turn = unreal.Rotator(yaw=yaw)
    side, along = turn.get_forward_vector(), turn.get_right_vector()
    for k in (1, -1):
        px, py = x + side.x * 330 * k, y + side.y * 330 * k
        for z in range(Z0, Z1, 1000):
            m.add('Weights/Rails', 'SM_Weight_Rail', px, py, z, yaw=yaw + (0 if k > 0 else 180), collide=0 <= z < 3000)
        if k in columns:
            cx, cy = px + side.x * 125 * k, py + side.y * 125 * k
            hx, hy = abs(side.x) * 85 + abs(along.x) * 100, abs(side.y) * 85 + abs(along.y) * 100
            if lattice:
                for end in (-1, 1):
                    ex, ey = cx + along.x * 88 * end, cy + along.y * 88 * end
                    for z in range(Z0, Z1, 2000):
                        m.block('Weights/Columns', ex - 14, ex + 14, ey - 14, ey + 14, z, z + 2000)
                for z in range(-1000, Z1, 250):
                    m.block('Weights/Columns', cx - 9 - abs(along.x) * 70, cx + 9 + abs(along.x) * 70, cy - 9 - abs(along.y) * 70, cy + 9 + abs(along.y) * 70, z, z + 18, collide=False)
                continue
            for z in range(Z0, Z1, 2000):
                m.block('Weights/Columns', cx - hx, cx + hx, cy - hy, cy + hy, z, z + 2000)
                m.block('Weights/Columns', cx - hx - 14, cx + hx + 14, cy - hy - 14, cy + hy + 14, z + 940, z + 1060, collide=False)
    m.add('Weights/Wheels', 'SM_Weight_Wheel', x, y, Z1 - 440, yaw=yaw + 90 if yaw else 0)


guides(*W1, 90, (-1,))
guides(*W2, 0, (1, -1))
guides(*W3, 0, (1, -1))
guides(*LIFT, 0, (-1,), lattice=True)       # nobody wants to ride down behind a wall


def own_lamp(w, name, x, y, z, yaw):
    """Below the beam of a weight. From the entrance they are the way: a chain of lights that slowly go up and down."""
    lamp = m.lamp(f'On_{name}', x, y, z + 285, 13, 900, strip=0)
    strip = m.single(f'On_{name}_Strip', 'SM_LightStrip_Warm', x, y, z + 320, yaw=yaw + 90, scale=(1, 0.45, 0.7), folder='Weights')
    strip.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    parts = [lamp, strip]
    # A thin line of light along both open edges of the deck, and a short one below: where to land, and how far the weight still is
    out = unreal.Rotator(yaw=yaw).get_right_vector()
    for i, (side, dz, size) in enumerate(((1, -9, (0.5, 1.15, 0.25)), (-1, -9, (0.5, 1.15, 0.25)), (1, -1120, (0.5, 0.4, 0.3)), (-1, -1120, (0.5, 0.4, 0.3)))):
        edge = m.single(f'On_{name}_Edge_{i}', 'SM_LightStrip_Warm', x + out.x * 252 * side, y + out.y * 252 * side, z + dz, yaw=yaw + 90, scale=size, folder='Weights')
        edge.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        parts.append(edge)
    for a in parts:
        a.root_component.attach_to(w.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)


w1 = weight('Weight_1', 'SM_Weight_A', *W1, 0, UP, 90, cycle_pause=PAUSE, speed=SPEED, cycle_shift=0.0)
w2 = weight('Weight_2', 'SM_Weight_B', *W2, UP, 1000, cycle_pause=PAUSE, speed=SPEED, cycle_shift=0.0)
w3 = weight('Weight_3', 'SM_Weight_A', *W3, UP + 1000, 1000, cycle_pause=PAUSE, speed=SPEED, cycle_shift=0.5)
lift = weight('Weight_Lift', 'SM_Weight_B', *LIFT, HIGH, -HIGH, speed=300.0, powered=False)
for w, name, at, z, yaw in ((w1, 'Weight_1', W1, 0, 90), (w2, 'Weight_2', W2, UP, 0), (w3, 'Weight_3', W3, UP + 1000, 0)):
    own_lamp(w, name, *at, z, yaw)

for i, (x, y, z, travel, speed, phase) in enumerate((
        (-3900, -1250, -2600, 3900, 190, 0.1), (-3900, -2700, 1500, -4200, 170, 0.45), (-3900, -4150, -3000, 4600, 210, 0.8), (-5250, -2000, 2300, -4400, 150, 0.3),
        (-5250, -3400, -1800, 3600, 180, 0.62), (-5250, -4850, 1900, -3900, 160, 0.05), (-760, -3700, -300, -3000, 175, 0.55))):
    m.drifter(f'Weight_Far_{i}', 'SM_Weight_Far', x, y, z, yaw=90 if i % 2 or i == 6 else 0, travel=(0, 0, travel), speed=speed, phase=phase)
for x in (-3230, -4580, -5930):                                             # columns between them
    for y in (-1950, -3400):
        for z in range(Z0, Z1, 2000):
            m.block('Weights/Columns_Far', x - 70, x + 70, y - 90, y + 90, z, z + 2000, collide=False)
for x0, x1, y, z in ((-5900, -3120, -1950, -900), (-5900, -3120, -3400, 2950), (-5900, -3120, -1950, 3300), (-5900, -3120, -3400, -2700)):
    m.block('Weights/Beams', x0, x1, y - 60, y + 60, z, z + 130, collide=False)

# --- Mechanisms ------------------------------------------------------------------


def effect(target, action, delay):
    e = unreal.StratumControlEffect()
    for key, value in (('target', target), ('action', action), ('delay', delay)):
        e.set_editor_property(key, value)
    return e


def button(label, action, x, y, z, yaw, attach=None):
    b = m.spawn(unreal.StratumControl, label, 'Weights/Mechanisms', x, y, z, yaw)
    b.get_editor_property('mesh').set_static_mesh(m.mesh('SM_Button'))
    m.put(b, target=lift, action=action)
    if attach:
        b.root_component.attach_to(attach.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)


def light_row(label, lamps, **more):
    """Dark until something gives it power. lamps: (x, y, z, yaw)"""
    x0, y0, z0 = lamps[0][:3]
    r = m.spawn(unreal.StratumLightRow, label, 'Weights/Light', x0, y0, z0)
    r.set_editor_property('lamp_mesh', m.mesh('SM_LightStrip_Warm'))
    r.set_editor_property('lamps', [unreal.Transform(location=[x - x0, y - y0, z - z0], rotation=unreal.Rotator(yaw=yaw), scale=[1, 0.4, 0.7]) for x, y, z, yaw in lamps])
    for x, y, z, yaw in lamps:
        m.add('Light/Dead', 'SM_LightStrip_Dead', x, y, z, yaw=yaw, scale=(0.9, 0.41, 0.63))
    m.put(r, **more)
    return r


button('Button_Weight_Inside', ACT.TOGGLE, LIFT[0] + 222, LIFT[1], HIGH + 125, 180, lift)
button('Button_Weight_Top', ACT.MOVE_TO_START, X1, -1500, HIGH + 125, 180)
button('Button_Weight_Bottom', ACT.MOVE_TO_END, X1, -640, 125, 180)
row = light_row('Row_Weights', [(-2880, Y0 + 14, HIGH + 330, 90), (-1500, Y0 + 14, HIGH + 330, 90), (-750, Y0 + 14, HIGH + 330, 90), (0, Y0 + 14, HIGH + 330, 90)]
                + [(X1 - 130, y, HIGH + 330, 0) for y in (-5200, -4400, -3600, -2800, -2000, -1300)] + [(200, -14, 300, 90), (-700, -14, 300, 90)],
                interval=0.55, thud=True, max_lights=5, light_intensity=14.0, light_radius=1500.0, power_sound='Power_Up')
way = light_row('Row_Way', [(0, 440, 236, 90), (0, 860, 236, 90)], interval=0.5, thud=True, max_lights=1, light_intensity=5.0, light_radius=900.0)
# One on the weight that is the lift, dark like the others until there is power
here = LIFT[0], LIFT[1], HIGH + 320
on_lift = m.spawn(unreal.StratumLightRow, 'Row_Lift', 'Weights/Light', *here)
on_lift.set_editor_property('lamp_mesh', m.mesh('SM_LightStrip_Warm'))
on_lift.set_editor_property('lamps', [unreal.Transform(rotation=unreal.Rotator(yaw=90), scale=[1, 0.45, 0.7])])
m.put(on_lift, max_lights=1, light_intensity=9.0, light_radius=1100.0, thud=True)
fixture = m.single('Row_Lift_Dead', 'SM_LightStrip_Dead', *here, yaw=90, scale=(0.9, 0.46, 0.63), folder='Weights')
for a in (on_lift, fixture):
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.root_component.attach_to(lift.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
train, row_power = (next(a for a in m.actors.get_all_level_actors() if a.get_actor_label() == name) for name in ('Maglev', 'Row_Power'))     # every part loads the map again, so they can't be handed over
lever = m.spawn(unreal.StratumLever, 'Lever_Line', 'Weights/Mechanisms', -2250, Y0 + 12, HIGH + 125, 90)
lever.get_editor_property('mesh').set_static_mesh(m.mesh('SM_Lever_Base'))
lever.get_editor_property('handle').set_static_mesh(m.mesh('SM_Lever_Handle'))
m.put(lever, effects=[effect(row, ACT.POWER_ON, 0.4), effect(lift, ACT.POWER_ON, 1.0), effect(on_lift, ACT.POWER_ON, 2.2), effect(train, ACT.POWER_ON, 3.0), effect(way, ACT.POWER_ON, 7.0), effect(row_power, ACT.POWER_ON, 8.0)])

# Hoses from the lever to the line: they show where the power goes, and before that where it has to come from
for i in range(3):
    o = 22 * i
    m.block('Hoses', -2279 + o, -2265 + o, Y0, Y0 + 14, HIGH + 210, HIGH + 372 + o, collide=False)
    m.block('Hoses', -2279 + o, X1, Y0, Y0 + 14, HIGH + 372 + o, HIGH + 386 + o, collide=False)
    m.block('Hoses', X1 - 14, X1, Y0 + 14, -14, HIGH + 372 + o, HIGH + 386 + o, collide=False)
    m.block('Hoses', X1 - 14 - o, X1 - o, -14, 0, 290 + o, HIGH + 386 + o, collide=False)
    m.block('Hoses', -90 + o, X1 - 14 - o, -14, 0, 290 + o, 304 + o, collide=False)
    m.add('Hoses', 'SM_Cable', -84 + o, 100, 236, yaw=90, scale=(1.08, 2.2, 2.2))

# --- Light and mist ----------------------------------------------------------------

m.lamp('Entrance', -560, -110, 330, 26, 1700, glow=0, yaw=90)
m.lamp('Corridor', 0, 640, 215, 5, 900, strip=140, yaw=90)
m.lamp('Ledge', -2200, -60, UP + 330, 22, 1500, yaw=90)
m.lamp('Pier', -2375, -1700, UP + 230, 16, 1300, post=UP and 230)
m.lamp('Bridge', -2375, -3350, HIGH + 230, 16, 1300, post=230)
m.lamp('Lever', -2250, Y0 + 170, HIGH + 260, 32, 2600, glow=300, strip=0)
m.add('Lever', 'SM_Weight_Plate', -2250, Y0, HIGH + 20)                      # dark, so the handle can be seen from the bridge
for x in (-2420, -2080):                                                    # upright on both sides of the lever: a gate of light, visible from below
    m.add('Light', 'SM_LightStrip_Warm', x, Y0 + 7, HIGH + 200, roll=90, scale=(1.6, 0.7, 0.55))
# Lines of light where the way goes over an edge: end of the pier, start of the bridge, first ledge, and the front of the platform with the lever
for x, y, z, yaw, wide in ((-2250, -1903, UP - 14, 90, 0.7), (-2250, -3157, HIGH - 14, 90, 0.7), (-1557, -400, UP - 14, 0, 1.2), (-2760, -4697, HIGH - 30, 90, 1.4), (-1740, -4697, HIGH - 30, 90, 1.4)):
    m.add('Light', 'SM_LightStrip_Warm', x, y, z, yaw=yaw, scale=(0.5, wide, 0.25))
m.spot('Above', -2000, -3700, Z1 + 60, (-2700 + O[0], -2300 + O[1], Z0 + O[2]), 2600, 13000, 34, 10, True)
m.haze('Shaft_Light', -2200, -3300, 1500, 1500, 1500, 3300, (0.020, 0.030, 0.043), top=0.8, noise=0.4)
m.haze('Pit', -3000, -3000, -5000, 5200, 5200, 2600, (0.040, 0.060, 0.086), noise=0.5, size=5.0)
m.haze('Goal', -2250, -5300, HIGH + 150, 2300, 900, 1100, (0.034, 0.046, 0.060), noise=0.4)      # the bridge and whoever stands on it are black in front of it
m.haze('Behind', -5600, -3200, -800, 1500, 4200, 3600, (0.030, 0.045, 0.064), noise=0.4)
for x, y, z, yaw in ((-2620, -2130, -1500, 0), (-1880, -2930, -3000, 0), (-1880, -2130, 600, 0), (-3160, -1950, 1900, 0), (-4510, -3400, 300, 0), (-3160, -3400, -2200, 0),
                     (-5860, -1950, -700, 0), (-4510, -1950, 2600, 0)):
    m.add('Light', 'SM_LightStrip', x, y, z, yaw=yaw, scale=(0.8, 0.22, 0.8))

# --- Traces, sound, tests ----------------------------------------------------------

m.add('People', 'SM_Chair', -1720, -5000, HIGH, yaw=100)                     # looks over the hall
m.add('People', 'SM_Cup', -1660, -5060, HIGH, yaw=30)
m.add('People', 'SM_Bucket', 330, -90, 0, yaw=15)
m.add('People', 'SM_Rope', -2960, -5880, HIGH, yaw=40)
m.sound('Hall', 'Cavern_Loop', -2400, -3000, 600, 0.8, 7000)
m.sound('Lever', 'Hum_Loop', -2250, Y0 + 100, HIGH + 250, 0.25, 1500, 0.8)
m.reflection('Entrance', -300, -400, 200, 1500)
m.reflection('Lever', -2250, -5300, HIGH + 200, 1800)
m.reflection('Middle', -2250, -2500, 1500, 3500)
zone = m.zone('Hall of the weights', X0 - 200, 1400, Y0 - 200, 2200, Z0 - 200, 6000)
area = m.spawn(unreal.StratumLoadArea, 'LoadArea_Weights', 'Weights/Mechanisms', -2000, -2000, 0)
m.put(area, radius=20000.0, far_tag='Far_Weights', zone=zone)
m.bench('201_Entrance', -500, -500, 165, -140, 8)
m.bench('202_Pier', -2250, -1700, UP + 165, -90, 12)
m.bench('203_Lever', -2250, -5000, HIGH + 165, 70, -12)
m.bench('204_Gallery', 0, -4500, HIGH + 165, 140, -20)

ROUTE = []


def go(command, *values):
    """The first two values of every pair are a place, a third one is the floor."""
    if command == 'jump':
        x0, y0, x1, y1, z = values
        values = (x0 + O[0], y0 + O[1], x1 + O[0], y1 + O[1], z + O[2])
    elif command in ('walk', 'part'):
        values = [v + O[k] for k, v in enumerate(values)]
    ROUTE.append(' '.join([command, *(v if isinstance(v, str) else f'{v:.10g}' for v in values)]))


go('part', 0, 1500, 0)
go('walk', 0, 900, 0)
go('walk', -300, -300, 0)
go('shot', '63_WeightHall', -135, 8)
go('shot', '63b_Goal', -109, 23)
go('walk', -860, -400, 0)
go('shot', '64_FirstWeight', 180, 10)
go('arrive', 'Weight_1', 0)
go('jump', -860, -400, -1130, -400, 0)
go('walk', -1390, -400)
go('shot', '65_OnTheWeight', -120, 0)
go('walk', -1435, -400)       # looks ahead again before the jump
go('arrive', 'Weight_1', 1)
go('jump', -1435, -400, -1710, -400, UP)
go('walk', -2250, -700, UP)
go('walk', -2250, -1855, UP)
go('shot', '66_Pier', -90, 12)
go('arrive', 'Weight_2', 0)
go('jump', -2250, -1855, -2250, -2130, UP)
go('walk', -2250, -2435)
go('shot', '67_Between', -90, 25)
go('arrive', 'Weight_2', 1)
go('jump', -2250, -2435, -2250, -2730, UP + 1000)
go('walk', -2250, -2990)
go('shot', '68_Down', -150, -45)
go('walk', -2250, -3035)
go('arrive', 'Weight_3', 1)
go('jump', -2250, -3035, -2250, -3310, HIGH)
go('walk', -2250, -4900, HIGH)
go('shot', '69_Lever', -90, 5)
go('walk', -2250, -5880, HIGH)
go('use', 'Lever_Line')
go('sleep', 5)
go('walk', -2000, -5000, HIGH)
go('shot', '69b_Power', 45, -12)
go('walk', -1500, -5820, HIGH)
go('walk', 100, -5800, HIGH)
go('walk', 100, -4400, HIGH)
go('shot', '69c_Gallery', 140, -22)
go('walk', 0, -1500, HIGH)
go('walk', 0, -1065, HIGH)
go('use', 'Button_Weight_Inside')
go('ride', 'Weight_Lift', 0.5, '69d_WeightLift', 170, 0)
go('wait', 'Weight_Lift', 1)
go('walk', 0, -500, 0)
go('walk', 0, 900, 0)
go('walk', 0, 1600, 0)
WORLD['weights_route'] = ROUTE
RESULT = m.finish()
