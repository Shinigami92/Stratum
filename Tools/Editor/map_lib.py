"""Builds a map from a script: the helpers of build_demo.py as a class, for maps of their own. Units are cm.

    import map_lib
    m = map_lib.Map('L_Example')
    m.room('Room', 0, 1000, 0, 600, 0, 300, [('+x', 200, 400, 250)])
    m.lamp('Lamp', 500, 300, 270, 9, 1300)
    m.player_start(200, 300, 0)
    m.ambient()
    m.exposure()
    RESULT = m.finish()

Safe to run again: actors are found by their label and updated, so their files keep their names. What the script no longer
places is removed. Actors that somebody placed by hand stay, because they don't have the tag of the map.
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import coplanar
importlib.reload(coplanar)      # an open editor would keep the old version

KIT = '/Game/Stratum/Greybox'
# Cold light belongs to the structure. Warm lamps mark where a person can stand.
COLD, WARM = (205, 225, 255), (255, 204, 150)
CLIP = 'Clip'                   # instances in this group are invisible walls

lib = unreal.EditorAssetLibrary

# The large flat parts of each mesh, relative to its origin, for the check against z-fighting
FLAT_PARTS = {
    'SM_Block': [((-50, -50, -50), (50, 50, 50))],
    'SM_Walkway': [((0, -200, -12), (1000, 200, 0))], 'SM_Walkway_Open': [((0, -200, -12), (1000, 200, 0))],
    'SM_Deck_Slab': [((-200, -200, -50), (200, 200, 0))], 'SM_Beam': [((0, -30, -40), (1000, 30, 0))],
    'SM_Wall_A': [((-100, -500, 0), (0, 500, 1000))], 'SM_Wall_B': [((-100, -500, 0), (0, 500, 1000))], 'SM_Wall_C': [((-100, -500, 0), (0, 500, 1000))],
    'SM_LightStrip': [((-6, -200, -12), (6, 200, 12))], 'SM_LightStrip_Warm': [((-6, -200, -12), (6, 200, 12))],
}


# Wall panels are most of the triangles in views across the shaft, and their small relief is flattened far away anyway. The default is 3.
WALL_LOD_DISTANCE = 1.7


# What not even a hand in VR stops at: light, mist, paint, water, and what is far away. Everything else that has no collision for the body has one for the hands
NOT_FOR_HANDS = ('Haze', 'Steam', 'Dust', 'Sparks', 'Drops', 'Glow', 'Beam_', 'Far_', 'Past_', 'Ahead_', 'Horizon', 'Backdrop', 'Mark_', 'Water', '_Days', '_Lines', 'Thread', 'Sphere', 'View', 'Sheet', 'Foam')


def for_hands(group, name):
    return not any(s in name or s in group for s in NOT_FOR_HANDS)


def lod_distance(name):
    """InstanceLODDistanceScale for a mesh: how far away it keeps its details."""
    return WALL_LOD_DISTANCE if name.startswith('SM_Wall_') else 3.0


def quiet(c):
    """For things that are only looked at: no collision, no shadow, not part of the distance map that darkens edges."""
    c.set_collision_profile_name('NoCollision')
    for key in ('cast_shadow', 'affect_distance_field_lighting', 'affect_dynamic_indirect_lighting', 'visible_in_ray_tracing'):
        c.set_editor_property(key, False)


def label_tag(kind, label):
    """A packaged game doesn't know the labels of the editor, so whatever is found by its label also has it as a tag, see Stratum::GetLabel."""
    name = kind.__name__
    return [f'Label={label}'] if name.startswith('Stratum') and name not in ('StratumInstancedMesh', 'StratumDrifter') else []


def is_scenery(kind):
    """Only looked at, so it can be hidden while the player is somewhere else. Not the light from everywhere, there is one for the whole map."""
    return kind in (unreal.StratumInstancedMesh, unreal.StaticMeshActor, unreal.StratumDrifter, unreal.PointLight, unreal.SpotLight,
                    unreal.DirectionalLight, unreal.ExponentialHeightFog)


# Things that stand on a floor and get a soft dark patch below them, see build_kit_contact.py: (kind, how far it reaches out in cm, share of the size that touches the floor)
CONTACT = {**{f'SM_{name}': ('Solid', 15, 1.0) for name in ('Crate_Wood', 'Crate_Plastic', 'Jerrycan', 'Bucket_Tall', 'Bucket_Dented', 'Toolbox', 'Toolbox_Open', 'Armchair', 'Blankets', 'Power_Rack')},
           **{f'SM_{name}': ('Open', 12, 1.0) for name in ('Stool', 'Table_Folding', 'Chair_Wood', 'Chair_Wood_Broken', 'Chair_Wood_Tipped', 'Cart', 'Bed')},
           'SM_Mist_Drum': ('Solid', 12, 0.75)}


class Map:
    def __init__(self, name, tag=None, flat_parts=None, offset=(0.0, 0.0, 0.0), far_tag=None):
        """`flat_parts`: more entries like FLAT_PARTS, for meshes of this map.
        For one place of a larger map that several scripts build: `offset` is where it lies in the map, everything else stays in its own
        coordinates. `far_tag`: a StratumLoadArea with this tag hides everything that is only looked at."""
        self.offset, self.far_tag = offset, far_tag
        self.shared = any(offset) or bool(far_tag)
        self.path = f'/Game/Stratum/Maps/{name}'
        self.tag = tag or name
        self.flat_parts = {**FLAT_PARTS, **(flat_parts or {})}
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.meshes, self.batches, self.counts, self.problems, self.used = {}, {}, {}, [], set()
        if lib.does_asset_exist(self.path):
            self.levels.load_level(self.path)
        else:
            self.levels.new_level(self.path, True)
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        world.get_world_settings().set_editor_property('default_game_mode', unreal.StratumGameMode)
        self.existing = {a.get_actor_label(): a for a in self.actors.get_all_level_actors() if a.actor_has_tag(self.tag) or (a.actor_has_tag('Bench') and not self.shared)}

    # --- Basics ---

    def mesh(self, name):
        if name not in self.meshes:
            self.meshes[name] = lib.load_asset(f'{KIT}/{name}') if lib.does_asset_exist(f'{KIT}/{name}') else None
            if not self.meshes[name]:
                self.problems.append(f'mesh {name} is missing')
        return self.meshes[name]

    def cls(self, name):
        """A class that may not be compiled yet."""
        found = getattr(unreal, name, None)
        if not found and f'class {name} is missing' not in self.problems:
            self.problems.append(f'class {name} is missing')
        return found

    def put(self, obj, **values):
        for key, value in values.items():
            try:
                obj.set_editor_property(key, value)
            except Exception as error:
                self.problems.append(f'{obj.get_name()}.{key}: {str(error)[:120]}')

    def spawn(self, kind, label, folder, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, scale=None, rotation=None):
        """`rotation`: an unreal.Rotator instead of yaw and pitch"""
        location = unreal.Vector(x + self.offset[0], y + self.offset[1], z + self.offset[2])
        rotation = rotation or unreal.Rotator(roll=0, pitch=pitch, yaw=yaw)
        if label in self.used:
            raise RuntimeError(f'{label} is used twice')
        self.used.add(label)
        a = self.existing.get(label)
        if a and a.get_class() == kind.static_class():
            a.modify(True)      # otherwise the change is not saved
            a.set_actor_location_and_rotation(location, rotation, False, True)
        else:
            if a:
                self.actors.destroy_actor(a)
            a = self.actors.spawn_actor_from_class(kind, location, rotation)
            a.set_actor_label(label)
            a.set_folder_path(folder)
            a.set_editor_property('is_spatially_loaded', False)
        a.tags = [self.tag, *label_tag(kind, label), *([self.far_tag] if self.far_tag and is_scenery(kind) else [])]
        if scale:
            a.set_actor_scale3d(unreal.Vector(*scale))
        return a

    # --- Solid things ---

    def add(self, group, name, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1), collide=False, roll=0.0):
        """Queues one instance. Instances with the same group and mesh end up in one actor. finish() places them."""
        self.batches.setdefault((group, name, collide), []).append([x, y, z, yaw, pitch, roll, list(scale)])

    def block(self, group, x0, x1, y0, y1, z0, z1, collide=True):
        """A plain box between two corners."""
        self.add(group, 'SM_Block', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, scale=((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100), collide=collide)

    def turned(self, group, x, y, top, length, width, thick, yaw, pitch=0.0, collide=True):
        """A box turned by any angle, given by the middle of its top."""
        down = unreal.Rotator(pitch=pitch, yaw=yaw).get_up_vector() * (-thick / 2)
        self.add(group, 'SM_Block', x + down.x, y + down.y, top + down.z, yaw=yaw, pitch=pitch, scale=(length / 100, width / 100, thick / 100), collide=collide)

    def room(self, group, x0, x1, y0, y1, z0, z1, doors=(), wall=100, sides='-x+x-y+y', floor=True, ceiling=True):
        """Walls, floor and ceiling around an inner box. `doors`: (side, from, to, height), height 0 is up to the ceiling."""
        if floor:
            self.block(group, x0 - wall, x1 + wall, y0 - wall, y1 + wall, z0 - wall, z0)
        if ceiling:
            self.block(group, x0 - wall, x1 + wall, y0 - wall, y1 + wall, z1, z1 + wall)
        for side in ('-x', '+x', '-y', '+y'):
            if side not in sides:
                continue
            along_y = side[1] == 'x'
            a0, a1 = (y0, y1) if along_y else (x0, x1)
            fixed = {'-x': (x0 - wall, x0), '+x': (x1, x1 + wall), '-y': (y0 - wall, y0), '+y': (y1, y1 + wall)}[side]

            def piece(u0, u1, low, high):
                if u1 - u0 < 1 or high - low < 1:
                    return
                if along_y:
                    self.block(group, *fixed, u0, u1, low, high)
                else:
                    self.block(group, u0, u1, *fixed, low, high)

            at = a0
            for _, d0, d1, h in sorted(d for d in doors if d[0] == side):
                piece(at, d0, z0, z1)
                if h:
                    piece(d0, d1, z0 + h, z1)
                at = d1
            piece(at, a1, z0, z1)

    def rail_once(self, x, y, z):
        """True for the first railing that comes to this spot. Two that meet at a corner share their post, and equal parts in one place would flicker."""
        spots = self.__dict__.setdefault('rail_spots', set())
        near = [(round(x / 4) + i, round(y / 4) + j, round(z / 4)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        if any(spot in spots for spot in near):
            return False
        spots.add(near[4])
        return True

    def rail_foot(self, group, x, y, z, yaw):
        """The plate that holds a post on the floor."""
        if self.rail_once(x, y, z):
            self.turned(group, x, y, z + 1.8, 16, 10, 2.6, yaw, collide=False)

    def rail_ends(self, group, x0, y0, x1, y1, top, wide, thick, yaw):
        """Closes the upper bar at its ends, and the notch that two bars leave at a corner."""
        for x, y in ((x0, y0), (x1, y1)):
            if self.rail_once(x, y, top):
                self.turned(group, x, y, top + 0.5, wide + 1, wide + 1, thick + 1, yaw, collide=False)

    def rail(self, group, x0, y0, x1, y1, z, post=200):
        """A railing on the edge of a ledge: thin bars to see, and an invisible wall of the same height to lean on."""
        length = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for h in (38, 74, 110):
            self.turned(group, (x0 + x1) / 2, (y0 + y1) / 2, z + h, length, 5, 5, yaw, collide=False)
        n = max(1, round(length / post))
        for i in range(n + 1):
            self.turned(group, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z + 108, 4, 4, 108, yaw, collide=False)
            self.rail_foot(group, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z, yaw)
        self.rail_ends(group, x0, y0, x1, y1, z + 110, 5, 5, yaw)
        self.turned(CLIP, (x0 + x1) / 2, (y0 + y1) / 2, z + 110, length, 10, 110, yaw)

    def single(self, label, mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, scale=None, data=(), material=None, folder='Single', only_seen=True):
        """One mesh as its own actor. `mesh`: a name from the kit or a full path. `data`: custom primitive data."""
        a = self.spawn(unreal.StaticMeshActor, label, f'{self.tag}/{folder}', x, y, z, yaw, pitch, scale)
        c = a.static_mesh_component
        c.set_static_mesh(lib.load_asset(mesh) if '/' in mesh else self.mesh(mesh))
        if material:
            c.set_material(0, lib.load_asset(f'{KIT}/{material}'))
        if only_seen:
            quiet(c)
        for i, value in enumerate(data):
            c.set_default_custom_primitive_data_float(i, float(value))
        return a

    # --- Light and mist ---

    def haze(self, label, x, y, z, rx, ry, rz, color, top=0.0, noise=0.0, size=4.0, pitch=0.0, yaw=0.0):
        """A soft glowing ellipsoid with the given radii. Fades out when the camera comes close, so keep big ones off the route."""
        return self.single(f'Haze_{label}', '/Engine/BasicShapes/Sphere', x, y, z, yaw, pitch, (rx / 50, ry / 50, rz / 50),
                           (*color, top, noise, size), 'M_Haze', 'Haze')

    def lamp(self, label, x, y, z, intensity, radius, shadows=False, yaw=0.0, color=WARM, glow=0, strip=400, post=0, offset=25):
        """A point light with a glowing strip `offset` above it. `strip`: its length across the direction of `yaw`, 0 for none.
        `post`: height of the pole it stands on. Without one it needs a wall or ceiling behind it."""
        p = self.spawn(unreal.PointLight, label, f'{self.tag}/Light', x, y, z)
        c = p.point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        c.set_editor_property('intensity', intensity * (0.45 if color == WARM else 1.0))
        c.set_editor_property('attenuation_radius', float(radius))
        c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
        c.set_editor_property('cast_shadows', shadows)
        if strip:
            self.add('Light', 'SM_LightStrip_Warm' if color == WARM else 'SM_LightStrip', x, y, z + offset, yaw=yaw, scale=(1, min(strip, 140 if post else strip) / 400, 0.6 if post else 1))
        if post:
            self.turned('Light/Posts', x, y, z + offset + 15, 9, 9, post + offset + 15, yaw)
            self.turned('Light/Posts', x, y, z + offset + 15, 16, 150, 8, yaw, collide=False)
        if glow:
            self.haze(label, x, y, z, glow, glow, glow, [0.055 * (v / 255) ** 2.2 for v in color])
        return p

    def spot(self, label, x, y, z, target, intensity, radius, cone, inner=0.0, shadows=True, color=COLD):
        """A spot light that points at `target`. Its shadows match in both eyes, unlike those of a movable sun."""
        rotation = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(x, y, z), unreal.Vector(*target))
        a = self.spawn(unreal.SpotLight, label, f'{self.tag}/Light', x, y, z, rotation=rotation)
        c = a.spot_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
        c.set_editor_property('intensity', float(intensity))
        c.set_editor_property('attenuation_radius', float(radius))
        c.set_editor_property('outer_cone_angle', float(cone))
        c.set_editor_property('inner_cone_angle', float(inner))
        c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
        c.set_editor_property('cast_shadows', shadows)
        return a

    def sun(self, yaw, pitch, intensity=0.2, color=(185, 205, 255), label='Light_Above'):
        """Weak light from one direction. It shines through walls, because in stereo its shadows would be missing in the right eye."""
        a = self.spawn(unreal.DirectionalLight, label, f'{self.tag}/Light', 0, 0, 30000, yaw, pitch)
        c = a.light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('cast_shadows', False)
        c.set_editor_property('intensity', float(intensity))
        c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
        return a

    def ambient(self, intensity=0.08, color=(150, 175, 215)):
        a = self.spawn(unreal.SkyLight, 'Light_Ambient', f'{self.tag}/Light', 0, 0, 5000)
        c = a.light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        c.set_editor_property('cubemap', lib.load_asset('/Engine/EngineResources/GrayTextureCube'))
        c.set_editor_property('intensity', float(intensity))
        c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
        return a

    def fog(self, density=0.008, falloff=0.01, color=(0.017, 0.025, 0.036), glow=(0.07, 0.105, 0.155), low=None):
        """Height fog as in L_Demo. In Forward it is worked out per vertex: surfaces of many meters need vertices in between.
        `low`: (density, falloff, height) of a second, thicker layer."""
        a = self.spawn(unreal.ExponentialHeightFog, 'Fog', f'{self.tag}/Light')
        c = a.component
        c.set_editor_property('fog_density', density)
        c.set_editor_property('fog_height_falloff', falloff)
        if low:
            second = unreal.ExponentialHeightFogData()
            for key, value in zip(('fog_density', 'fog_height_falloff', 'fog_height_offset'), low):
                second.set_editor_property(key, value)
            c.set_editor_property('second_fog_data', second)
        c.set_editor_property('fog_max_opacity', 0.98)
        c.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(*color, 1))
        c.set_editor_property('directional_inscattering_luminance', unreal.LinearColor(*glow, 1))
        c.set_editor_property('directional_inscattering_exponent', 5.0)
        c.set_editor_property('directional_inscattering_start_distance', 3000.0)
        return a

    def backdrop(self, radius=800000.0, material='M_Backdrop'):
        """The sphere behind everything. Fog covers only surfaces, so an open background needs one."""
        s = radius / 50
        return self.single('Backdrop', '/Engine/BasicShapes/Sphere', scale=(s, s, s), material=material, folder='Light')

    def exposure(self, bias=2.0):
        volume = self.spawn(unreal.PostProcessVolume, 'Exposure', f'{self.tag}/Light')
        volume.set_editor_property('unbound', True)
        s = volume.get_editor_property('settings')
        for key, value in {
            'auto_exposure_method': unreal.AutoExposureMethod.AEM_MANUAL,
            'auto_exposure_apply_physical_camera_exposure': False,
            'auto_exposure_bias': float(bias),
            'motion_blur_amount': 0.0,
        }.items():
            s.set_editor_property('override_' + key, True)
            s.set_editor_property(key, value)
        volume.set_editor_property('settings', s)
        return volume

    def reflection(self, label, x, y, z, radius, brightness=1.0):
        """Metal and damp concrete show this picture of their surroundings. The smallest one around a point wins."""
        a = self.spawn(unreal.SphereReflectionCapture, f'Reflection_{label}', f'{self.tag}/Reflections', x, y, z)
        self.put(a.get_editor_property('capture_component'), influence_radius=float(radius), brightness=float(brightness))
        return a

    # --- Life ---

    def lamp_to_take(self, label, x, y, z, yaw=0.0, spare=True):
        """The lamp the player can carry. A spare one is only there for a player who has none yet."""
        a = self.spawn(unreal.StratumLampPickup, label, f'{self.tag}/Mechanisms', x, y, z, yaw)
        a.get_editor_property('mesh').set_static_mesh(self.mesh('SM_Lamp'))
        a.get_editor_property('glass').set_static_mesh(self.mesh('SM_Lamp_Glass'))
        self.put(a, spare=spare)
        return a

    def thing_to_take(self, label, name, x, y, z, yaw=0.0, pitch=0.0, scale=None):
        """Something small the player can take, carry and throw, see AStratumLooseThing. `name`: from LOOSE in loose_lib.py. x, y, z: where its origin is, usually its underside.
        Nothing may ever need it, because it can fall into the deep. It lies exactly here until somebody takes it, so it has to lie on something."""
        import loose_lib
        importlib.reload(loose_lib)
        kind = loose_lib.LOOSE[name]
        a = self.spawn(unreal.StratumLooseThing, label, f'{self.tag}/Mechanisms', x, y, z, yaw, pitch, scale)
        a.get_editor_property('mesh').set_static_mesh(self.mesh(name))
        for part in kind['parts'][:1]:
            a.get_editor_property('part').set_static_mesh(self.mesh(part))
        self.put(a, grip=unreal.Vector(*kind['grip']), grip_range=unreal.Vector2D(*kind.get('reach', (0, 0))), along=unreal.Vector(*kind['axis']), front=unreal.Vector(*kind.get('front', (0, 0, 0))), thick=kind.get('round', False),
                 hangs=kind.get('hangs', False), mass=float(kind['mass']), hit_sound='Hit_' + kind['sound'])
        return a

    def loose_stack(self, label, x, y, z, pieces, yaw=0.0):
        """Small pieces that stand on each other until something hits them, a hand pushes them or somebody takes one, see AStratumLooseStack. `pieces`: (name from BLOCKS in loose_lib.py,
        x, y and z of the middle of its underside seen from here, its turn). Below x, y, z there has to be something they stand on."""
        import loose_lib
        importlib.reload(loose_lib)
        if not self.cls('StratumLooseStack'):
            return None
        a = self.spawn(unreal.StratumLooseStack, label, f'{self.tag}/Mechanisms', x, y, z, yaw)
        rows = []
        for name, px, py, pz, turn in pieces:
            piece = unreal.StratumStackPiece()
            place = unreal.Transform(location=[px, py, pz], rotation=unreal.Rotator(yaw=turn), scale=[1, 1, 1])
            self.put(piece, mesh=self.mesh(name), place=place, mass=float(loose_lib.BLOCKS[name]['mass']), hit_sound='Hit_' + loose_lib.BLOCKS[name]['sound'])
            rows.append(piece)
        self.put(a, pieces=rows)
        return a

    def player_start(self, x, y, floor, yaw=0.0):
        return self.spawn(unreal.PlayerStart, 'PlayerStart', f'{self.tag}/Mechanisms', x, y, floor + 95, yaw)

    def drifter(self, label, mesh, x, y, z, yaw=0.0, turn=None, travel=None, speed=200.0, phase=0.0, scale=None, rotation=None):
        """Something in the distance that slowly turns (`turn`: degrees per second around its own Z axis) or travels there and back."""
        if not self.cls('StratumDrifter'):
            return None
        a = self.spawn(unreal.StratumDrifter, label, f'{self.tag}/Far', x, y, z, yaw, scale=scale, rotation=rotation)
        a.get_editor_property('mesh').set_static_mesh(self.mesh(mesh))
        self.put(a, turn_rate=unreal.Rotator(yaw=turn or 0.0), travel=unreal.Vector(*(travel or (0, 0, 0))), speed=float(speed), phase=float(phase))
        self.far_sound(a, label)
        return a

    def far_sound(self, a, label):
        """Only the places of L_Strata have some, see place_lib.py."""

    def sound(self, label, name, x, y, z, volume, radius, pitch=1.0, **more):
        """A loop at a place. `name`: a sound from Content/Stratum/Sounds without S_."""
        if not self.cls('StratumAmbientSound'):
            return None
        a = self.spawn(unreal.StratumAmbientSound, f'Sound_{label}', f'{self.tag}/Sound', x, y, z)
        self.put(a, sound_name=name, volume=float(volume), radius=float(radius), pitch=float(pitch), **more)
        return a

    def zone(self, name, x0, x1, y0, y1, z0, z1):
        """A named part of the map. Playtests are recorded only in maps with at least one zone."""
        a = self.spawn(unreal.StratumZone, 'Zone_' + name.replace(' ', '_'), f'{self.tag}/Zones', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        a.set_editor_property('zone_name', name)
        a.set_editor_property('extent', unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
        return a

    def bench(self, name, x, y, z, yaw=0.0, pitch=0.0):
        """A view for Tools/run_benchmark.ps1. Names start with a number, they are measured in this order."""
        cam = self.spawn(unreal.CameraActor, f'Bench_{name}', f'{self.tag}/Benchmark', x, y, z, yaw, pitch)
        cam.tags = ['Bench', name, *([self.tag] if self.shared else [])]
        cam.camera_component.set_editor_property('field_of_view', 90.0)
        cam.camera_component.set_editor_property('constrain_aspect_ratio', False)
        return cam

    # --- End ---

    def prevent_flicker(self):
        """Moves faces apart that would lie in exactly one plane, see coplanar.py. Returns how many, and what is left."""
        boxes = []
        for (group, name, _), rows in self.batches.items():
            if group == CLIP or name not in self.flat_parts:
                continue
            for row in rows:
                x, y, z, yaw, pitch, roll, scale = row
                if roll:
                    continue
                for low, high in self.flat_parts[name]:
                    boxes.append(coplanar.Box((x, y, z), yaw, pitch, [low[k] * scale[k] for k in range(3)], [high[k] * scale[k] for k in range(3)],
                                              name != 'SM_Block', f'{group} {name}', row if name == 'SM_Block' else None))
        count, rest = coplanar.separate(boxes)
        for box in boxes:
            if box.source:
                middle = [(box.low[i] + box.high[i]) / 2 for i in range(3)]
                for k in range(3):
                    box.source[k] = box.origin[k] + sum(box.axes[i][k] * middle[i] for i in range(3))
                box.source[6] = [(box.high[i] - box.low[i]) / 100 for i in range(3)]
        return count, rest

    def steel(self):
        """Blocks that are thinner than 20 cm in two directions are bars, rails and rods: painted steel. With concrete on them one sees cracks as wide as the rail."""
        for key in [k for k in self.batches if k[1] == 'SM_Block' and k[0] != CLIP]:
            rows = self.batches[key]
            thin = [row for row in rows if sorted(abs(v) for v in row[6])[1] < 0.2]
            if thin:
                self.batches.setdefault((key[0], 'SM_Bar', key[2]), []).extend(thin)
                self.batches[key] = [row for row in rows if sorted(abs(v) for v in row[6])[1] >= 0.2]
        self.batches = {key: rows for key, rows in self.batches.items() if rows}

    def contacts(self):
        """Lays the patches of CONTACT. Not below what stands on another one of these things: there the patch would hang over the edge."""
        found = [(name, row) for (group, name, _), rows in self.batches.items() if name in CONTACT and group != CLIP for row in rows if not row[4] and not row[5] and min(row[6]) > 0]
        for name, (x, y, z, yaw, _, _, scale) in found:
            if any(other is not None and 3 < z - other[2] < 130 and math.hypot(x - other[0], y - other[1]) < 90 for _, other in found):
                continue
            box = self.mesh(name).get_bounding_box() if self.mesh(name) else None
            if not box or abs(box.min.z * scale[2]) > 6:                    # its origin is not on the floor
                continue
            kind, out, share = CONTACT[name]
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            mx, my = (box.min.x + box.max.x) / 2 * scale[0], (box.min.y + box.max.y) / 2 * scale[1]
            wide, long = (box.max.x - box.min.x) * scale[0] * share + 2 * out, (box.max.y - box.min.y) * scale[1] * share + 2 * out
            self.add('Contact', f'SM_Contact_{kind}', x + mx * c - my * s, y + mx * s + my * c, z + 0.7, yaw=yaw, scale=(wide / 100, long / 100, 1))

    def flush(self):
        if self.shared:             # only the places of L_Strata, the old maps stay as they were
            self.steel()
            self.contacts()
        # A mirrored instance (one negative scale) among others is drawn inside out: black, or not at all. So these get an actor of their own that is mirrored as a whole
        parts = []
        for key, rows in self.batches.items():
            turned = [row for row in rows if row[6][0] * row[6][1] * row[6][2] < 0]
            parts += [(key, [row for row in rows if row[6][0] * row[6][1] * row[6][2] >= 0], 1)] if len(turned) < len(rows) else []
            parts += [(key, [[x, -y, z, -yaw, pitch, -roll, [sx, -sy, sz]] for x, y, z, yaw, pitch, roll, (sx, sy, sz) in turned], -1)] if turned else []
        for (group, name, collide), rows, side in parts:
            if not self.mesh(name):
                continue
            a = self.spawn(unreal.StratumInstancedMesh, f'{group}_{name}{"" if collide else "_NC"}{"_Mirrored" if side < 0 else ""}'.replace('/', '_'), f'{self.tag}/{group}', scale=(1, side, 1))
            c = a.get_editor_property('instances')
            c.clear_instances()
            c.set_static_mesh(self.mesh(name))
            c.set_editor_property('instance_lod_distance_scale', lod_distance(name))
            c.set_collision_profile_name('BlockAll' if collide else 'HandOnly' if for_hands(group, name) else 'NoCollision')
            c.set_visibility(group != CLIP)
            c.add_instances([unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=scale)
                             for x, y, z, yaw, pitch, roll, scale in rows], False, False)       # seen from the actor, which stands at `offset`
            self.counts[name] = self.counts.get(name, 0) + len(rows)

    def finish(self, reflections=False):
        """Places everything queued, removes what is no longer used, saves. Returns the text for RESULT."""
        moved, rest = self.prevent_flicker()
        self.flush()
        stale = [a for label, a in self.existing.items() if label not in self.used]
        if stale:
            self.actors.destroy_actors(stale)
        if reflections:             # they show the finished map, so they come last
            self.levels.save_current_level()
            if not (self.cls('StratumEditorTools') and unreal.StratumEditorTools.build_reflections()):
                self.problems.append('reflections could not be built')
        self.levels.save_current_level()
        lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
        triangles = sum(self.mesh(name).get_num_triangles(0) * k for name, k in self.counts.items())
        for a in self.actors.get_all_level_actors():
            if a.get_actor_label() in self.used and a.get_class() in (unreal.StaticMeshActor.static_class(), unreal.StratumDrifter.static_class()):
                c = a.get_component_by_class(unreal.StaticMeshComponent)
                used = c.get_editor_property('static_mesh') if c else None
                triangles += used.get_num_triangles(0) if used else 0
        return {'problems': self.problems, 'coplanar_faces_moved': moved, 'coplanar_faces_left': rest[:20], 'stale': len(stale),
                'actors': len(self.used), 'triangles_lod0': triangles, 'instances': self.counts}
