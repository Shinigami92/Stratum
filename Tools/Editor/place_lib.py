"""One place of L_Strata, built by its own script. Based on map_lib.Map, whose helpers all work the same (block, turned, room, rail, add, haze, ...). Units are cm.

    import place_lib
    from place_lib import ACT, COLD, L, WARM
    p = place_lib.Place('weights')                  # a name from strata.py
    p.room('Hall', 0, 1000, -400, 400, 0, 500)      # own coordinates: origin at the entrance, +X leads in
    p.here(-100, 1100, -500, 500, -100, 600)        # while the player is in here, this place and its neighbours are loaded
    p.sphere('Sphere_Weights', 300, -390, 0, 90, view=0)
    p.wall_lamp('Entrance', 500, 390, 280, -90)     # finds the wall by itself
    p.lever('Lever_Weights', 990, 0, 125, 180, [(L('Row_Hall'), ACT.POWER_ON, 0.4)])
    p.go('walk', 500, 0, 0)                         # the automatic player, see StratumRouteTest.h
    RESULT = p.finish()

What a place consists of:
- Scenery (instances, meshes, lights, haze, sounds) goes into the data layer of the place and is only loaded while needed.
- Mechanisms (movers, controls, spheres, rows of lights, zones) are always loaded. What is attached to a moving thing has to go through attach().
- References between actors are written as L('label'), also to actors of other places. They are connected at the end, and again by strata_finish.py.
- Labels are unique in the whole map. Those in docs/spoilers/WORLD_PLAN.md are fixed, all others get the place in front: p.name_of('Door') -> 'Weights_Door'.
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
import joint_lib
importlib.reload(joint_lib)
import loose_lib
importlib.reload(loose_lib)
import map_lib
importlib.reload(map_lib)
import strata
importlib.reload(strata)
from map_lib import CLIP, COLD, KIT, WARM, lib, quiet

ACT = unreal.StratumControlAction
LAYERS = '/Game/Stratum/Maps/Layers'
LINKS = f'{HERE}/links'                 # written by every place: connections and route, read by strata_finish.py and strata_route.py
SCENERY = (unreal.StratumInstancedMesh, unreal.StaticMeshActor, unreal.PointLight, unreal.SpotLight, unreal.StratumAmbientSound, unreal.StratumBuilder, unreal.StratumDrifter)


# Levers with a mechanism beside them: only those that move something really heavy right where the player is. Not for lifts, lamps and doors, it would be nothing special any more
LINKED = {'Lever_Tank', 'Lever_Crane', 'Lever_Weights', 'Lever_Wind', 'Lever_Plug', 'Lever_Supply'}

# Fall zones with stairs of the way in them and a way on from every floor, see fall_zone(). Each one was walked and checked with Tools/run_drops.sh
WAY_ON = {'Fall_Hoist_Gap'}


class L(str):
    """The actor with this label, wherever it is in the map."""


def effect(target, action, delay=0.0):
    return {'struct': 'StratumControlEffect', 'target': L(target), 'action': action, 'delay': float(delay)}


def effects(rows):
    """(label, action, delay) or finished effects"""
    return [r if isinstance(r, dict) else effect(*r) for r in rows]


def encode(value):
    if isinstance(value, L):
        return {'L': str(value)}
    if isinstance(value, unreal.StratumControlAction):
        return {'A': re.search(r'\.(\w+)', str(value)).group(1)}
    if isinstance(value, dict):
        return {'S': {k: encode(v) for k, v in value.items()}}
    if isinstance(value, (list, tuple)):
        return [encode(v) for v in value]
    if isinstance(value, unreal.Vector):
        return {'V': [value.x, value.y, value.z]}
    return value


def decode(value, find):
    if isinstance(value, list):
        return [decode(v, find) for v in value]
    if isinstance(value, dict):
        if 'L' in value:
            return find(value['L'])
        if 'A' in value:
            return getattr(ACT, value['A'])
        if 'V' in value:
            return unreal.Vector(*value['V'])
        fields = {k: decode(v, find) for k, v in value['S'].items()}
        made = getattr(unreal, fields.pop('struct'))()
        for k, v in fields.items():
            made.set_editor_property(k, v)
        return made
    return value


def connect(actors, links, problems):
    """Sets everything written as L('label'). Returns what points to a label that is not in this map."""
    missing = set()

    def find(label):
        if label not in actors:
            missing.add(label)
        return actors.get(label)

    for owner, name, value in links:
        a = actors.get(owner)
        if not a:
            problems.append(f'{owner} is gone, so its {name} was not set')
            continue
        a.modify(True)
        made = decode(value, find)
        if isinstance(made, list):
            made = [v for v in made if v is not None]
        try:
            a.set_editor_property(name, made)
        except Exception as error:
            problems.append(f'{owner}.{name}: {str(error)[:160]}')
    return missing


def layer(name, problems):
    """The runtime data layer of a place. Made when it is missing."""
    path = f'{LAYERS}/DL_{name}'
    asset = lib.load_asset(path) if lib.does_asset_exist(path) else None
    if not asset:
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f'DL_{name}', LAYERS, unreal.DataLayerAsset, unreal.DataLayerFactory())
        asset.set_editor_property('data_layer_type', unreal.DataLayerType.RUNTIME)
        lib.save_loaded_asset(asset)
    sub = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    made = sub.get_data_layer_instance(asset)
    if not made:
        how = unreal.DataLayerCreationParameters()
        how.set_editor_property('data_layer_asset', asset)
        made = sub.create_data_layer_instance(how)
    if not made:
        problems.append(f'data layer {name} could not be made')
        return asset, None
    sub.set_data_layer_initial_runtime_state(made, unreal.DataLayerRuntimeState.UNLOADED)
    return asset, made


# How the lamps of a stratum hold their glass, parts of build_kit_lamps.py: the caps, what runs along the whole lamp, what lies across it, about every so many cm, and how deep that is
LAMPS = {
    'shaft': ('End', (), 'Clip', 55, 1.08),
    'works': ('End', ('Guard',), 'Hoop', 34, 1.0),
    'cisterns': ('Cap', ('Hood',), 'Band', 90, 1.08),
    'layer': ('End', (), 'Blade', 16, 1.0),
    'mist': ('Plate', ('Frame',), None, 55, 1.0),
    'planet': ('Cheek', ('Shade',), None, 55, 1.0),
}

# The form of the railings, by place. Without an entry: three bars, as in the shaft
RAILS = {'weights': 'heavy', 'wheel': 'heavy', 'outside': 'heavy', 'board': 'plate', 'line': 'light', 'drain': 'ropes', 'cistern': 'ropes', 'spiral': 'ropes', 'fans': 'ropes',
         'seam': 'plate', 'builders': 'light', 'dawn': 'cross', 'mist': 'cross', 'stacks': 'cross', 'chain': 'ropes', 'blinds': 'broad', 'rise': 'broad'}


class Place(map_lib.Map):
    def __init__(self, name, flat_parts=None, seed=None):
        info = strata.PLACES[name]
        self.place, self.info = name, info
        self.yaw = float(info['yaw'])
        self.rng = random.Random(seed if seed is not None else name)    # an own generator for each place, so a change stays in its place
        wanted = re.search(r'-PlaceMap=(\w+)', unreal.SystemLibrary.get_command_line())
        self.map_name = wanted.group(1) if wanted else strata.MAP
        super().__init__(self.map_name, f'P_{name}', flat_parts, tuple(100.0 * v for v in info['at']), None)
        self.shared = True
        self.existing = {label: a for label, a in self.existing.items() if a.actor_has_tag(self.tag)}    # not the views of other places
        self.links, self.route, self.zones, self.lamps, self.attached, self.controls = [], [], [], [], set(), []
        self.trails = {}                        # group: lamps beside the way, see on_trail()
        self.trail_power = set()                # groups that stay dark until a control gives power to <Place>_Trail_<group>
        self.cases = []                     # lamps with a case of their own, see hang_cases()
        self.trail_zones = {}                   # group: names of zones. Its lamps only shine while the player is in one of them, as in light_area(). For halls that one cannot look into from elsewhere
        self.without = {}
        self.asset, self.layer = layer(name, self.problems)
        self.scenery, self.hung = [], []
        self.floor = 0.0                        # where the automatic player stands, for go()
        self.walked = []                        # its way, for joint_lib.py. None: a part that it does not walk
        self.last_loose, self.loose_count = None, {}        # for let_loose()

    # --- Coordinates ---

    def name_of(self, name):
        return f'{self.place.capitalize()}_{name}'

    def to_map(self, x, y, z):
        return strata.to_map(self.place, x, y, z)

    def spawn(self, kind, label, folder, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, scale=None, rotation=None):
        a = math.radians(self.yaw)
        c, s = round(math.cos(a), 12), round(math.sin(a), 12)
        if rotation:
            rotation = unreal.Rotator(roll=rotation.roll, pitch=rotation.pitch, yaw=rotation.yaw + self.yaw)
        made = super().spawn(kind, label, folder, x * c - y * s, x * s + y * c, z, yaw + self.yaw, pitch, scale, rotation)
        if kind in SCENERY and label not in self.attached:
            self.scenery.append(made)
        return made

    def add(self, group, name, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1), collide=False, roll=0.0):
        if not self.let_loose(group, name, x, y, z, yaw, pitch, scale, roll):
            super().add(group, name, x, y, z, yaw, pitch, scale, collide, roll)

    def let_loose(self, group, name, x, y, z, yaw, pitch, scale, roll):
        """Cups, books, buckets and the like are no scenery: people can take them, see TWINS in loose_lib.py. True if that was one, or a part of the last one."""
        if name in loose_lib.TWIN_PARTS:
            return self.last_loose == (x, y, z)
        twins = loose_lib.TWINS.get(name)
        if not twins:
            return False
        self.last_loose = None
        if (self.place, group) in loose_lib.TWINS_STAY or roll or abs(pitch) > 10 or max(scale) - min(scale) > 0.01 or (pitch and len(twins) > 1):
            return False
        k, c, s = scale[0], math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for twin, (dx, dy, dz), turn in twins:
            short = re.sub('^SM_(Loose_)?', '', twin)
            number = self.loose_count[short] = self.loose_count.get(short, 0) + 1
            self.thing_to_take(f'Loose_{self.name_of(short)}_{number}', twin, x + k * (dx * c - dy * s), y + k * (dx * s + dy * c), z + k * dz, yaw + turn, pitch, None if k == 1 else (k, k, k))
        self.last_loose = (x, y, z)
        return True

    def rows(self, group, rows):
        """What the functions of round_place.py return."""
        for row in rows:
            self.add(group, *row)

    def rail(self, group, x0, y0, x1, y1, z, post=200):
        """A railing in the form of its stratum (RAILS). All of them are 110 high with the same invisible wall, so they feel the same."""
        form = RAILS.get(self.place)
        length = math.hypot(x1 - x0, y1 - y0)
        if not form or length < 1:
            return super().rail(group, x0, y0, x1, y1, z, post)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2

        def bar(top, wide, thick):
            self.turned(group, mx, my, z + top, length, wide, thick, yaw, collide=False)

        def posts(every, long, wide, high):
            n = max(1, round(length / every))
            for i in range(n + 1):
                self.turned(group, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z + high, long, wide, high, yaw, collide=False)
                self.rail_foot(group, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z, yaw)
            return n

        def line(u0, h0, u1, h1, thick, aside=0.0):
            """A thin one from a height at one spot of the railing to another height at another spot"""
            u, long = (u0 + u1) / 2, math.hypot(u1 - u0, h1 - h0)
            self.turned(group, x0 + ux * u - uy * aside, y0 + uy * u + ux * aside, z + (h0 + h1) / 2 + thick / 2, long, thick, thick, yaw,
                        math.degrees(math.atan2(h1 - h0, u1 - u0)), collide=False)

        if form == 'heavy':                         # iron for machines: thick bars, a plate at the feet
            bar(110, 8, 7)
            bar(66, 4, 10)
            bar(16, 1.6, 15)
            posts(170, 7, 6, 104)
        elif form == 'plate':                       # sheet metal below, open above
            bar(110, 6, 5)
            bar(64, 1.4, 50)
            posts(210, 5, 4.4, 106)
        elif form == 'ropes':                       # two steel ropes that sag between posts
            n = posts(250, 5.4, 5.4, 109)
            for i in range(n + 1):
                self.turned(group, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z + 110, 8, 8, 3, yaw, collide=False)
            bay = length / n
            for h, sag in ((101, 3.5), (55, 5.0)):
                for i in range(n):
                    line(i * bay, h, (i + 0.5) * bay, h - sag, 2.4)
                    line((i + 0.5) * bay, h - sag, (i + 1) * bay, h, 2.4)
        elif form == 'cross':                       # diagonals between two bars
            bar(110, 5, 5)
            bar(16, 4, 4)
            n = posts(200, 4, 4.4, 107)
            bay = length / n
            for i in range(n):
                line(i * bay + 3, 15, (i + 1) * bay - 3, 105, 2.4, 1.3)
                line(i * bay + 3, 105, (i + 1) * bay - 3, 15, 2.4, -1.3)
        elif form == 'light':                       # put up in a hurry: two tubes
            bar(110, 5, 5)
            bar(60, 4, 4)
            posts(230, 4.6, 4.6, 108)
        elif form == 'broad':                       # made for people who stood here and looked: a flat hand rail on blades
            bar(110, 13, 4)
            bar(95, 3, 3)
            bar(30, 3, 3)
            posts(290, 10, 2.4, 107)
        else:
            raise RuntimeError(f'no railing {form}')
        if form != 'ropes':                         # those have a cap on every post
            wide, thick = {'heavy': (8, 7), 'plate': (6, 5), 'broad': (13, 4)}.get(form, (5, 5))
            self.rail_ends(group, x0, y0, x1, y1, z + 110, wide, thick, yaw)
        self.turned(map_lib.CLIP, mx, my, z + 110, length, 10, 110, yaw)

    def ledge(self, group, side, plane, u0, u1, z, wide=360, rails=(), thick=40, every=420, ends=True):
        """A concrete ledge on a straight wall. `side`: '+x', '-x', '+y' or '-y', the way out of the wall. `plane`: x or y of the wall, `u0`, `u1`: from and to along it.
        `rails`: parts (from, to) with a railing. It rests on corbels and has a curb, so that it doesn't read as a plain box."""
        out = 1 if side[0] == '+' else -1
        turned = side[1] == 'y'

        def box(a0, a1, d0, d1, low, high, collide=True):
            d0, d1 = sorted((plane + out * d0, plane + out * d1))
            if turned:
                self.block(group, a0, a1, d0, d1, low, high, collide)
            else:
                self.block(group, d0, d1, a0, a1, low, high, collide)

        box(u0, u1, -20, wide, z - thick, z)
        box(u0 + 6, u1 - 6, wide - 52, wide - 14, z - thick - 34, z - thick + 1)        # a beam below the edge
        n = max(1, round((u1 - u0 - 80) / every))
        for i in range(n + 1):
            u = (u0 + u1) / 2 if n == 0 else u0 + 40 + (u1 - u0 - 80) * i / n
            box(u - 22, u + 22, -10, wide - 60, z - thick - 60, z - thick + 1, False)
            box(u - 17, u + 17, -10, wide * 0.55, z - thick - 118, z - thick - 59, False)
            box(u - 12, u + 12, -10, wide * 0.25, z - thick - 190, z - thick - 117, False)
        for a, b in rails:
            d = plane + out * (wide - 9)
            self.rail(f'{group}/Rail', *((a, d, b, d) if turned else (d, a, d, b)), z)

    def cut_block(self, group, inside, width, deep, z0, z1, along='x'):
        """Cuts a slit or window into the unturned SM_Block of `group` that contains the point `inside`: the block is replaced by the four around the hole."""
        rows = self.batches[(group, 'SM_Block', True)]
        for i, (x, y, z, yaw, pitch, roll, s) in enumerate(rows):
            half = [50 * v for v in s]
            if abs((yaw + 45) % 90 - 45) < 0.01 and not pitch and not roll:
                if round(yaw / 90) % 2:
                    half[0], half[1] = half[1], half[0]
                if all(abs(v - m) <= h for v, m, h in zip(inside, (x, y, z), half)):
                    break
        else:
            self.problems.append(f'no block of {group} at {inside} to cut a hole into')
            return
        rows.pop(i)
        x0, x1, y0, y1, low, high = x - half[0], x + half[0], y - half[1], y + half[1], z - half[2], z + half[2]
        if along == 'x':
            a, b = inside[0] - width / 2, inside[0] + width / 2
            for box in ((x0, a, y0, y1, low, high), (b, x1, y0, y1, low, high), (a, b, y0, y1, low, z0), (a, b, y0, y1, z1, high)):
                self.block(group, *box)
        else:
            a, b = inside[1] - width / 2, inside[1] + width / 2
            for box in ((x0, x1, y0, a, low, high), (x0, x1, b, y1, low, high), (x0, x1, a, b, low, z0), (x0, x1, a, b, z1, high)):
                self.block(group, *box)

    # --- Connections ---

    def link(self, owner, **values):
        """Properties that contain L('label'), set once everything is there."""
        if owner in self.scenery:               # what points to a mechanism has to be loaded as long as that one
            self.scenery.remove(owner)
        for name, value in values.items():
            self.links.append([owner if isinstance(owner, str) else owner.get_actor_label(), name, encode(value)])

    def attach(self, a, mover, part='moving_mesh'):
        """Hangs an actor on something that moves. It is always loaded then, like the mover. `mover`: the actor. Call it right after making `a`."""
        a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.root_component.attach_to(mover.get_editor_property(part), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
        if a in self.scenery:
            self.scenery.remove(a)
        self.hung.append(a)
        return a

    # --- Where the player is ---

    def zone_box(self, kind, label, folder, x0, x1, y0, y1, z0, z1):
        a = self.spawn(kind, label, f'{self.tag}/{folder}', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        a.set_editor_property('extent', unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
        return a

    def here(self, x0, x1, y0, y1, z0, z1, name='', without=()):
        """While the player is in one of these boxes, this place is loaded together with those of strata.needed_in(). They also name the part for the playtest summary.
        All boxes together have to cover every spot where one can stand, fall or be brought back to, also the first meters of the next place."""
        label = f'Here_{self.place}_{len(self.zones)}'
        a = self.zone_box(unreal.StratumZone, label, 'Zones', x0, x1, y0, y1, z0, z1)
        a.set_editor_property('zone_name', name or self.place)
        self.zones.append(label)
        if without:                                 # places that strata.needed_in() names, but that would be in the way when looked at from here
            self.without[label] = list(without)
        return a

    def mood(self, label, x0, x1, y0, y1, z0, z1, like=None, blend=3.0, priority=0, fog_z=0.0, **more):
        """Mist and light from everywhere while the player is in this box. `like`: a name from strata.MOODS, else that of the place. `more` overrides single values.
        `fog_z`: height, in the coordinates of the place, where the mist is thickest."""
        a = self.zone_box(unreal.StratumMood, f'Mood_{self.place}_{label}', 'Zones', x0, x1, y0, y1, z0, z1)
        name = like or self.info['mood']
        values = {**strata.MOODS[name], **strata.AIR[name], **more}
        values['dust_drift'] = unreal.Vector(*(float(v) for v in values['dust_drift']))
        for key in ('fog_color', 'fog_glow', 'dust_color'):
            values[key] = unreal.LinearColor(*values[key], 1)
        for key in ('ambient_color', 'sun_color'):
            r, g, b = values[key]
            values[key] = unreal.Color(r=r, g=g, b=b, a=255)
        self.put(a, blend_time=float(blend), priority=int(priority), **{k: (float(v) if isinstance(v, (int, float)) else v) for k, v in values.items()})
        self.put(a, fog_height_offset=float(fog_z - (z0 + z1) / 2))
        return a

    def fall_zone(self, label, x0, x1, y0, y1, z0, z1, back, yaw, no_way_out=None, only_own_place=False, water=None):
        """A fall in this box leads to `back` (x, y, floor), looking along `yaw`, and not to the last sphere.
        `no_way_out`: nothing deeper than 2.5 m is survived in here, because one might never get out again. False: a jump down is a jump, up to 7 m as everywhere else. Only if every floor
        in the box leads on, also what is invisible or moves. Left out: False for those in WAY_ON, True for all others.
        `only_own_place`: never to a sphere or a ledge that is near, because those can be behind a closed gate or under water.
        `water`: the label of what floats on the surface in this box. Whoever falls into it hears that."""
        a = self.zone_box(unreal.StratumFallZone, label, 'Zones', x0, x1, y0, y1, z0, z1)
        self.put(a, return_location=unreal.Vector(*self.to_map(*back)), return_yaw=yaw + self.yaw, no_way_out=label not in WAY_ON if no_way_out is None else no_way_out,
                 only_own_place=only_own_place)
        if water:
            self.link(a, water=L(water))
        return a

    def ring_of_blocks(self, group, x, y, top, radius, wide, thick, n, skip=None, collide=False, first=0.0):
        """A hoop of `n` straight blocks around a point, `wide` along the radius. `radius`: its middle. Every second one is a little thicker, so their faces don't flicker
        where they overlap. `skip(angle)`: True leaves this one out."""
        long = 2 * (radius + wide / 2) * math.tan(math.pi / n)
        for i in range(n):
            a = first + 360 / n * (i + 0.5)
            if not (skip and skip(a)):
                e = 0.7 * (i % 2)
                self.turned(group, x + radius * math.cos(math.radians(a)), y + radius * math.sin(math.radians(a)), top + e, wide + 2 * e, long, thick + 2 * e, a, collide=collide)

    # --- Lamps that find what they are fixed to ---

    def wall_lamp(self, label, x, y, z, out, intensity=12, radius=1300, length=160, gap=0, color=WARM, light=True, dead=False, shadows=False, high=1.0, glow=0, slope=0.0, lean=0.0, bare=False,
                  trail=None, reach=700, air=None, shine=None):
        """A strip of light on a wall. `out`: the direction from the wall towards the lamp. x and y may be up to 4 m away from the wall, it is found by a ray.
        `gap`: cm between wall and lamp, with brackets. `slope`: turns the strip along the wall, 90 is upright. `lean`: how far the wall looks up, in degrees, or the
        lamp would stand in it with one edge and off it with the other. Without a `label` it gets no real light.
        `bare`: nothing covers its sides, for lamps on something round that one also sees from beside it.
        `trail`, `reach`, `air`: a lamp beside the way that is dark until the player comes, see on_trail(). `shine`: where its light is, if not
        30 cm in front of the glass: one so close to the wall only grazes what is on it."""
        self.lamps.append(dict(kind='wall', bare=bare, label=label, at=(x, y, z), out=out, intensity=intensity, radius=radius, length=length, gap=gap, color=color,
                               light=light and not dead, dead=dead, shadows=shadows, high=high, glow=glow, slope=slope, lean=lean, trail=trail, reach=reach, air=air, shine=shine))

    def ceiling_lamp(self, label, x, y, z, yaw=0.0, intensity=9, radius=1100, length=140, gap=0, color=WARM, light=True, dead=False, shadows=False, wide=1.0, glow=0,
                     trail=None, reach=700, air=None):
        """A strip below a ceiling up to 10 m above z. `yaw`: across its length. `gap`: hangs that much lower on two rods."""
        self.lamps.append(dict(kind='ceiling', label=label, at=(x, y, z), out=yaw, intensity=intensity, radius=radius, length=length, gap=gap, color=color,
                               light=light and not dead, dead=dead, shadows=shadows, high=wide, glow=glow, slope=0.0, lean=0.0, trail=trail, reach=reach, air=air))

    def on_trail(self, label, mesh, at, light, intensity, radius, yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1), shadows=False, trail=True, reach=700, air=None):
        """An orange lamp beside the way (AStratumTrail): dark until the player is closer than `reach` and sees it, then it stays on for good. So they leave a trail of light behind them.
        `mesh`: its glass, SM_Lamp_Trail or SM_Lamp_Trail_Cage. `at`: where that is, `light`: where its light is. `trail`: True, or the name of a hall, then it gets an actor of its own,
        <Place>_Trail_<hall>, for only_from() in shaft_look.py. `air`: (size, cm from the glass) of the lit air around it."""
        if not label or any(label == row['label'] for rows in self.trails.values() for row in rows):
            self.problems.append(f'a lamp of the trail at {[round(v) for v in at]} needs a name of its own, not {label}')
        self.trails.setdefault('' if trail is True else trail, []).append(dict(
            label=label, mesh=mesh, at=at, light=light, intensity=intensity * 0.45, radius=radius, turn=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=scale,     # 0.45: as in lamp()
            shadows=shadows, reach=reach, air=air))

    def lay_trails(self):
        for group, rows in self.trails.items():
            first = rows[0]['at']
            a = self.spawn(unreal.StratumTrail, self.name_of(f'Trail_{group}' if group else 'Trail'), f'{self.tag}/Light', *first)
            meshes = sorted({row['mesh'] for row in rows})
            lamps = []
            for row in rows:
                at, light = ([row[key][k] - first[k] for k in range(3)] for key in ('at', 'light'))
                lamp = unreal.StratumTrailLamp()
                values = dict(name=self.name_of(row['label']), mesh=meshes.index(row['mesh']), glass=unreal.Transform(location=at, rotation=row['turn'], scale=row['scale']),
                              light=unreal.Vector(*light), intensity=float(row['intensity']), radius=float(row['radius']), shadows=row['shadows'], reach=float(row['reach']))
                if row['air']:
                    size, away = row['air']
                    long = math.dist(at, light)
                    values |= dict(haze=unreal.Vector(size * 0.7, size * 0.7, size * 0.5), haze_at=unreal.Vector(*(at[k] + (light[k] - at[k]) / long * away - (12 if k == 2 else 0) for k in range(3))))
                for key, value in values.items():
                    lamp.set_editor_property(key, value)
                lamps.append(lamp)
            self.put(a, meshes=[self.mesh(name) for name in meshes], lamps=lamps, haze_mesh=lib.load_asset('/Engine/BasicShapes/Sphere'), haze_material=lib.load_asset(f'{KIT}/M_Haze'), needs_power=group in self.trail_power)
            a.tags = [*a.tags, f'Trail_{self.place}']           # it goes and comes with the place, see areas()
            if group in self.trail_zones:
                self.light_area(a, self.trail_zones[group])

    def bracket_lamp(self, group, label, x, y, z, yaw, reach, intensity, radius, color=WARM, shadows=False, trail=None, near=700, air=None):
        """A lamp in a cage under an arm of `reach` cm. x, y, z: where the plate sits on the wall, `yaw` points out of it. `trail`, `near`, `air`: as `trail`, `reach`, `air` of on_trail()."""
        import round_place
        rows, at = round_place.bracket_lamp(x, y, z, yaw, reach)
        for row in rows:
            if row[0] != 'SM_Lamp_Cage_Glow' or not trail and color == WARM:
                self.add(group, *row)
            elif trail:
                self.on_trail(label, 'SM_Lamp_Trail_Cage', row[1:4], at, intensity, radius, row[4], row[5], shadows=shadows, trail=trail, reach=near, air=air)
            else:
                self.add(group, 'SM_Lamp_Cage_Cold', *row[1:])
        return None if trail else self.lamp(self.name_of(label), *at, intensity, radius, shadows, yaw, color, strip=0)

    def post_lamp(self, label, x, y, floor, yaw=0.0, intensity=16, radius=1300, height=230, color=WARM, glow=0, shadows=False, trail=None, reach=700, air=None):
        """A lamp on a pole that stands on the floor."""
        a = math.radians(yaw)
        # The bar over the strip is the trough here
        self.housing((x, y, floor + height + 25 + 9.5), (0, 0, -1), (-math.sin(a), math.cos(a), 0), yaw, 140, 0.5, 0, 0.0, -90.0, tray=False)
        if trail:
            top = floor + height + 25
            self.turned('Light/Posts', x, y, top + 15, 9, 9, height + 40, yaw)              # as in lamp()
            self.turned('Light/Posts', x, y, top + 15, 16, 150, 8, yaw, collide=False)
            self.on_trail(label, 'SM_Lamp_Trail', (x, y, top), (x, y, top - 25), intensity, radius, yaw, -90.0, scale=(1.2, 0.35, 0.5), shadows=shadows, trail=trail, reach=reach, air=air)
            return None
        return self.lamp(self.name_of(label), x, y, floor + height, intensity, radius, shadows, yaw, color, glow, 140, height)

    def light_row(self, label, lamps, fix='wall', length=160, high=0.7, dead=True, housed=False, **more):
        """Lamps that come on one after another. Dark until a control gives power. lamps: (x, y, z, yaw), with `gap` and `lean` of wall_lamp() behind it if needed.
        `fix`: 'wall' or 'ceiling' finds the surface as above, None leaves them where they are (then something has to hold them, `housed` gives them a housing there).
        `more`: interval, thud, power_sound, max_lights, light_intensity, light_radius, light_color"""
        x0, y0, z0 = lamps[0][:3]
        r = self.spawn(unreal.StratumLightRow, label, f'{self.tag}/Light', x0, y0, z0)
        r.set_editor_property('lamp_mesh', self.mesh('SM_LightStrip' if more.pop('cold', False) else 'SM_LightStrip_Warm'))
        self.put(r, **{k: float(v) if k in ('interval', 'light_intensity', 'light_radius') else v for k, v in more.items()})
        self.lamps.append(dict(kind='row', actor=r, label=label, lamps=[(*v, 0, 0)[:6] for v in lamps], fix=fix, length=length, high=high, dead=dead, housed=housed))
        return r

    def thread(self, name, row=None, dead=(), lit=(), start=None, **more):
        """The piece of the line (docs/spoilers/REASON.md) that build_kit_thread.py makes for a place, with its brackets and bulbs. `row`: label of a light row that makes it live when a control
        gives it power. `dead`: numbers of bulbs that stay dark, `lit`: those that glow from the beginning. `start`: the point it wakes from, without it the first bulb.
        `more`: interval, power_sound, ..."""
        import build_kit_thread as kit
        route = kit.route(name)
        self.add('Thread', f'SM_Thread_{name}', 0, 0, 0)
        self.add('Thread', f'SM_Thread_{name}_Stripe', 0, 0, 0)
        glows, k = [], route['scale']
        for i, (x, y, z, out, along) in enumerate(route['holders']):
            a = math.radians(out)
            o = unreal.Vector(math.cos(a), math.sin(a), 0)
            f = unreal.Vector(*along)
            if o.cross(f).z > 0:                                # the bulb belongs on top
                f = f * -1.0
            turn = unreal.MathLibrary.make_rot_from_xy(f, o)
            at = dict(yaw=turn.yaw, pitch=turn.pitch, roll=turn.roll, scale=(k, k, k))
            self.add('Thread/Holders', 'SM_Thread_Holder', x, y, z, **at)
            self.add('Thread/Holders', 'SM_Thread_Glow' if i in lit else 'SM_Thread_Glass', x, y, z, **at)
            if i not in dead and i not in lit:
                glows.append(((x, y, z), turn))
        for x, y, z, yaw, pitch in route['cuts']:
            self.add('Thread/Holders', 'SM_Thread_End', x, y, z, yaw=yaw, pitch=pitch, scale=(k, k, k))
        if not row:
            return None
        if start:
            glows.sort(key=lambda g: math.dist(g[0], start))
        first = glows[0][0]
        r = self.spawn(unreal.StratumLightRow, row, f'{self.tag}/Light', *first)
        self.put(r, **{'lamp_mesh': self.mesh('SM_Thread_Glow'), 'interval': 0.35, 'thud': False, 'max_lights': 0, **more,
                       'lamps': [unreal.Transform(location=[q[j] - first[j] for j in range(3)], rotation=turn, scale=[k, k, k]) for q, turn in glows]})
        return r

    def solid(self, on, changed=[]):
        """Everything of this place gets a collision for the rays of the lamps, and loses it again. Nothing of this is saved."""
        if on:
            # Meshes are compiled in the background after loading and have no collision until then. Asking for their size waits for it
            meshes = {c.static_mesh for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
                      for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.static_mesh}
            for mesh in meshes:
                unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_number_verts(mesh, 0)
            for a in self.scenery + self.hung:
                c = a.get_component_by_class(unreal.StaticMeshComponent)
                used = c.static_mesh if c else None
                if not used or a.get_actor_label().startswith('Haze_') or str(c.get_collision_profile_name()) not in ('NoCollision', 'HandOnly'):
                    continue
                if any(s in used.get_name() for s in ('Steam', 'Dust', 'Sparks', 'Drops', 'Sphere', 'Far_', *(() if a in self.hung else ('LightStrip',)))):     # plates of buttons are made of dead strips
                    continue
                changed.append((c, c.get_collision_profile_name()))
                c.set_collision_profile_name('NoCollision')         # instances keep the collision they were made with, so it has to go away first
                c.set_collision_profile_name('BlockAll')
        else:
            for c, profile in changed:
                c.set_collision_profile_name('NoCollision')
                c.set_collision_profile_name(profile)
            changed.clear()

    def ray(self, start, end, ignore=()):
        """Distance to the first surface between two points of the place, or None."""
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*self.to_map(*start)), unreal.Vector(*self.to_map(*end)), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                     True, list(ignore), unreal.DrawDebugTrace.NONE, True)
        return hit.to_tuple()[3] if hit else None

    def hang_cases(self):
        """`self.cases`: lamps with a case of their own, (x, y, z, yaw). In front of an opening there is no wall behind them, then two rods hold them from what is above."""
        own = [a for a in self.scenery if 'Lamp_Case' in str(a.get_actor_label())] + [a for a in self.actors.get_all_level_actors() if isinstance(a, unreal.StratumLightRow)]
        for x, y, z, yaw in self.cases:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            spots = [(x - 18 * c - side * s, y - 18 * s + side * c) for side in (-66, 66)]
            if all(self.ray((u, v, z + up), (u - 16 * c, v - 16 * s, z + up), own) is not None for u, v in spots for up in (-12, 12)):
                continue
            for u, v in spots:
                far = self.ray((u, v, z + 20), (u, v, z + 170), own)
                if far is None:
                    if self.ray((u, v, z), (u - 16 * c, v - 16 * s, z), own) is None:
                        self.problems.append(f'a lamp at {[round(q) for q in (x, y, z)]} has nothing behind or above it')
                elif far > 3:
                    self.add('Light/Holders', 'SM_Block', u, v, z + 20 + far / 2, yaw=yaw, scale=(0.03, 0.03, far / 100 + 0.02))

    def hold(self, name, at, out, length, slope=0.0, upwards=False, lean=0.0):
        """Where the surface behind a lamp is, measured against `out` every 20 cm along the lamp, so that no rib goes through it. The closest one counts, so nothing ends up in the wall. If there is a rib,
        an edge or an opening, the lamp moves along the wall to the next even spot, up to 180 cm."""
        a, t = math.radians(out), math.radians(lean)
        o = (0.0, 0.0, -1.0) if upwards else (math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t))        # away from the surface
        s = math.radians(slope)
        along = (-math.sin(a) * math.cos(s), math.cos(a) * math.cos(s), -math.sin(s))       # a positive roll lowers the end at +Y
        before, behind = (0.0, 1000.0) if upwards else (120.0, 420.0)

        def measure(shift):
            found = []
            n = max(4, math.ceil(length / 20))
            for t in (0.0, *(i / n - 0.5 for i in range(n + 1))):
                q = [at[k] + along[k] * (length * t + shift) for k in range(3)]
                d = self.ray([q[k] + o[k] * before for k in range(3)], [q[k] - o[k] * behind for k in range(3)])
                found.append(None if d is None else before - d)         # positive: the surface is in front of `at`
            return found

        best = None
        for shift in (0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180, -180):
            found = measure(shift)
            if None in found:
                continue
            uneven = max(found) - min(found)
            if best is None or uneven < best[0] - 4:
                best = (uneven, shift, found)
            if uneven < 12:
                break
        if not best:
            self.problems.append(f'{name}: nothing to fix it to at {[round(v) for v in at]}')
            return None
        uneven, shift, found = best
        if uneven > 45:
            self.problems.append(f'{name}: reaches over an edge at {[round(v) for v in at]}, surface at {[round(v) for v in found]}')
        near = max(found)
        return [at[k] + along[k] * shift + o[k] * near for k in range(3)], o, uneven

    def fit_controls(self):
        """Levers, buttons and wheels sit on the real surface: out of a wall that would swallow their plate. Those in front of nothing are reported."""
        for a, label, at, yaw, plate in self.controls:
            if not plate:
                continue
            t = math.radians(yaw)
            o, along = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
            found = []
            for side, up in ((0, 0), (-9, -13), (9, -13), (-9, 13), (9, 13), (0, 19), (0, -19)):
                q = (at[0] + along[0] * side, at[1] + along[1] * side, at[2] + up)
                d = self.ray((q[0] + o[0] * 40, q[1] + o[1] * 40, q[2]), (q[0] - o[0] * 30, q[1] - o[1] * 30, q[2]), [a, *a.get_attached_actors()])
                found.append(None if d is None else 40 - d)              # positive: the surface is in front of the plate
            near = max((d for d in found if d is not None), default=None)
            if near is None or near < -4:
                self.problems.append(f'{label}: nothing behind it, surface at {[d if d is None else round(d, 1) for d in found]}')
            elif near > 1:
                x, y, z = (at[0] + o[0] * near, at[1] + o[1] * near, at[2])
                a.set_actor_location(unreal.Vector(*self.to_map(x, y, z)), False, False)
                unreal.log(f'{label}: moved {near:.1f} cm out of the wall, surface at {[d if d is None else round(d, 1) for d in found]}')
                if near > 20:
                    self.problems.append(f'{label}: {near:.0f} cm of wall in front of it')

    def place_lamps(self):
        for d in self.lamps:
            if d['kind'] == 'row':
                self.place_row(d)
                continue
            label, length = d['label'], d['length']
            found = self.hold(label or 'lamp', d['at'], d['out'], length, d['slope'], d['kind'] == 'ceiling', d['lean'])
            if not found:
                continue
            at, o, uneven = found
            mesh = None if d['trail'] else 'SM_LightStrip_Dead' if d['dead'] else 'SM_LightStrip_Warm' if d['color'] == WARM else 'SM_LightStrip'
            place = self.strip(mesh, at, o, d['out'], length, d['high'], max(d['gap'], 0), d['kind'] == 'ceiling', d['slope'], uneven, d['color'] == WARM or d['color'] == COLD, d['lean'], d.get('bare', False))
            if d['trail']:
                ceiling = d['kind'] == 'ceiling'
                turn = dict(yaw=d['out'], pitch=-90.0, scale=(1.2, length / 400, d['high'] / 2)) if ceiling else dict(yaw=d['out'], pitch=d['lean'], roll=d['slope'], scale=(1, length / 400, d['high']))
                self.on_trail(label, 'SM_Lamp_Trail', place, d.get('shine') or [place[k] + o[k] * 30 for k in range(3)], d['intensity'] if d['light'] else 0, d['radius'], **turn,
                              shadows=d['shadows'], trail=d['trail'], reach=d['reach'], air=d['air'])
            elif d['light'] and label:
                away = 30 if d['kind'] == 'ceiling' else 28
                self.lamp(self.name_of(label), *(place[k] + o[k] * away for k in range(3)), d['intensity'], d['radius'], d['shadows'], d['out'], d['color'], d['glow'], 0)

    def strip(self, mesh, at, o, out, length, high, gap, ceiling, slope=0.0, uneven=0.0, glowing=True, lean=0.0, bare=False):
        """One strip at a surface, and what holds it. Returns its middle. Without a `mesh` only what holds it."""
        half = 12 * 0.6 if ceiling else 6
        away = gap + half + 1.5
        q = [at[k] + o[k] * away for k in range(3)]
        if ceiling and mesh:
            self.add('Light', mesh, *q, yaw=out, scale=(high, length / 400, 0.6))
        elif mesh:
            self.add('Light', mesh, *q, yaw=out, pitch=lean, roll=slope, scale=(1, length / 400, high))
        a, s = math.radians(out), math.radians(slope)
        along = (-math.sin(a) * math.cos(s), math.cos(a) * math.cos(s), -math.sin(s))       # a positive roll lowers the end at +Y
        self.housing(at, o, along, out, length, high / 2 if ceiling else high, gap, slope, -90.0 if ceiling else lean, tray=not bare)
        if gap > 4 or uneven > 6:
            deep = gap + uneven + 3
            for t in (-0.32, 0.32):
                e = [at[k] + along[k] * length * t + o[k] * (gap - deep / 2 + 1) for k in range(3)]
                if ceiling:
                    self.add('Light/Holders', 'SM_Block', *e, yaw=out, scale=(0.03, 0.03, deep / 100))
                else:
                    self.add('Light/Holders', 'SM_Block', *e, yaw=out, pitch=lean, scale=(deep / 100, 0.05, 0.05))
        return q

    def housing(self, at, o, along, out, length, high, gap, slope=0.0, pitch=0.0, tray=True):
        """What a strip of light sits in: a trough, two caps and something over the glass, so that it is a lamp and not a glowing box. Every stratum has its own, see LAMPS and
        build_kit_lamps.py."""
        import surface_lib
        ends, long, over, every, deep = LAMPS.get(surface_lib.stratum_of(self.place), LAMPS['shaft'])
        if not tray:            # on a pole one sees it from behind and from far away: nothing may cover its sides, or it looks switched off
            ends, long, over = 'End' if ends == 'Cheek' else ends, tuple(n for n in long if n not in ('Frame', 'Shade')), over or 'Clip'
        def part(name, t, wide=1.0, deep=1.0):
            self.add('Light/Holders', f'SM_Lamp_{name}', *(at[k] + along[k] * t + o[k] * gap for k in range(3)), yaw=out, pitch=pitch, roll=slope, scale=(deep, wide, high + 0.05))

        if tray:
            part('Tray', 0, (length + 5) / 100)
        for side in (-1, 1):
            part(ends, side * (length / 2 + 4.7))
        for name in long:
            if name != 'Hood' or tray and pitch > -45:      # under a ceiling nothing drips on it
                part(name, 0, length / 100, 1.08)
        panes = max(2, round(length / every))
        for i in range(1, panes) if over else ():
            part(over, length * (i / panes - 0.5), 1.0, deep)

    def place_row(self, d):
        r, (x0, y0, z0) = d['actor'], d['lamps'][0][:3]
        placed = []
        for x, y, z, yaw, gap, lean in d['lamps']:
            ceiling = d['fix'] == 'ceiling'
            if d['fix']:
                found = self.hold(d['label'], (x, y, z), yaw, d['length'], 0.0, ceiling, lean)
                if not found:
                    continue
                at, o, uneven = found
            else:
                a = math.radians(yaw)
                at, o, uneven = (x, y, z), (math.cos(a), math.sin(a), 0.0), 0.0
            if d['dead']:
                q = self.strip('SM_LightStrip_Dead', at, o, yaw, d['length'], d['high'], gap, ceiling, 0.0, uneven, lean=lean)
            else:
                q = [at[k] + o[k] * (gap + 8) for k in range(3)]
                if d.get('housed'):
                    self.housing(at, o, (-o[1], o[0], 0.0), yaw, d['length'], d['high'], gap)
            # The lamp that glows lies around the dead one, a little larger
            placed.append(unreal.Transform(location=[q[0] - x0, q[1] - y0, q[2] - z0], rotation=unreal.Rotator(pitch=lean, yaw=yaw),
                                           scale=[d['high'] + 0.06, d['length'] / 400 + 0.01, 0.66] if ceiling else [1.12, d['length'] / 400 + 0.01, d['high'] + 0.06]))
        r.set_editor_property('lamps', placed)

    def leaver(self, label, mesh, x, y, z, yaw, travel, speed, acceleration=60.0, **more):
        """Something in the distance that waits for POWER_ON, then goes away for good by `travel` (in the coordinates of the place). Always loaded, so that it stays gone."""
        t = math.radians(-yaw)
        dx, dy, dz = travel
        a = self.drifter(label, mesh, x, y, z, yaw, travel=(dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t), dz), speed=speed)
        if a in self.scenery:
            self.scenery.remove(a)
        self.put(a, leaves=True, leave_acceleration=float(acceleration), **more)
        return a

    def far_sound(self, a, label):
        """What moves far away gets its sound from the table in strata.py."""
        if label in strata.FAR_SOUNDS:
            loop, volume, radius = strata.FAR_SOUNDS[label]
            self.put(a, loop_sound=loop, loop_volume=float(volume), loop_radius=radius * 100.0)

    # --- Mechanisms ---

    SOUNDS = {
        'door': dict(loop_sound='Door_Loop', start_sound='None', stop_sound='Door_Stop', sound_radius=1500.0),
        'lift': dict(loop_sound='Lift_Loop', start_sound='Lift_Start', stop_sound='Lift_Stop', sound_radius=3000.0),
        'weight': dict(loop_sound='Weight_Loop', start_sound='Weight_Start', stop_sound='Weight_Stop', sound_radius=4500.0),
        'cells': dict(loop_sound='Weight_Loop', start_sound='Cells_Move_Start', stop_sound='Cells_Move_Stop', sound_radius=6000.0),
        'cabin': dict(loop_sound='Cable_Car_Loop', start_sound='Lift_Start', stop_sound='Lift_Stop', sound_radius=2500.0),
        'wheel': dict(loop_sound='Wheel_Loop', start_sound='None', stop_sound='None', sound_radius=8000.0),
        'fan': dict(loop_sound='Fan_Loop', start_sound='None', stop_sound='None', sound_radius=6000.0),
        'blinds': dict(loop_sound='Blinds_Loop', start_sound='None', stop_sound='Blinds_Clack', sound_radius=6000.0),
    }

    def mover(self, label, mesh, x, y, z, offset, speed, yaw=0.0, sounds='lift', scale=None, **more):
        """Something that moves from here by `offset` (in the coordinates of the place). `more`: powered, acceleration, slow_parts [(from, to, speed)], cycle_pause, cycle_shift, ..."""
        a = self.spawn(unreal.StratumMover, label, f'{self.tag}/Mechanisms', x, y, z, yaw)
        leaf = a.get_editor_property('moving_mesh')
        leaf.set_static_mesh(self.mesh(mesh))
        leaf.set_relative_scale3d(unreal.Vector(*(scale or (1, 1, 1))))
        t = math.radians(-yaw)
        dx, dy, dz = offset
        slow = []
        for start, end, pace in more.pop('slow_parts', ()):
            part = unreal.StratumSlowPart()
            for key, value in (('from', start), ('to', end), ('speed', pace)):
                part.set_editor_property(key, float(value))
            slow.append(part)
        self.put(a, end_offset=unreal.Vector(dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t), dz), speed=float(speed), slow_parts=slow,
                 **{**self.SOUNDS.get(sounds, {}), **more})
        return a

    def door(self, label, x, y, z, yaw=0.0, width=240, height=260, slide='up', opens='auto', areas=None, needs=None, stays=False, reach=450):
        """A door in a wall. `yaw`: through it. It slides into the wall above or to the 'left' or 'right', which has to hide it.
        opens='auto': by itself when the player comes and the places on both sides are loaded, `needs`: L(a control) that has to be used before.
        opens='control': by a lever or button, or never."""
        side = {'up': (0, 0, height - 4), 'left': (0, -(width - 4), 0), 'right': (0, width - 4, 0)}[slide]
        t = math.radians(yaw)
        offset = side[0] * math.cos(t) - side[1] * math.sin(t), side[0] * math.sin(t) + side[1] * math.cos(t), side[2]
        d = self.mover(label, 'SM_Door', x, y, z, offset, 170, yaw, 'door', (1, (width + 8) / 300, (height + 6) / 350))
        if opens == 'auto':
            c, s = abs(round(math.cos(t), 6)), abs(round(math.sin(t), 6))
            hx, hy = c * reach + s * (width / 2 + 200), s * reach + c * (width / 2 + 200)
            near = self.zone_box(unreal.StratumZone, f'Near_{label}', 'Zones', x - hx, x + hx, y - hy, y + hy, z - 60, z + height + 100)
            near.set_editor_property('zone_name', self.place)
            keeper = self.spawn(unreal.StratumLoadDoor, f'Keeper_{label}', f'{self.tag}/Mechanisms', x, y, z)
            self.put(keeper, stays_open=stays)
            self.link(keeper, door=L(label), approach=[L(f'Near_{label}')], areas=[L(f'Area_{n}') for n in (areas or [self.place])], **({'needs': needs} if needs else {}))
        return d

    def control(self, kind, label, x, y, z, yaw, rows, **more):
        """`rows`: effects as (L(label), action, delay)"""
        a = self.spawn(kind, label, f'{self.tag}/Mechanisms', x, y, z, yaw)
        self.put(a, **more)
        self.link(a, effects=effects(rows))
        self.controls.append((a, label, (x, y, z), yaw, not more.get('pull_down')))
        return a

    def styled(self, name):
        """A control in the look of the stratum, see build_kit_controls.py. The shaft has the names without an ending."""
        import surface_lib
        stratum = surface_lib.stratum_of(self.place)
        return name if stratum == 'shaft' else f'{name}_{stratum.capitalize()}'

    def stand(self, group, x, y, floor, yaw, top=154, sunk=0, cable=None, wide=42):
        """What a control in the middle of a room hangs on: a plate of steel on two legs with braces, a box between them, and a cable that goes into the floor.
        (x, y): the front of the plate, where the control sits. `yaw` as for the control. `sunk`: how far the legs go below `floor`. `cable`: direction in which the cable
        leaves along the floor, relative to `yaw`, and how far. One sees past it and through it."""
        group = f'{group}/Iron'            # dark iron in every stratum, see flush()
        def bar(back, aside, high, deep, broad, tall, pitch=0.0):
            """`back`: middle, behind the front of the plate. `high`: its middle above the floor"""
            a = math.radians(yaw)
            self.add(group, 'SM_Bar', x - back * math.cos(a) - aside * math.sin(a), y - back * math.sin(a) + aside * math.cos(a), floor + high, yaw=yaw, pitch=pitch,
                     scale=(deep / 100, broad / 100, tall / 100))

        low = top - 66
        a = math.radians(yaw)
        self.add(group, 'SM_Bar', x - 1.5 * math.cos(a), y - 1.5 * math.sin(a), floor + (low + top) / 2, yaw=yaw, scale=(0.03, wide / 100, (top - low) / 100), collide=True)
        for s in (-1, 1):
            side = s * (wide / 2 - 7)
            bar(6.5, side, (top - 6 - sunk) / 2, 7, 5, top - 6 + sunk)
            bar(7, side, 3 - sunk, 15, 13, 6)
            run, rise = 34, low - 12                                       # the brace, from the floor behind to right below the plate
            bar(8 + run / 2, side, 6 + rise / 2, 4, 3.6, math.hypot(run, rise), pitch=-math.degrees(math.atan2(run, rise)))
            bar(8 + run, side, 3 - sunk, 12, 11, 6)
        bar(8, 0, low - 16, 9, wide - 20, 26)                              # where the wires come together
        bar(8 + 34, 0, 9, 4, wide - 14, 4)
        bar(9, 4, (low - 28 - sunk) / 2, 3, 3, low - 28 + sunk)
        if cable:
            turn, long = cable
            b = math.radians(yaw + turn)
            self.add(group, 'SM_Bar', x - 9 * math.cos(a) - 4 * math.sin(a) + long / 2 * math.cos(b), y - 9 * math.sin(a) + 4 * math.cos(a) + long / 2 * math.sin(b), floor + 1.5,
                     yaw=yaw + turn, scale=(long / 100, 0.034, 0.034))
        self.turned(map_lib.CLIP, x - 26 * math.cos(a), y - 26 * math.sin(a), floor + top, 46, wide + 6, top + sunk, yaw)

    def duct(self, group, x0, y0, x1, y1, z, wide=57, missing=0.11):
        """A duct for cables in a floor, between two points: two rails and covers of steel. Somebody took some of the covers off to follow the cables. For large empty floors.
        It is flat enough to walk over and has no collision."""
        r = random.Random(f'duct {x0:.0f} {y0:.0f} {x1:.0f} {y1:.0f}')     # its own, so nothing else in the place changes
        long, turn = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
        yaw, c, s = math.degrees(turn), math.cos(turn), math.sin(turn)

        def at(u, v):
            return x0 + u * c - v * s, y0 + u * s + v * c

        for side in (-1, 1):
            self.add(group, 'SM_Bar', *at(long / 2, side * (wide / 2 + 2)), z + 0.5, yaw=yaw, scale=(long / 100, 0.035, 0.028))
        for v in (-0.30, -0.07, 0.16, 0.32):
            self.add(group, 'SM_Cable', *at(0, v * wide), z - 0.7, yaw=yaw, scale=(long / 1000, 0.24, 0.24))
        n = max(1, round(long / 104))
        for i in range(n):
            u, kind = long / n * (i + 0.5), r.random()
            size = long / n / 100 - 0.015, wide / 100, 0.012
            if kind < missing:
                continue
            if kind < missing * 1.6:                # it lies beside the duct
                self.add(group, 'SM_Bar', *at(u + r.uniform(-20, 20), r.choice((-1, 1)) * (wide + r.uniform(14, 28))), z + 0.7, yaw=yaw + r.uniform(-14, 14), scale=size)
            else:
                self.add(group, 'SM_Bar', *at(u, 0), z + 0.6 + r.uniform(0, 0.25), yaw=yaw + r.uniform(-0.4, 0.4), scale=size)

    def button(self, label, x, y, z, yaw, rows, once=False):
        """On a wall, `yaw` points out of it. z about 125 above the floor."""
        a = self.control(unreal.StratumControl, label, x, y, z, yaw, rows, once=once)
        a.get_editor_property('mesh').set_static_mesh(self.mesh(self.styled('SM_Button')))
        return a

    def lever(self, label, x, y, z, yaw, rows, back=None, once=True, link=False):
        """`back`: effects when it goes up again. Then it can be used as often as one likes. `link`: for levers that move something large (see LINKED), a weight beside it goes up
        with the handle. It needs 85 to the right of the lever and 50 above and below, 25 deep."""
        a = self.control(unreal.StratumLever, label, x, y, z, yaw, rows, once=once and back is None)
        a.get_editor_property('mesh').set_static_mesh(self.mesh(self.styled('SM_Lever_Base')))
        a.get_editor_property('handle').set_static_mesh(self.mesh(self.styled('SM_Lever_Handle')))
        linked = link or label in LINKED
        for part in ('Base', 'Rack', 'Pin', 'Weight'):            # None, too: the actor may have had them the last time
            a.get_editor_property(f'link_{part.lower()}').set_static_mesh(self.mesh(self.styled(f'SM_Link_{part}')) if linked else None)
        if back is not None:
            self.put(a, can_go_back=True)
            self.link(a, back_effects=effects(back))
        return a

    def chain(self, label, x, y, z, yaw, rows, travel=35, up=300):
        """A handle on a chain that is pulled down. (x, y, z): the handle, about 150 above the floor. `up`: length of the chain above it, to something that holds it."""
        a = self.control(unreal.StratumLever, label, x, y, z, yaw, rows, once=True, pull_down=True, travel=float(travel))
        a.get_editor_property('mesh').set_static_mesh(None)
        a.get_editor_property('handle').set_static_mesh(self.mesh(self.styled('SM_Chain_Handle')))
        a.get_editor_property('handle').set_relative_rotation(unreal.Rotator(0, 0, 0), False, False)       # the constructor turns it like the handle of a lever
        self.add('Mechanisms', self.styled('SM_Chain_Sleeve'), x, y, z + 45, yaw=yaw)
        n = max(1, round((up - 65) / 100))
        for i in range(n):
            self.add('Mechanisms', 'SM_Chain', x, y, z + 65 + (up - 65) / n * i, yaw=yaw, scale=(1, 1, (up - 65) / n / 100))
        return a

    def cord_lamp(self, label, cord, x, y, z, yaw, reach, soft, bright=13, once=True):
        """A lamp under an arm on a wall that can go out in soft steps (POWER_OFF), and the cord that switches it on. (x, y, z): where the arm sits, `yaw` points out of the wall.
        `soft`: where the light is that the walls throw back, without shadows. Returns both actors."""
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        ex, ey = x + c * reach, y + s * reach
        # Dull, because bare metal mirrors the room as it is with all of its lamps: once this one is out, its arm would glow
        self.single(f'{label}_Bracket', 'SM_Lamp_Bracket', x, y, z, yaw, scale=(reach / 100, 1, 1), material='M_Cable', folder='Light')
        low = 62                                # the light itself hangs lower than its cage
        a = self.spawn(unreal.StratumHomeLamp, label, f'{self.tag}/Light', ex, ey, z - low)
        for part, strength, radius, shadows in (('light', bright, 1100, True), ('soft', bright / 4, 900, False)):
            component = a.get_editor_property(part)
            self.put(component, intensity=strength * 0.45, attenuation_radius=float(radius), light_color=unreal.Color(r=WARM[0], g=WARM[1], b=WARM[2], a=255), cast_shadows=shadows)     # 0.45: as in lamp()
        a.get_editor_property('soft').set_relative_location(unreal.Vector(soft[0] - ex, soft[1] - ey, soft[2] - z + low), False, False)
        for part, mesh in (('glass', 'SM_Cell_Lamp_Glass'), ('cage', 'SM_Lamp_Cage')):
            component = a.get_editor_property(part)
            component.set_static_mesh(self.mesh(mesh))
            component.set_relative_location_and_rotation(unreal.Vector(0, 0, low - 5), unreal.Rotator(roll=0, pitch=-90, yaw=yaw), False, False)
        k = self.control(unreal.StratumLever, cord, ex - 10 * s, ey + 10 * c, z - 78, yaw, [(L(label), ACT.POWER_ON, 0.0)], once=once, pull_down=True, travel=11.0, cord=True, denied_sound='None')
        k.get_editor_property('mesh').set_static_mesh(None)
        handle = k.get_editor_property('handle')
        handle.set_static_mesh(self.mesh('SM_Cell_Cord'))
        handle.set_relative_rotation(unreal.Rotator(0, 0, 0), False, False)
        handle.set_editor_property('cast_shadow', False)
        return a, k

    def crank(self, label, x, y, z, yaw, driven=None, rows=(), turns=2.5, **more):
        """A wheel to turn by hand, `driven`: L(a mover) that follows it. `rows` run once at the end."""
        a = self.control(unreal.StratumCrank, label, x, y, z, yaw, rows, turns_needed=float(turns), **more)
        a.get_editor_property('mesh').set_static_mesh(self.mesh(self.styled('SM_Crank_Base')))
        a.get_editor_property('wheel').set_static_mesh(self.mesh(self.styled('SM_Crank_Wheel')))
        if driven:
            self.link(a, driven=driven)
        return a

    def turntable(self, label, mesh, x, y, z, stops, yaw=0.0, speed=9.0, **more):
        a = self.spawn(unreal.StratumTurntable, label, f'{self.tag}/Mechanisms', x, y, z, yaw)
        a.get_editor_property('moving_mesh').set_static_mesh(self.mesh(mesh))
        self.put(a, stops=[float(s) for s in stops], speed=float(speed), **{**self.SOUNDS['weight'], **more})
        return a

    def carriers(self, label, mesh, path, number, speed=35.0, **more):
        """Platforms on a closed way. `path`: points in the coordinates of the place. `pause_at`: distances along it where the line stops for `pause_time`."""
        x, y, z = path[0]
        a = self.spawn(unreal.StratumCarrierLine, label, f'{self.tag}/Mechanisms', x, y, z)
        if 'pause_at' in more:
            more['pause_at'] = [float(v) for v in more['pause_at']]
        self.put(a, carrier_mesh=self.mesh(mesh), path=[unreal.Vector(px - x, py - y, pz - z) for px, py, pz in path], num_carriers=int(number), speed=float(speed), **more)
        return a

    def trigger(self, label, x0, x1, y0, y1, z0, z1, rows=(), leave=(), once=True, after=(), look_at=None, **more):
        """Does its `rows` when the player comes into the box, and `leave` when they leave it. `after`: labels of controls that have to be used before.
        `look_at`: label of the actor the player should see at that moment (look_angle, look_patience)."""
        a = self.zone_box(unreal.StratumTrigger, label, 'Mechanisms', x0, x1, y0, y1, z0, z1)
        self.put(a, once=once, **more)
        self.link(a, effects=effects(rows), leave_effects=effects(leave), after=[L(v) for v in after], **({'look_at': L(look_at)} if look_at else {}))
        return a

    def loose(self, label, x, y, z, yaw, edge, before=False, length=265, width=170, mesh='SM_Mist_Plate', material=None, askew=0.0, **more):
        """A plate that nothing holds any more, see AStratumLoosePlate. (x, y, z): the middle of its upper side. It tips to its own +X, over an edge `edge` cm along it from the middle.
        `before`: it goes before the player gets there, otherwise once they were on it and are off again. The way has to go on without it, in both directions."""
        a = self.spawn(unreal.StratumLoosePlate, label, f'{self.tag}/Mechanisms', x, y, z, yaw + askew)
        self.put(a, when=unreal.StratumLooseWhen.NEAR if before else unreal.StratumLooseWhen.LEFT, size=unreal.Vector(length, width, 6), edge=float(edge), **more)
        c = a.get_editor_property('mesh')
        c.set_static_mesh(self.mesh(mesh))
        size = c.static_mesh.get_bounding_box()
        c.set_relative_scale3d(unreal.Vector(length / (size.max.x - size.min.x), width / (size.max.y - size.min.y), 1))
        if material:
            c.set_material(0, unreal.EditorAssetLibrary.load_asset(f'{map_lib.KIT}/{material}'))
        return a

    def jet(self, label, x, y, z, yaw, pitch=0.0, reach=320, burst=1.6, pause=None, volume=1.0, radius=4000, gain=0.0):
        """Steam that shoots out along `yaw` and `pitch`, once for every POWER_ON. `pause`: (shortest, longest) time between bursts on its own while the player is near."""
        a = self.spawn(unreal.StratumSteamJet, label, f'{self.tag}/Mechanisms', x, y, z, yaw, pitch)
        a.get_editor_property('jet').set_static_mesh(self.mesh('SM_Jet'))
        self.put(a, reach=float(reach), burst=float(burst), volume=float(volume), sound_radius=float(radius), gain=float(gain))
        h, v = math.radians(yaw), math.radians(pitch)       # the end of the pipe it comes out of, with a collar
        for back, size, long in ((34, 0.075, 34), (9, 0.115, 6)):
            self.add('Mechanisms/Vent', 'SM_Pipe', x - back * math.cos(v) * math.cos(h), y - back * math.cos(v) * math.sin(h), z - back * math.sin(v), yaw=yaw, pitch=pitch - 90,
                     scale=(size, size, long / 1000))
        if pause:
            self.put(a, pause=unreal.Vector2f(*pause))
        return a

    def stream(self, label, radius, points, power=0.8, speed=9.0, wobble=1.0, color=(0.020, 0.028, 0.038), after=None, time=9.0):
        """A stream of air in a large hall, particles that fly along a bent way. Only to look at, 0 to 2 per place. `radius` and `speed` (per second) in meters.
        `points`: four (x, y, z) through which it goes, about equally far from each other. Or (x, y, z, yaw) for one that winds upwards around that place, 300 m for a radius of 10 m.
        `after`: label for a fader, the stream is not there until that gets power, and then grows along its way for `time` seconds."""
        seed, size = (0.61803 * (len(label) + sum(map(ord, label)))) % 1.0, 100.0 * radius
        kind = [power, seed, speed / radius, wobble, *color, size, 0.0 if after else 1.0]
        if isinstance(points[0], (tuple, list)):
            middle = [sum(q[k] for q in points) / 4 for k in range(3)]
            near = [[(q[k] - middle[k]) / size for k in range(3)] for q in points]
            weights = lambda t: (-4.5 * (t - 1 / 3) * (t - 2 / 3) * (t - 1), 13.5 * t * (t - 2 / 3) * (t - 1), -13.5 * t * (t - 1 / 3) * (t - 1), 4.5 * t * (t - 1 / 3) * (t - 2 / 3))
            line = [[sum(w * q[k] for w, q in zip(weights(i / 60), near)) for k in range(3)] for i in range(61)]
            long = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
            a = self.single(label, 'SM_Stream_Way', *middle, scale=(radius, radius, radius), folder='Streams', data=(*kind, long, 0.0, 0.0, *(v for q in near for v in (*q, 0.0))))
            a.static_mesh_component.set_editor_property('bounds_scale', max(abs(v) for q in line for v in q) / 2.6 + 1.0)
        else:
            x, y, z, yaw = points
            middle = x, y, z
            a = self.single(label, 'SM_Stream_Rise', x, y, z, yaw, scale=(radius, -radius, radius), data=kind, folder='Streams')
        if after:
            f = self.spawn(unreal.StratumFader, after, f'{self.tag}/Mechanisms', *middle)
            self.put(f, data_index=8, time=float(time), start_sound='None', **{'from': 0.0, 'to': 1.0})
            self.link(f, target=L(label))
            if a in self.scenery:
                self.scenery.remove(a)
        return a

    def bounce(self, hall, time, x, y, z):
        """The light that bounces in this hall changes within `time` seconds once `Bounce_<hall>` gets POWER_ON, from DA_Bounce_<hall> to DA_Bounce_<hall>_After. See docs/spoilers/INDIRECT_LIGHT.md."""
        f = self.spawn(unreal.StratumFader, f'Bounce_{hall}', f'{self.tag}/Mechanisms', x, y, z)
        self.put(f, time=float(time), start_sound='None')
        return f

    def relay(self, label, x, y, z, needed, rows, lamps=(), **more):
        """Does its `rows` after `needed` different controls sent it POWER_ON. `lamps`: labels of rows of light, one per signal."""
        a = self.spawn(unreal.StratumRelay, label, f'{self.tag}/Mechanisms', x, y, z)
        self.put(a, needed=int(needed), **more)
        self.link(a, effects=effects(rows), lamps=[L(v) for v in lamps])
        return a

    def lift(self, label, x, y, z, height, yaw=0.0, speed=300, calls=(), inside=(0, 218, 0), mesh='SM_Lift', plate=True, **more):
        """A platform of 5 x 5 m, open towards its own -X and +X, that goes from z to z + height (also below 0). `inside`: x, y, yaw of its button, in its own directions.
        `calls`: (x, y, yaw, 'start' or 'end') buttons on walls that call it. `plate`: what the button sits on, only for SM_Lift."""
        far = abs(float(height))                    # the edge of the floor one leaves or arrives at passes close to the head, so slowly
        more['slow_parts'] = [*more.get('slow_parts', ()), (0.0, 230.0, 95.0), (far - 230.0, far, 95.0)]
        a = self.mover(label, mesh, x, y, z, (0, 0, height), speed, yaw, 'lift', **more)
        t = math.radians(yaw)
        ix, iy, turn = inside
        b = self.button(f'Button_{label}', x + ix * math.cos(t) - iy * math.sin(t), y + ix * math.sin(t) + iy * math.cos(t), z + 125, yaw + turn - 90 if iy else yaw + turn, [(L(label), ACT.TOGGLE, 0)])
        self.attach(b, a)
        if plate and mesh == 'SM_Lift' and iy:
            for name, away, up, scale in (('Plate', 8.5, 122, (1.25, 0.1, 2.4)), ('Post', 11, 47, (0.7, 0.05, 3.9))):
                jy = iy + math.copysign(away, iy)
                self.attach(self.single(f'{label}_{name}', 'SM_LightStrip_Dead', x + ix * math.cos(t) - jy * math.sin(t), y + ix * math.sin(t) + jy * math.cos(t), z + up,
                                        yaw=yaw + 90, scale=scale), a)
        for i, (cx, cy, cyaw, end) in enumerate(calls):
            self.button(f'Button_{label}_{end.capitalize()}{i if i > 1 else ""}', cx, cy, (z if end == 'start' else z + height) + 125, cyaw,
                        [(L(label), ACT.MOVE_TO_START if end == 'start' else ACT.MOVE_TO_END, 0)])
        return a

    def ladder(self, label, x, y, z, yaw, height):
        """At its foot, `yaw` points away from the wall towards the climber. The ledge lies at z + height behind it."""
        a = self.spawn(unreal.StratumLadder, label, f'{self.tag}/Mechanisms', x, y, z, yaw)
        self.put(a, height=float(height), segment_mesh=self.mesh('SM_Ladder'))
        a.rebuild()
        # Its holders reach 20 back. Not everywhere is a wall there, and below a ledge there is none: so they end at two flat bars that stand on the floor and end at the edge above
        t = math.radians(yaw)
        for side in (-25, 25):
            self.add('Ladders', 'SM_Bar', x - 20 * math.cos(t) - side * math.sin(t), y - 20 * math.sin(t) + side * math.cos(t), z + height / 2 - 0.5, yaw=yaw, scale=(0.04, 0.08, (height - 1) / 100))
        return a

    def sphere(self, label, x, y, z, yaw, view, later=(), touch=300, lamps=(), stand=150, side=0, power=None, reach=None):
        """A light sphere in its housing on a wall. z is the floor, `yaw` points out of the wall. `view`: where the player looks after a fall and after loading, in the
        coordinates of the place: the way on. `later`: (L(control), view) once that control was used. `lamps`: rows of light that wake up with it.
        `stand`, `side`: where the player stands then, in front of the sphere and to its left as seen from the way. Tools/run_starts.sh looks whether there is a floor.
        `reach`: how far its light goes, for one with something close behind its wall. It throws no shadows and would shine through."""
        self.add('Sockets', 'SM_SphereSocket', x, y, z, yaw=yaw, collide=True)
        t = math.radians(yaw)
        a = self.spawn(unreal.StratumLightSphere, label, f'{self.tag}/Mechanisms', x + 45 * math.cos(t), y + 45 * math.sin(t), z + 120, yaw)
        a.get_editor_property('sphere').set_material(0, lib.load_asset(f'{KIT}/M_Sphere'))
        self.put(a, touch_distance=float(touch), respawn_offset=unreal.Vector(stand, side, -120), respawn_yaw=float((view - yaw + 180) % 360 - 180))
        if reach:
            a.get_component_by_class(unreal.PointLightComponent).set_editor_property('attenuation_radius', float(reach))
        self.link(a, lights=[L(v) for v in lamps],
                  later_views=[{'struct': 'StratumLaterView', 'after': after, 'yaw': float((v - yaw + 180) % 360 - 180)} for after, v in later])
        return a

    def ending(self, label, x0, x1, y0, y1, z0, z1, note, delay=8.0, control=None, long_delay=90.0):
        """The card at the end of what is finished. Only the one of the last finished stage is on, strata_finish.py decides."""
        a = self.zone_box(unreal.StratumEnding, label, 'Mechanisms', x0, x1, y0, y1, z0, z1)
        self.put(a, delay=float(delay), long_delay=float(long_delay), note=note)
        if control:
            self.link(a, control=control)
        return a

    # --- The automatic player ---

    def go(self, command, *values, more=''):
        """A line for Tools/strata_route.txt, places in own coordinates. `expect <sphere>` also is where one part of the test ends and the next one begins."""
        v = list(values)
        turn = self.yaw
        if command in ('walk', 'sprint', 'part', 'place', 'at', 'climb', 'fall', 'blocked') and len(v) > 1 and not isinstance(v[0], str):
            z = v[2] if len(v) > 2 and not isinstance(v[2], str) else None
            self.walked.append((v[0], v[1], self.floor if z is None else z) if command in ('walk', 'sprint') else None)
            x, y, h = self.to_map(v[0], v[1], z or 0)
            v[:2] = [x, y]
            if z is not None:
                self.floor = z if command != 'climb' else v[3]
                v[2] = h
            if command == 'climb':
                v[3] += self.offset[2]
                v[4] += turn
        elif command == 'jump':
            self.walked.append(None)
            # A jump always starts with 450 cm/s and rises 70 cm. Down to a lower floor it carries far, so the automatic player walks over the edge there
            down = self.floor - v[4]
            carry = 450 * (math.sqrt(2 * 70 / 980) + math.sqrt(2 * max(70 + down, 0) / 980))
            if down > 90 and carry - math.dist(v[0:2], v[2:4]) > 130:
                command = 'drop'
            self.floor = v[4]
            (x0, y0, h), (x1, y1, _) = self.to_map(v[0], v[1], v[4]), self.to_map(v[2], v[3], 0)
            v[:5] = [x0, y0, x1, y1, h]
        elif command == 'shot':
            v[1] += turn
        elif command == 'view':
            v[0] += turn
        elif command == 'ride':
            v[3] += turn
        elif command in ('carrier', 'carry'):
            v[1:4] = self.to_map(*v[1:4])
        elif command == 'throw':
            v[1] += turn
        self.route.append(' '.join([command, *(t if isinstance(t, str) else f'{t:.10g}' for t in v)]) + more)

    def light_area(self, light, zones):
        """Lets a light with shadows shine only while the player is in one of these zones. Else its shadows are drawn right through the walls into the next hall, up to 0.7 ms in stereo.
        The zones are names (Here_<place>_<number>, in the order of p.here), also those of other places from which one looks at what it lights."""
        label = light.get_actor_label()
        light.tags = [*light.tags, f'Light_{label}']
        a = self.spawn(unreal.StratumLoadArea, f'Area_Light_{label}', f'{self.tag}/Mechanisms')
        self.put(a, far_tag=f'Light_{label}')
        self.link(a, zones=[L(z) for z in zones])

    # --- End ---

    def finish(self):
        moved, rest = self.prevent_flicker()
        pipes = [row for (_, name, _), rows in self.batches.items() if name == 'SM_Pipe' for row in rows]
        self.flush()
        lamps, self.batches, joints = self.lamps, {}, 0
        if lamps or self.controls or pipes or self.cases:
            self.solid(True)
            self.place_lamps()
            self.fit_controls()
            self.hang_cases()
            joints = joint_lib.lay(self)
            joint_lib.hold_pipes(self, pipes)
            self.solid(False)
            held, left = self.prevent_flicker()
            self.flush_more()
            moved, rest = moved + held, rest + left
        self.lay_trails()
        self.areas()
        stale = [a for label, a in self.existing.items() if label not in self.used]
        names = sorted(a.get_actor_label() for a in stale)
        if stale:
            self.actors.destroy_actors(stale)
        sub = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
        if self.layer:
            sub.add_actors_to_data_layer(self.scenery, self.layer)
            others = [a for a in self.actors.get_all_level_actors() if a.actor_has_tag(self.tag) and a not in self.scenery]
            sub.remove_actors_from_data_layer(others, self.layer)
        actors = {a.get_actor_label(): a for a in self.actors.get_all_level_actors()}
        missing = connect(actors, self.links, self.problems)
        os.makedirs(LINKS, exist_ok=True)
        with open(f'{LINKS}/{self.place}.json', 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'links': self.links, 'zones': self.zones, 'without': self.without, 'route': self.route}, f, indent=1)
        self.levels.save_current_level()
        lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
        triangles = sum(self.mesh(name).get_num_triangles(0) * k for name, k in self.counts.items() if self.mesh(name))
        return {'problems': self.problems, 'coplanar_faces_moved': moved, 'coplanar_faces_left': rest[:20], 'stale': len(stale), 'stale names': names[:12], 'actors': len(self.used),
                'elsewhere': sorted(missing), 'route_lines': len(self.route), 'triangles_lod0': triangles, 'joints': joints, 'instances': self.counts}

    def flush(self):
        super().flush()
        ours = {f'{group}_{name}{"" if collide else "_NC"}'.replace('/', '_') for group, name, collide in self.batches if group.endswith('/Iron')}
        path = f'{KIT}/M_Builders_Iron_Box'
        iron = lib.load_asset(path) if ours and lib.does_asset_exist(path) else None
        if ours and not iron:
            self.problems.append(f'{path} is missing, run build_kit_builders.py')
        for a in self.scenery if iron else ():
            if str(a.get_actor_label()) in ours:           # the skins leave alone what has a material of its own
                a.get_editor_property('instances').set_material(0, iron)

    def flush_more(self):
        """The lamps come after everything else, into groups of their own."""
        self.batches = {(f'Fixed/{group}', name, collide): rows for (group, name, collide), rows in self.batches.items()}
        self.flush()

    def areas(self):
        """The load area of this place. Its zones are those of every place that needs this one, strata_finish.py adds the ones of the others."""
        a = self.spawn(unreal.StratumLoadArea, f'Area_{self.place}', f'{self.tag}/Mechanisms')
        self.put(a, data_layer=self.asset, far_tag=self.tag if self.place == 'drain' else f'Trail_{self.place}' if self.trails else 'None')      # `drain`: else its mechanisms would stand beside the train on the bridge
        self.link(a, zones=[L(z) for z in self.zones])
