"""Builds /Game/Stratum/Maps/L_GiantRoom: one view into a room so large that a planet hangs in its middle. Units are cm. Safe to run again.
Run build_kit_giant.py first (once, it takes about a minute), then this.

The player starts in a short dark corridor, turns a corner and enters an abandoned control center from the side. The window is on the
left then, and the planet comes into view only while turning towards it. Its middle opens onto a balcony with a railing.
+X points out of the window, the floor is at z = 0, the wall of the giant room at x = 0. What is outside is described in build_kit_giant.py.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import build_kit_giant as kit
import map_lib
importlib.reload(map_lib)       # an open editor would keep the old versions
importlib.reload(kit)

# --- Numbers to tune ---------------------------------------------------------

PLANET_LIGHT = 240.0            # candela of the light that falls in through the window
AMBIENT = 0.05                  # light without a direction. L_Demo has 0.08
LOW, HIGH = 270, 460            # ceiling at the back and at the window
STEP = -480                     # where it gets higher
SILL = 95                       # height of the wall below the window. The window above it is closed by an invisible pane
BALCONY = 262                   # how far it sticks out
CORNER = -2000                  # y of the corner in the corridor
POD_SPEED = 600.0               # of the lifts on the tethers, 6 m/s. From here it takes them many minutes

m = map_lib.Map('L_GiantRoom', 'Giant')
rng = random.Random(61)

# --- Corridor ----------------------------------------------------------------

C = 'Corridor'
m.room(C, -1900, -670, CORNER - 200, CORNER, 0, 240, [('+y', -870, -670, 0)])
m.room(C, -870, -670, CORNER, -800, 0, 240, sides='-x+x')
m.player_start(-1780, CORNER - 100, 0)
for x in (-1600, -1000):                                    # frames
    m.block(C, x - 12, x + 12, CORNER - 200, CORNER - 188, 0, 240)
    m.block(C, x - 12, x + 12, CORNER - 12, CORNER, 0, 240)
    m.block(C, x - 12, x + 12, CORNER - 188, CORNER - 12, 226, 240)
for y in (-1700, -1250):
    m.block(C, -870, -858, y - 12, y + 12, 0, 240)
    m.block(C, -682, -670, y - 12, y + 12, 0, 240)
    m.block(C, -858, -682, y - 12, y + 12, 226, 240)
for i in range(3):                                          # cables below the ceiling, all the way into the room
    m.add(C, 'SM_Cable', -1890, CORNER - 176 + 15 * i, 234.5, scale=(1.18, 0.8, 0.8))
    m.add(C, 'SM_Cable', -846 + 15 * i, CORNER - 176 + 15 * i, 234.5, yaw=90, scale=(-(CORNER - 176 + 750) / 1000, 0.8, 0.8))
m.lamp('Light_Corridor', -1300, CORNER - 100, 205, 7, 1200, True, 90, strip=140)

# --- Control center ----------------------------------------------------------

R = 'Room'
m.block(R, -1000, 0, -800, 800, -100, 0)                                            # floor
m.block(R, -1000, STEP, -800, 800, LOW, HIGH + 100)                                 # ceiling, low part
m.block(R, STEP, 0, -800, 800, HIGH, HIGH + 100)
m.block(R, -1000, -900, -800, 800, 0, LOW)                                          # back
m.block(R, -900, 0, 700, 800, 0, HIGH)                                              # right side
m.block(R, -900, -870, -800, -700, 0, HIGH)                                         # left side with the door
m.block(R, -670, 0, -800, -700, 0, HIGH)
m.block(R, -870, -670, -800, -700, 230, HIGH)
# Front: three bays without glass, the middle one reaches the floor
m.block(R, -45, 0, -700, 700, HIGH - 30, HIGH)
for side in (-1, 1):
    m.block(R, -60, 0, *sorted((side * 620, side * 700)), 0, HIGH - 30)
    m.block(R, -34, 0, *sorted((side * 103, side * 620)), 0, SILL)
    m.block(R, -46, 6, *sorted((side * 103, side * 620)), SILL - 6, SILL)           # window board
    m.block(R, -30, -14, *sorted((side * 103, side * 117)), SILL, HIGH - 30)        # posts
    m.block(R, -30, -14, *sorted((side * 372, side * 382)), SILL, HIGH - 30)
    m.turned(R, -22, side * 361, 111, 510, 5, 5, 90, collide=False)
    m.block(map_lib.CLIP, -30, -14, *sorted((side * 103, side * 620)), SILL, HIGH - 30)       # like glass: from the sill one could jump over the railing
# Ribs below the high ceiling, plates on the walls
for y in (-450, -150, 150, 450):
    m.block(R, STEP, -45, y - 9, y + 9, HIGH - 24, HIGH, collide=False)
for side in (-1, 1):
    for x0, x1, z0, z1, d in ((-640, -470, 12, 120, 5), (-640, -470, 128, 250, 4), (-455, -250, 12, 210, 6), (-235, -75, 12, 120, 4), (-235, -75, 130, 330, 5), (-455, -250, 222, 400, 4)):
        wall = side * 700
        m.block(R, x0, x1, *sorted((wall, wall - side * d)), z0, z1, collide=False)
for y0, y1, z0, z1 in ((-640, -420, 14, 180), (-400, -180, 14, 90), (-400, -180, 100, 240), (-160, 60, 14, 180), (80, 180, 14, 240)):
    m.block(R, -900, -895, y0, y1, z0, z1, collide=False)
m.block(R, -900, -878, -700, 700, LOW - 26, LOW - 12, collide=False)                 # cable tray
for y in (-430, 60, 480):
    m.add('Light/Dead', 'SM_LightStrip_Dead', -690, y, LOW - 8, scale=(1.4, 0.4, 0.6))

# Desks left and right of the way out. Their panels face the player who looks out of the window.
for i, (x, y, yaw, screens) in enumerate((
        (-430, -330, 6, ((-52, 0), (12, None), (62, 1))), (-440, -535, -10, ((0, None),)),
        (-425, 330, -5, ((-50, None), (30, 2))), (-445, 540, 12, ((-10, None),)))):
    m.add(R, 'SM_Giant_Console', x, y, 0, yaw=yaw, collide=True)
    c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for n, (across, kind) in enumerate(screens):
        turn = yaw + (across * 0.16 if len(screens) > 1 else 4)
        at = (x + 50 * c - across * d, y + 50 * d + across * c, 121)
        m.add(R, 'SM_Giant_Monitor', *at, yaw=turn)
        front = (at[0] - math.cos(math.radians(turn)), at[1] - math.sin(math.radians(turn)), at[2])
        m.single(f'Screen_{i}_{n}', 'SM_Giant_Screen_Dead' if kind is None else 'SM_Giant_Screen', *front, turn, data=() if kind is None else (kind,), folder='Room')
for y in (250, 345, 440, 570):
    m.add(R, 'SM_Giant_Cabinet', -842, y, 0, yaw=180 if y < 500 else 174, collide=True)

# Somebody worked here, and somebody only looked
m.add(R, 'SM_Chair', -505, -300, 0, yaw=24, collide=True)
m.add(R, 'SM_Cup', -402, -262, 77.1, yaw=200)
m.add(R, 'SM_Chair', 118, 330, 0, yaw=-7, collide=True)
m.add(R, 'SM_Cup', 122, 372, 0, yaw=40)
m.add(R, 'SM_Lamp', -407, 262, 86.2, yaw=-62)                                       # still burns
m.single('Lamp_Glass', 'SM_Lamp_Glass', -407, 262, 86.2, yaw=-62, data=(0.55,), folder='Room')
m.lamp('Light_Desk', -390, 232, 104, 3.2, 520, strip=0)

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

F = 'Front'
for side in (-1, 1):
    m.block(F, -100, 0, *sorted((side * 800, side * 1000)), -200, 800)
m.block(F, -100, 0, -800, 800, HIGH + 100, 800)
m.block(F, -100, 0, -800, 800, -200, -100)
for _ in range(46):
    w, h, d = rng.choice((40, 60, 110, 180)), rng.choice((25, 40, 80, 140)), rng.uniform(5, 38)
    y = rng.choice((-1, 1)) * rng.uniform(720 + w / 2, 990 - w / 2) if rng.random() < 0.6 else rng.uniform(-700, 700)
    low, high = (-190, 790) if abs(y) > 720 else (HIGH + 8, 790)
    z = rng.uniform(low + h / 2, high - h / 2)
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
m.single('Planet', 'SM_Giant_Planet', px, py, pz, folder='Far')
for name in ('Lines', 'Columns', 'Wall', 'Hoses', 'Lights'):
    m.single(name, f'SM_Giant_{name}', folder='Far')
turned = unreal.MathLibrary.make_rot_from_zx(unreal.Vector(*kit.AXIS), unreal.Vector(*kit.SIDE_U))
for name in ('Harvester', 'Harvester_Lights'):
    m.drifter(name, f'SM_Giant_{name}', px, py, pz, turn=kit.HARVEST_TURN, rotation=turned)
tethers = kit.tethers(kit.Heights())
for i, (line, phase) in enumerate(((6, 0.32), (7, 1.55), (8, 0.24), (8, 1.2), (9, 0.18), (9, 1.7), (0, 0.12), (3, 1.85))):
    a, b = tethers[line][:2]
    m.drifter(f'Pod_{i}', 'SM_Giant_Pod', *a, travel=(math.dist(a, b), 0, 0), speed=POD_SPEED, phase=phase,
              rotation=unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*a), unreal.Vector(*b)))

m.backdrop(20 * kit.KM, 'M_Giant_Mist')
# Mist that drifts below. Everything else is in the materials.
m.haze('Below', 3.0 * kit.KM, -0.6 * kit.KM, -2.3 * kit.KM, 2.4 * kit.KM, 3.6 * kit.KM, 0.55 * kit.KM, (0.017, 0.025, 0.035), noise=0.8, size=4.0)

# --- Light, sound, tests -----------------------------------------------------

m.spot('Light_Planet', 2300, -150, 900, (-450, 0, 130), PLANET_LIGHT, 5200, 33, 24, color=(210, 222, 240))
m.lamp('Light_Corner', -770, -1080, 215, 1.6, 900, color=map_lib.COLD, strip=0)       # what falls into the corridor from the window
m.ambient(AMBIENT)
m.exposure()
m.reflection('Room', -420, 0, 190, 1100)
m.reflection('Corridor', -1200, CORNER - 100, 130, 900)
m.reflection('Balcony', 160, 0, 190, 1500)

m.sound('Corridor', 'Hum_Loop', -1300, CORNER - 100, 215, 0.25, 1500, 0.96)
m.sound('Desk', 'Hum_Loop', -400, -330, 100, 0.22, 500, 1.22)
m.sound('Window', 'Wind_Open_Loop', 60, 0, 250, 0.45, 1500, 0.86)
m.sound('Cabinets', 'Rumble_Loop', -860, 380, 60, 0.35, 700, 1.1)

m.zone('Corridor', -1950, -670, CORNER - 250, -750, -50, 260)
m.zone('Control center', -920, 0, -750, 750, -50, HIGH)
m.zone('Balcony', 0, BALCONY + 50, -720, 720, -50, 400)

m.bench('01_Room', -770, -480, 165, 32, 2)
m.bench('02_Window', -230, 0, 165, 0, 5)
m.bench('03_BalconyLeft', 200, -300, 165, -58, -4)
m.bench('04_BalconyDown', 215, 250, 165, 22, -38)

RESULT = m.finish(reflections='-NoReflections' not in unreal.SystemLibrary.get_command_line())
