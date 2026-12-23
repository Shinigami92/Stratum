"""Builds the greybox shaft in /Game/Stratum/Maps/L_Shaft. Units are cm. Safe to run again: it replaces its own actors.

The shaft is 200 x 200 m wide and 800 m tall, centered on the origin. The route runs along +X:
corridor -> door -> ledge -> bridge -> ring around the pillar -> stairs -> lift -> upper bridge -> opening with the far tower.
"""
import random

import unreal

MAP = '/Game/Stratum/Maps/L_Shaft'
KIT = '/Game/Stratum/Greybox'
TAG = 'Greybox'
HALF = 10000        # half the shaft width
Z_RANGE = 40000     # shaft reaches this far up and down
PATH_Y = 500        # the lower route is offset, so the door sits in one wall column
LIFT_BOTTOM, LIFT_TOP = 1000, 7000

lib = unreal.EditorAssetLibrary
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rng = random.Random(2026)
mesh_cache = {}
batches = {}
counts = {}


def mesh(name):
    if name not in mesh_cache:
        mesh_cache[name] = lib.load_asset(f'{KIT}/{name}')
        if not mesh_cache[name]:
            raise RuntimeError(f'{name} is missing. Run build_kit.py first.')
    return mesh_cache[name]


def spawn(cls, label, folder, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.tags = [TAG]
    # Everything stays loaded, so both renderer options draw the same full scene. HLOD and streaming come later.
    a.set_editor_property('is_spatially_loaded', False)
    return a


def add(group, name, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1), collide=False, roll=0.0):
    """Queues one instance. Instances with the same group and mesh end up in one actor."""
    batches.setdefault((group, name, collide), []).append(
        unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=scale))


def block(group, x0, x1, y0, y1, z0, z1, collide=True):
    """A plain box between two corners."""
    add(group, 'SM_Block', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2,
        scale=((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100), collide=collide)


def flush():
    for (group, name, collide), transforms in batches.items():
        a = spawn(unreal.StratumInstancedMesh, f'{group}_{name}'.replace('/', '_'), f'Greybox/{group}')
        c = a.get_editor_property('instances')
        c.set_static_mesh(mesh(name))
        c.set_collision_profile_name('BlockAll' if collide else 'NoCollision')
        c.add_instances(transforms, False, True)
        counts[name] = counts.get(name, 0) + len(transforms)


# --- Map ---------------------------------------------------------------------

if lib.does_asset_exist(MAP):
    levels.load_level(MAP)
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG) or a.actor_has_tag('Bench')]
    actors.destroy_actors(old)
else:
    levels.new_level(MAP, True)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property('default_game_mode', unreal.StratumGameMode)


# --- Shaft walls -------------------------------------------------------------

def in_opening(x_side, u, z):
    """The north wall opens onto the far tower."""
    return x_side > 0 and abs(u) < 4000 and 3000 <= z < 33000


SIDES = {  # position along the wall and yaw that faces inwards
    'South': (lambda u: (-HALF, u), 0),
    'North': (lambda u: (HALF, u), 180),
    'West': (lambda u: (u, -HALF), 90),
    'East': (lambda u: (u, HALF), -90),
}

for side, (at, yaw) in SIDES.items():
    x_side = {'South': -1, 'North': 1}.get(side, 0)
    for z in range(-Z_RANGE, Z_RANGE, 1000):
        band = f'Walls/{side}_{(z + Z_RANGE) // 10000}'
        for i in range(20):
            u = -HALF + 500 + i * 1000
            if in_opening(x_side, u, z) or (side == 'South' and u == PATH_Y and z == 0):
                continue
            x, y = at(u)
            add(band, rng.choice(['SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C']), x, y, z, yaw=yaw, collide=True)
        for u in (-8200, -7900, -4600, 3100, 3400, 7700):
            if not in_opening(x_side, u, z):
                x, y = at(u)
                inward = unreal.Rotator(yaw=yaw).get_forward_vector() * 160
                add(band, 'SM_Pipe', x + inward.x, y + inward.y, z, yaw=yaw)
    # Big volumes sticking out of the walls, away from the route.
    for _ in range(26):
        z = rng.uniform(-Z_RANGE, Z_RANGE - 5000)
        u = rng.uniform(-7000, 7000)
        if x_side and -9000 < z < 34000:
            continue
        if not x_side and -6000 < z < 9000:
            continue
        x, y = at(u)
        s = rng.uniform(0.5, 1.3)
        add(f'Mega/{side}', rng.choice(['SM_Mega_A', 'SM_Mega_B']), x, y, z, yaw=yaw, scale=(s, s, s))

# Columns in the corners, where the wall planes would otherwise leave a crack.
for cx in (-HALF, HALF):
    for cy in (-HALF, HALF):
        for z in range(-Z_RANGE, Z_RANGE, 10000):
            block('Walls/Corners', cx - 120, cx + 120, cy - 120, cy + 120, z, z + 10000, collide=False)

# --- Central pillar ----------------------------------------------------------

for z in range(-Z_RANGE, Z_RANGE, 1000):
    band = f'Pillar/{(z + Z_RANGE) // 10000}'
    for u in (-500, 500):
        for yaw, (x, y) in {0: (1000, u), 180: (-1000, u), 90: (u, 1000), -90: (u, -1000)}.items():
            add(band, rng.choice(['SM_Wall_A', 'SM_Wall_B', 'SM_Wall_C']), x, y, z, yaw=yaw, collide=True)
block('Route/Pillar', -950, 950, -950, 950, -2000, 9000)

# --- Bridges that only exist to be seen --------------------------------------

for n in range(34):
    z = rng.uniform(-Z_RANGE + 2000, Z_RANGE - 2000)
    if -2500 < z < 9500:
        continue
    offset = rng.choice([-1, 1]) * rng.uniform(1800, 8500)
    along_x = rng.random() < 0.5
    for i in range(20):
        u = -HALF + i * 1000
        x, y, yaw = (u, offset, 0) if along_x else (offset, u, 90)
        add(f'Bridges/{int(z + Z_RANGE) // 20000}', 'SM_Walkway', x, y, z, yaw=yaw)
        add(f'Bridges/{int(z + Z_RANGE) // 20000}', 'SM_Truss', x, y, z - 220, yaw=yaw)

# --- Route: corridor, door, ledge and lower bridge ---------------------------

R = 'Route/Lower'
Y0, Y1 = PATH_Y - 200, PATH_Y + 200
block(R, -12500, -10000, Y0, Y1, -100, 0)
block(R, -12500, -10100, Y0 - 100, Y0, -100, 400)
block(R, -12500, -10100, Y1, Y1 + 100, -100, 400)
block(R, -12500, -10100, Y0 - 100, Y1 + 100, 400, 500)
block(R, -12600, -12500, Y0 - 100, Y1 + 100, -100, 500)
# The wall column around the door
block(R, -10100, -10000, 0, PATH_Y - 150, 0, 1000)
block(R, -10100, -10000, PATH_Y + 150, 1000, 0, 1000)
block(R, -10100, -10000, PATH_Y - 150, PATH_Y + 150, 350, 1000)

block(R, -10000, -9600, -500, 1500, -60, 0)
for i in range(8):
    # One segment has no railing. It is also where falling gets tested.
    add(R, 'SM_Walkway_Open' if i == 4 else 'SM_Walkway', -9600 + i * 1000, PATH_Y, 0, collide=True)
    add(R, 'SM_Truss', -9600 + i * 1000, PATH_Y, -220)

# Ring around the pillar
block(R, -1600, -1000, -1600, 1600, -60, 0)
block(R, 1000, 1600, -1600, 1600, -60, 0)
block(R, -1000, 1000, 1000, 1600, -60, 0)
block(R, -1000, 1000, -1600, -1000, -60, 0)

# --- Route: stairs, lift and upper bridge ------------------------------------

add(R, 'SM_Stair', -1000, 1300, 0, collide=True)
block(R, -200, 200, 1100, 1500, 460, 500)
add(R, 'SM_Stair', 200, 1300, 500, collide=True)
block(R, 1000, 1600, -400, 1600, LIFT_BOTTOM - 40, LIFT_BOTTOM)
block(R, 1590, 1600, 260, 1600, LIFT_BOTTOM, LIFT_BOTTOM + 110)
block(R, 1590, 1600, -400, -260, LIFT_BOTTOM, LIFT_BOTTOM + 110)
block(R, 1000, 1600, -400, -390, LIFT_BOTTOM, LIFT_BOTTOM + 110)

U = 'Route/Upper'
block(U, 2105, 2600, -400, 400, LIFT_TOP - 60, LIFT_TOP)
for i in range(7):
    add(U, 'SM_Walkway', 2600 + i * 1000, 0, LIFT_TOP, collide=True)
    add(U, 'SM_Truss', 2600 + i * 1000, 0, LIFT_TOP - 220)
block(U, 9600, 13000, -1500, 1500, LIFT_TOP - 200, LIFT_TOP)

# --- Beyond the opening: something much larger -------------------------------

TOWER_X = 260000    # 2.6 km away
for i in range(16):
    s = 3.0 if i < 11 else 2.2
    z = -160000 + i * 30000 if i < 11 else 170000 + (i - 11) * 22000
    add('Far/Tower', 'SM_Tower', TOWER_X, 0, z, yaw=90 * (i % 4), scale=(s, s, 3.0 if i < 11 else 2.2))
for y, height, s in ((-110000, 9, 1.6), (120000, 7, 2.0)):
    for i in range(height):
        add('Far/Tower', 'SM_Tower', TOWER_X + 60000, y, -120000 + i * 10000 * s, yaw=90 * (i % 4), scale=(s, s, s))
for _ in range(46):
    s = rng.uniform(1.5, 7.0)
    side = rng.choice([-1, 1])
    add('Far/Blocks', rng.choice(['SM_Mega_A', 'SM_Mega_B']), rng.uniform(40000, 220000), side * rng.uniform(16000, 90000),
        rng.uniform(-90000, 90000), yaw=rng.choice([0, 90, 180, 270]), scale=(s, s, s))
for _ in range(90):
    z = rng.uniform(-90000, 160000)
    y = rng.uniform(-24000, 24000)
    add('Far/Lights', 'SM_LightStrip', TOWER_X - 30500, y, z, scale=(40, rng.uniform(2, 14), 14))

# --- Mechanisms --------------------------------------------------------------

def mover(label, name, x, y, z, offset, speed):
    m = spawn(unreal.StratumMover, label, 'Mechanisms', x, y, z)
    m.get_editor_property('moving_mesh').set_static_mesh(mesh(name))
    m.set_editor_property('end_offset', unreal.Vector(*offset))
    m.set_editor_property('speed', speed)
    return m


def button(label, target, action, x, y, z, yaw, attach=None):
    b = spawn(unreal.StratumControl, label, 'Mechanisms', x, y, z, yaw)
    b.get_editor_property('mesh').set_static_mesh(mesh('SM_Button'))
    b.set_editor_property('target', target)
    b.set_editor_property('action', action)
    if attach:
        keep = unreal.AttachmentRule.KEEP_WORLD
        b.root_component.attach_to(attach.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
    return b


ACT = unreal.StratumControlAction
door = mover('Door_Start', 'SM_Door', -10050, PATH_Y, 0, (0, 0, 345), 110)
button('Button_Door', door, ACT.TOGGLE, -10250, Y1, 125, -90)

lift = mover('Lift_Pillar', 'SM_Lift', 1852, 0, LIFT_BOTTOM, (0, 0, LIFT_TOP - LIFT_BOTTOM), 300)
button('Button_Lift_Inside', lift, ACT.TOGGLE, 1852, 222, LIFT_BOTTOM + 125, -90, attach=lift)
button('Button_Lift_Bottom', lift, ACT.MOVE_TO_START, 1588, 330, LIFT_BOTTOM + 125, 180)
block(R, 1580, 1600, 300, 360, LIFT_BOTTOM, LIFT_BOTTOM + 150)
button('Button_Lift_Top', lift, ACT.MOVE_TO_END, 2140, 300, LIFT_TOP + 125, 0)
block(U, 2120, 2140, 270, 330, LIFT_TOP, LIFT_TOP + 150)

spawn(unreal.PlayerStart, 'PlayerStart', 'Mechanisms', -12200, PATH_Y, 95)

# --- Light: few sources ------------------------------------------------------
# Cold light belongs to the structure and comes from above. Warm lamps mark where a person can stand.

COLD, WARM = (205, 225, 255), (255, 204, 150)


def haze(label, x, y, z, rx, ry, rz, color, top=0.0, noise=0.0, size=4.0, pitch=0.0, yaw=0.0):
    """A soft glowing ellipsoid with the given radii. Fades out when the camera comes close, so keep big ones off the route."""
    a = spawn(unreal.StaticMeshActor, f'Haze_{label}', 'Haze', x, y, z, yaw, pitch)
    a.set_actor_scale3d(unreal.Vector(rx / 50, ry / 50, rz / 50))
    c = a.static_mesh_component
    c.set_static_mesh(lib.load_asset('/Engine/BasicShapes/Sphere'))
    c.set_material(0, lib.load_asset(f'{KIT}/M_Haze'))
    c.set_collision_profile_name('NoCollision')
    for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting', 'visible_in_ray_tracing'):
        c.set_editor_property(key, False)
    for i, value in enumerate((*color, top, noise, size)):
        c.set_default_custom_primitive_data_float(i, value)


def lamp(label, x, y, z, intensity, radius, shadows, yaw=0.0, color=WARM, glow=650):
    p = spawn(unreal.PointLight, label, 'Light', x, y, z)
    c = p.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_editor_property('intensity', intensity * (0.45 if color == WARM else 1.0))
    c.set_editor_property('attenuation_radius', radius)
    c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    c.set_editor_property('cast_shadows', shadows)
    add('Light', 'SM_LightStrip_Warm' if color == WARM else 'SM_LightStrip', x, y, z + 25, yaw=yaw)
    if glow:
        haze(label, x, y, z, glow, glow, glow, [0.065 * (v / 255) ** 2.2 for v in color])


lamp('Light_Corridor', -11300, PATH_Y, 360, 12, 1500, True, glow=0)
lamp('Light_Door', -9900, PATH_Y + 500, 420, 60, 3500, True, 90)
lamp('Light_Bridge', -5600, PATH_Y + 230, 260, 40, 3500, True, 90)
lamp('Light_Ring', -1400, 1200, 420, 60, 4000, True)
lamp('Light_Stairs', 0, 1650, 900, 60, 4000, True, 90)
lamp('Light_LiftBottom', 1300, 500, 1400, 60, 3500, True)
lamp('Light_LiftTop', 2400, 0, 7450, 80, 5000, True)
lamp('Light_Opening', 9700, 0, 7700, 120, 8000, True)
for i, (x, y, z) in enumerate([(-9700, -6000, -6000), (9700, 5200, -11000), (4000, 9700, 15000), (-3500, -9700, 21000)]):
    lamp(f'Light_Wall_{i}', x, y, z, 1500, 14000, False, color=COLD, glow=3400)
for _ in range(110):    # glow only, no light source
    side = rng.choice(list(SIDES))
    at, yaw = SIDES[side]
    x, y = at(rng.uniform(-9000, 9000))
    inward = unreal.Rotator(yaw=yaw).get_forward_vector() * 70
    add('Light', 'SM_LightStrip', x + inward.x, y + inward.y, rng.uniform(-Z_RANGE, Z_RANGE), yaw=yaw)
for _ in range(46):     # rows of small warm lights
    side = rng.choice(list(SIDES))
    at, yaw = SIDES[side]
    u0, z0 = rng.uniform(-9000, 7000), rng.uniform(-Z_RANGE, Z_RANGE - 2000)
    inward = unreal.Rotator(yaw=yaw).get_forward_vector() * 60
    for _ in range(rng.randint(3, 11)):
        u, z = u0 + rng.randrange(0, 9) * 240, z0 + rng.randrange(0, 5) * 380
        if in_opening({'South': -1, 'North': 1}.get(side, 0), u, z):
            continue
        x, y = at(u)
        add('Light', 'SM_LightStrip_Warm', x + inward.x, y + inward.y, z, yaw=yaw, scale=(1, rng.choice([0.15, 0.3, 0.3, 0.6]), 1.8))

# Light falling down the shaft and in through the opening
haze('Shaft', -4500, 4600, 24000, 4000, 4000, 23000, (0.12, 0.175, 0.25), top=1.0)
haze('Shaft_Thin', 4200, -5200, 27000, 1900, 1900, 18000, (0.085, 0.125, 0.18), top=1.0, pitch=6)
haze('Opening', 9500, 1500, 20000, 3200, 4000, 15000, (0.095, 0.14, 0.20), top=0.6, noise=0.4, size=2.5, pitch=-14)
# Mist in the depth and between the high bridges
for i, (x, y, z, r, flat) in enumerate([
        (-4000, 3000, -9000, 6500, 1300), (4500, -3500, -12500, 7000, 1700), (-1500, -4500, -17000, 8000, 2400),
        (3000, 4500, -23000, 8500, 3000), (5000, 5000, 14500, 5200, 1100), (-5500, -5000, 19500, 4800, 1200)]):
    haze(f'Mist_{i}', x, y, z, r, r, flat, (0.050, 0.070, 0.097), noise=1.0, size=4.0 + i * 0.7)
# Outside: a glow behind the far tower, and mist around its foot
haze('Far_Glow', 470000, 20000, 60000, 130000, 420000, 270000, (0.11, 0.16, 0.225))
haze('Far_Mist', 150000, -20000, -50000, 95000, 190000, 45000, (0.055, 0.08, 0.11), noise=0.8, size=5.0)

flush()

sun = spawn(unreal.DirectionalLight, 'Light_Above', 'Light', 0, 0, 30000, yaw=25, pitch=-68)
c = sun.light_component
c.set_mobility(unreal.ComponentMobility.MOVABLE)
# No shadows: in stereo UE renders them for the left eye's view only, and they cost about 2 ms in VR.
c.set_editor_property('cast_shadows', False)
c.set_editor_property('intensity', 0.2)
c.set_editor_property('light_color', unreal.Color(r=185, g=205, b=255, a=255))

sky = spawn(unreal.SkyLight, 'Light_Ambient', 'Light', 0, 0, 5000)
c = sky.light_component
c.set_mobility(unreal.ComponentMobility.MOVABLE)
c.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
c.set_editor_property('cubemap', lib.load_asset('/Engine/EngineResources/GrayTextureCube'))
c.set_editor_property('intensity', 0.08)
c.set_editor_property('light_color', unreal.Color(r=150, g=175, b=215, a=255))

# One thin layer everywhere, one that swallows the depth. It is dark, except when looking up towards the light.
fog = spawn(unreal.ExponentialHeightFog, 'Fog', 'Light', 0, 0, 0)
c = fog.component
c.set_editor_property('fog_density', 0.008)
c.set_editor_property('fog_height_falloff', 0.01)
second = unreal.ExponentialHeightFogData()
for key, value in {'fog_density': 0.04, 'fog_height_falloff': 0.3, 'fog_height_offset': -20000}.items():
    second.set_editor_property(key, value)
c.set_editor_property('second_fog_data', second)
c.set_editor_property('fog_max_opacity', 0.98)
c.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(0.017, 0.025, 0.036, 1))
c.set_editor_property('directional_inscattering_luminance', unreal.LinearColor(0.07, 0.105, 0.155, 1))
c.set_editor_property('directional_inscattering_exponent', 5.0)
c.set_editor_property('directional_inscattering_start_distance', 3000.0)

backdrop = spawn(unreal.StaticMeshActor, 'Backdrop', 'Light')
c = backdrop.static_mesh_component
c.set_static_mesh(lib.load_asset('/Engine/BasicShapes/Sphere'))
c.set_material(0, lib.load_asset(f'{KIT}/M_Backdrop'))
backdrop.set_actor_scale3d(unreal.Vector(16000, 16000, 16000))    # 8 km radius
c.set_collision_profile_name('NoCollision')
for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting', 'visible_in_ray_tracing'):
    c.set_editor_property(key, False)

volume = spawn(unreal.PostProcessVolume, 'Exposure', 'Light')
volume.set_editor_property('unbound', True)
s = volume.get_editor_property('settings')
for key, value in {
    'auto_exposure_method': unreal.AutoExposureMethod.AEM_MANUAL,
    'auto_exposure_apply_physical_camera_exposure': False,
    'auto_exposure_bias': 2.0,
    'motion_blur_amount': 0.0,
}.items():
    s.set_editor_property('override_' + key, True)
    s.set_editor_property(key, value)
volume.set_editor_property('settings', s)

# --- Benchmark views (see Source/Stratum/Dev/StratumBenchmark.h) --------------

for name, x, y, z, yaw, pitch in [
    ('01_Corridor', -12000, 500, 160, 0, 0),
    ('02_Ledge', -9750, 500, 165, 0, 2),
    ('03_BridgeDown', -5250, 640, 165, 25, -58),
    ('04_ShaftUp', -9700, -300, 165, 15, 48),
    ('05_Stairs', -1450, 1500, 165, -15, 18),
    ('06_LiftTop', 2500, 100, LIFT_TOP + 165, 185, -40),
    ('07_Tower', 9900, 0, LIFT_TOP + 165, 0, 4),
    ('08_WholeShaft', -9300, -9300, 21000, 45, -48),
]:
    cam = spawn(unreal.CameraActor, f'Bench_{name}', 'Benchmark', x, y, z, yaw, pitch)
    cam.tags = ['Bench', name]
    cam.camera_component.set_editor_property('field_of_view', 90.0)
    cam.camera_component.set_editor_property('constrain_aspect_ratio', False)

levels.save_current_level()
lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
RESULT = {
    'instances': counts,
    'triangles_lod0': sum(mesh(n).get_num_triangles(0) * k for n, k in counts.items()),
    'actors': len([a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]),
}
