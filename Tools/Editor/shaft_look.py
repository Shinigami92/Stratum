"""What `rim`, `power` and `crane` are made of, so that one can tell from anything within 30 m where one is. Farther away all of it stays the same shaft.
`rim` is the oldest: brown, patched with plates, water ran down everywhere. `power` is cool grey with copper that turned green and glazed insulators, `crane` has ochre paint in
its halls, red machines and floors full of oil. build_kit_shaft_look.py builds these materials.

    look.only_from(p, 'Hoist', ['Rim_Hoist_*'], ['Here_rim_3', 'Here_rim_4'])      # before p.finish(): lights of a hall that nobody can see from the shaft
    RESULT = p.finish()
    look.dress(p, look.RIM, {'Weights_Load': 'M_Crane_Red'}, water=300)

skin_map() of surface_lib.py leaves alone what this put there, so it does not matter which one runs first.
"""
import unreal

import surface_lib
from map_lib import lib
from place_lib import L

FOLDER = '/Game/Stratum/Greybox'
BOXES = ('SM_Block', 'SM_Bar')              # their material works out the distance to the edges

# Lists of (beginnings of the group, {material of the mesh, or the mesh: material it gets}). The first line that fits counts. What is not named keeps the look of the shaft
STONE = {'M_Concrete': 'M_Rim_Stone', 'M_Concrete_Block': 'M_Rim_Stone_Block', 'M_Metal': 'M_Rim_Iron', 'M_Bar_Block': 'M_Rim_Iron_Block', 'M_Deck': 'M_Rim_Deck'}
RIM = [(('Tank/Inside', 'Tank/Dome', 'Tank/Beam', 'Tank/Upper', 'Tank/Floor', 'Tank/Frames', 'Tank/Plate'), {**STONE, 'M_Concrete': 'M_Rim_Tank', 'M_Concrete_Block': 'M_Rim_Tank_Block'}),
       (('Hoist/Cave', 'Hoist/Head', 'Tank/Outside', 'Tank/Winch', 'Tank/Recess', 'Tank/Hoops', 'East/Mass'), {}),       # what one sees from afar
       (('First', 'Short', 'Tank', 'Drops', 'Bridge', 'East', 'Balcony', 'Hoist', 'Old', 'Down', 'Pier'), STONE)]
COOL = {'M_Concrete': 'M_Power_Stone', 'M_Concrete_Block': 'M_Power_Stone_Block'}
POWER = [(('Pillar/Frames',), {'M_Concrete_Block': 'M_Rim_Iron_Block', 'M_Bar_Block': 'M_Rim_Iron_Block'}),       # the lining between two frames
         (('Ring/Bus',), {'M_Bar_Block': 'M_Power_Copper_Block', 'M_Concrete_Block': 'M_Power_Copper_Block'}),
         (('Well/Old',), {'M_Concrete': 'M_Rim_Stone', 'M_Concrete_Block': 'M_Rim_Stone_Block', 'M_Metal': 'M_Rim_Iron'}),     # older than everything around it
         (('Ring', 'Station', 'Platform', 'Well', 'Passage'), COOL)]
OCHRE = {'M_Concrete': 'M_Crane_Wall', 'M_Concrete_Block': 'M_Crane_Wall_Block', 'M_Door': 'M_Crane_Red'}
OIL = {'M_Concrete': 'M_Crane_Oil', 'M_Concrete_Block': 'M_Crane_Oil_Block', 'M_Door': 'M_Crane_Red'}
CRANE = [(('Hall/Floor_Skin', 'Hall/Floor_Pipes'), OCHRE),
         (('Hall/Floor', 'Hall/Upper', 'Hall/Dock', 'Hall/Pit', 'Loft/Floor', 'Loft/Dock', 'Pier/Platform'), OIL),
         (('Hall/Front', 'Loft/Front', 'Loft/Ledge', 'Ride', 'Rails', 'West', 'Lobby', 'Back'), {'M_Door': 'M_Crane_Red'}),
         (('Hall', 'Loft'), OCHRE),
         (('',), {'M_Door': 'M_Crane_Red'})]

OURS = {name for table in (RIM, POWER, CRANE) for _, line in table for name in line.values()}


def choose(table, special, label, mesh, own):
    """The material for one part of an actor, or None. `label`: of the actor, `mesh` and `own`: names of its mesh and of the material of that mesh."""
    for key, name in (special or {}).items():
        if label == key or key[-1] == '*' and label.startswith(key[:-1]):
            return name
    for groups, line in table:
        if any(label.startswith(g.replace('/', '_')) for g in groups):
            return line.get(mesh) or line.get(own)
    return None


def only_from(p, name, labels, zones):
    """Lights and mist of a hall only shine while the player is in one of these zones, as p.light_area() does for one light. Also for the lights that p.finish() makes from wall lamps.
    Each light behind a wall still costs a little in every picture that looks its way, one with shadows costs a lot. Before p.finish(), dress() does the rest.
    `labels`: of the actors. One that ends with * is only the beginning of some."""
    a = p.spawn(unreal.StratumLoadArea, f'Area_Light_{p.place}_{name}', f'{p.tag}/Mechanisms')
    p.put(a, far_tag=f'Light_{p.place}_{name}')
    p.link(a, zones=[L(z) for z in zones])
    if not hasattr(p, 'only_seen_from'):
        p.only_seen_from = []
    p.only_seen_from.append((f'Light_{p.place}_{name}', tuple(labels)))


def dress(p, table, special=None, water=None):
    """After p.finish(). `special`: {label: material}, for single things. `water`: height in the place up to which water once stood, for materials that know it. Saves the map."""
    loaded, count, used = {}, {}, set()
    height = None if water is None else p.to_map(0, 0, water)[2]

    def material(name):
        if name not in loaded:
            path = f'{FOLDER}/{name}'
            loaded[name] = lib.load_asset(path) if lib.does_asset_exist(path) else None
            if not loaded[name]:
                p.problems.append(f'material {name} is missing, run build_kit_shaft_look.py')
        return loaded[name]

    for a in p.actors.get_all_level_actors():
        if not a.actor_has_tag(p.tag):
            continue
        label = str(a.get_actor_label())
        for tag, labels in getattr(p, 'only_seen_from', ()):
            for key in labels:
                if label == key or key[-1] == '*' and label.startswith(key[:-1]):
                    used.add((tag, key))
                    if not a.actor_has_tag(tag):
                        a.modify(True)
                        a.tags = [*a.tags, tag]
        if a.get_class().get_name() in ('PointLight', 'SpotLight') or label.startswith('Haze_'):
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            mesh = c.get_editor_property('static_mesh')
            for i in range(c.get_num_materials() if mesh else 0):
                own, now = mesh.get_material(i), c.get_material(i)
                name = choose(table, special, label, str(mesh.get_name()), str(own.get_name()) if own else '')
                wanted = material(name) if name else None
                # Something else than the material of the mesh or a skin was put there on purpose
                if not wanted or now and now != own and now.get_name() not in OURS | surface_lib.OURS:
                    continue
                count[name] = count.get(name, 0) + 1
                a.modify(True)
                c.modify(True)
                c.set_material(i, wanted)
                # Read by the materials as `Skin`: height of the water, whether there is any, whether this is a plain box
                for k, value in enumerate((height or 0.0, 0.0 if height is None else 1.0, 1.0 if mesh.get_name() in BOXES else 0.0)):
                    c.set_default_custom_primitive_data_float(k, float(value))
    for tag, labels in getattr(p, 'only_seen_from', ()):
        p.problems += [f'{tag}: there is no {key}' for key in labels if (tag, key) not in used]
    surface_lib.save()
    return count
