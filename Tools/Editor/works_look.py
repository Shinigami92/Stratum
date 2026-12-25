"""What three places of the works are made of, so that one can tell them apart from a single picture: `weights` is bare grey steel and only its loads are red,
`wheel` keeps the rusty plates of the stratum, `board` is painted in a dull green. build_kit_works_look.py builds these materials.

    RESULT = p.finish()
    works_look.dress(p, works_look.WEIGHTS, {'Weights_Load': works_look.LOAD})

skin_map() of surface_lib.py leaves alone what this put there, so it does not matter which one runs first.
"""
import unreal

import surface_lib

FOLDER = '/Game/Stratum/Greybox'
BOXES = ('SM_Block', 'SM_Bar')              # their material works out the distance to the edges

# {material of the mesh, or the mesh: material it gets}. What is not named gets the look of the stratum
WEIGHTS = {'M_Concrete': 'M_Works_Steel', 'M_Concrete_Block': 'M_Works_Steel_Block', 'M_Metal': 'M_Works_Iron', 'M_Deck': 'M_Works_Deck'}
BOARD = {'M_Concrete': 'M_Works_Green', 'M_Concrete_Block': 'M_Works_Green_Block', 'M_Metal': 'M_Works_Iron', 'M_Deck': 'M_Works_Deck',
         'SM_LightStrip': 'M_Works_Light'}
LOAD, LOAD_BLOCK = 'M_Works_Load', 'M_Works_Load_Block'

OURS = {*WEIGHTS.values(), *BOARD.values(), LOAD, LOAD_BLOCK}


def dress(p, table, special=None):
    """After p.finish(). `special`: {label: material}, for things that stand out. A label that ends with * is only the beginning of one. Saves the map."""
    lib, loaded = unreal.EditorAssetLibrary, {}

    def material(name):
        if name not in loaded:
            path = f'{FOLDER}/{name}'
            loaded[name] = lib.load_asset(path) if lib.does_asset_exist(path) else None
            if not loaded[name]:
                p.problems.append(f'material {name} is missing, run build_kit_works_look.py')
        return loaded[name]

    count = {}
    for a in p.actors.get_all_level_actors():
        if not a.actor_has_tag(p.tag) or a.get_class().get_name() in surface_lib.FAR:
            continue
        label = str(a.get_actor_label())
        own_look = next((name for key, name in (special or {}).items() if label == key or key[-1] == '*' and label.startswith(key[:-1])), None)
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            mesh = c.get_editor_property('static_mesh')
            for i in range(c.get_num_materials() if mesh else 0):
                own, now = mesh.get_material(i), c.get_material(i)
                name = own_look or table.get(mesh.get_name()) or table.get(own.get_name() if own else '')
                wanted = material(name) if name else None
                # Something else than the material of the mesh or a skin was put there on purpose
                if not wanted or now and now != own and now.get_name() not in OURS | surface_lib.OURS:
                    continue
                count[name] = count.get(name, 0) + 1
                a.modify(True)
                c.modify(True)
                c.set_material(i, wanted)
                for k, value in enumerate((0.0, 0.0, 1.0 if mesh.get_name() in BOXES else 0.0)):        # no water, and whether this is a plain box
                    c.set_default_custom_primitive_data_float(k, value)
    surface_lib.save()
    return count
