"""Sound, particles, traces of people and reflections of L_Demo. Runs inside build_demo.py and uses its helpers and names."""

# --- Sound --------------------------------------------------------------------


def sound(label, name, x, y, z, volume, radius, pitch=1.0, behind=None, **more):
    a = spawn(unreal.StratumAmbientSound, f'Sound_{label}', 'Demo/Sound', x, y, z)
    put(a, sound_name=name, volume=float(volume), radius=float(radius), pitch=float(pitch), **more)
    a.set_editor_property('door', behind)
    return a


# The first door: the wind behind it can be heard before it opens, and grows with the gap
sound('Wind_Start', 'Wind_Loop', -9970, 500, START + 60, 0.9, 1700, behind=door, closed_volume=0.10)
sound('Wind_Exit', 'Wind_Loop', 9970, COLUMNS['exit'], GALLERY + 60, 0.8, 1400, 0.94, behind=exit_door, closed_volume=0.08)
sound('Wind_Shortcut', 'Wind_Loop', -9970, COLUMNS['shortcut'], START + 60, 0.7, 1200, 1.05, behind=shortcut, closed_volume=0.10)
for label, x, y, z in [('Corridor', -11500, 500, START + 225), ('Station', 10600, 5500, GALLERY + 350), ('Shortcut', -10500, 4600, START + 340),
                       ('Dock', -10250, 6250, DOCK + 310), ('Lobby', 7500, -8300, LOBBY + 300), ('Tight', 9700, -500, -2805),
                       ('Gallery', 1650, 1050, GALLERY + 330), ('Edge', 11400, -6100, TOP + 330)]:
    sound(f'Hum_{label}', 'Hum_Loop', x, y, z, 0.35, 800, 0.96 + 0.02 * (len(label) % 5))
# The slits of the lift shaft: wind from the other side before anything can be seen
# The very first corridor: only this lamp, faint and from around the corner. Complete silence would sound like an error.
sound('Hum_Start', 'Hum_Loop', -11700, 500, START + 225, 0.22, 3400, 0.98)
sound('Wind_Slits', 'Wind_Open_Loop', 10050, LIFT_Y, 8000, 0.8, 1800, 1.1)

# In the closed part of the shaft the lift must not drown the silence
for ride in (lift, gondola):
    put(ride, loop_volume=0.4)

# --- Particles ----------------------------------------------------------------


def particles(label, name, x, y, z, yaw=0.0, scale=(1, 1, 1), wind=(0, 0, 0), bright=0.0):
    if not mesh(name):
        return
    a = spawn(unreal.StaticMeshActor, f'Effect_{label}', 'Demo/Effects', x, y, z, yaw, scale=scale)
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(mesh(name))
    quiet(c)
    for i, value in enumerate((*wind, bright)):
        c.set_default_custom_primitive_data_float(i, float(value))


for label, x, y, z, wind in [('Corridor', -11500, 500, START + 130, (4, 0, 0)), ('Door', -9700, 900, START + 300, (18, 25, -4)),
                             ('Ring', -950, 1350, RING + 230, (30, 12, 0)), ('Gallery', 1500, 1200, GALLERY + 230, (25, 15, 5)),
                             ('Station', 10500, 5400, GALLERY + 200, (0, 4, 0)), ('Lobby', 7800, -8000, LOBBY + 230, (-20, 10, 0)),
                             ('Edge', 11200, -6400, TOP + 230, (60, 20, 0)), ('Shortcut', -10550, 4600, START + 200, (0, 5, 0))]:
    particles(f'Dust_{label}', 'SM_Dust', x, y, z, wind=wind)
for i, (x, y, z) in enumerate([(-6500, 5900, 2500), (-1750, 1750, 1500), (3300, 1300, 3000), (6900, 5100, 2500), (9250, 1700, 1500), (4300, -3000, -500)]):
    particles(f'Drops_{i}', 'SM_Drops', x, y, z)
for i, (x, y, z) in enumerate([(-9930, 5650, START - 45), (9930, -2620, -3495), (9930, 1250, -2495)]):
    particles(f'Steam_{i}', 'SM_Steam', x, y, z, wind=(20 if x < 0 else -20, 10, 0))
    sound(f'Steam_{i}', 'Wind_Loop', x, y, z + 60, 0.35, 700, 2.0)
particles('Sparks_Station', 'SM_Sparks', 10985, 4500, GALLERY + 330, yaw=180)
particles('Sparks_Jumps', 'SM_Sparks', *on_jumps(2240, 120), GALLERY - 40, yaw=J_YAW)

# --- Traces of people ---------------------------------------------------------

P = 'Route/People'
# The nook next to the start: somebody lived here for a while
add(P, 'SM_Chair', -9640, -2180, START, yaw=12, collide=True)
add(P, 'SM_Blanket', -9900, -2280, START, yaw=88)
add(P, 'SM_Cup', -9610, -2100, START, yaw=40)
add(P, 'SM_Bucket', -9900, -2050, START, yaw=140)
# Somebody tried the jumping part before, with a rope
for along, height in ((3350, -42), (4000, -52)):      # a bar across below the way, the rope hangs from its end
    turned(P, *on_jumps(along), GALLERY + height, 150 if along < 3800 else 470, 7, 7, J_YAW + 90, collide=False)
    add(P, 'SM_Rope', *on_jumps(along, -62 if along < 3800 else -222), GALLERY + height - 3.5, yaw=J_YAW)
add(P, 'SM_Bucket', 1080, 1630, GALLERY, yaw=60)
# The one who worked here sat facing the lever, not the view
add(P, 'SM_Chair', 10790, 4270, GALLERY, yaw=64, collide=True)
block(P, 10912, 10994, 4210, 4470, GALLERY + 84, GALLERY + 91)               # a bench at the wall
for y in (4220, 4440):
    block(P, 10920, 10994, y, y + 18, GALLERY, GALLERY + 84)
block(P, 10978, 10994, 4238, 4440, GALLERY + 30, GALLERY + 84, collide=False)
add(P, 'SM_Cup', 10960, 4290, GALLERY + 91, yaw=10)
# Their lamp still burns on it, as high as a hand, also for someone who plays sitting. It can be seen from the entrance, and the way out leads past it
if cls('StratumLampPickup'):
    lamp_found = spawn(unreal.StratumLampPickup, 'Lamp_Found', 'Demo/Mechanisms', 10944, 4392, GALLERY + 100.2, 128)
    lamp_found.get_editor_property('mesh').set_static_mesh(mesh('SM_Lamp'))
    lamp_found.get_editor_property('glass').set_static_mesh(mesh('SM_Lamp_Glass'))
# And at the edge somebody sat down to look
add(P, 'SM_Chair', 13750, -3330, TOP, yaw=8, collide=True)
add(P, 'SM_Cup', 13780, -3260, TOP, yaw=0)
add(P, 'SM_Blanket', -11120, 4900, START, yaw=90)
add(P, 'SM_Bucket', -11100, 4120, START, yaw=20)

# --- Reflections --------------------------------------------------------------
# Metal and damp concrete show these pictures of their surroundings. The smallest one around a point wins.


def reflection(label, x, y, z, radius, brightness=1.0):
    a = spawn(unreal.SphereReflectionCapture, f'Reflection_{label}', 'Demo/Reflections', x, y, z)
    c = a.get_editor_property('capture_component')
    put(c, influence_radius=float(radius), brightness=float(brightness))


for label, x, y, z, radius in [
        ('Shaft_Low', -4500, 4500, -3000, 16000), ('Shaft_High', 5000, -4500, 5500, 16000), ('Outside', 14500, -2500, TOP + 700, 9000),
        ('Corridor', -11500, 500, START + 150, 800), ('Entry', -10600, 500, START + 180, 700), ('Ledge', -9400, 900, START + 200, 2200), ('Dock', -9300, 6900, 220, 1600),
        ('Ring_West', -1300, 1350, RING + 180, 1800), ('Ring_East', 1300, -1300, RING + 180, 1800), ('Gallery', 1300, 1350, GALLERY + 190, 1300),
        ('Jumps_1', *on_jumps(2000), GALLERY + 190, 2200), ('Jumps_2', *on_jumps(5400), GALLERY + 190, 2200), ('Station', 10550, 5300, GALLERY + 190, 900),
        ('Point', 9650, 3800, GALLERY + 100, 1500), ('North', 9600, -2600, -3300, 1700), ('Lobby', 8700, -7000, LOBBY + 200, 2300),
        ('Edge', 10700, -7500, TOP + 200, 2200), ('Platform', 10900, 3500, TOP + 220, 2600), ('Shortcut', -10650, 4600, START + 190, 800)]:
    reflection(label, x, y, z, radius)
