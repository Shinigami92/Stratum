"""Gives a place the look of its stratum: swaps the materials of its instances for those of build_surfaces.py. The meshes stay as they are.

    import surface_lib
    RESULT = surface_lib.finish(p)                                  # instead of p.finish()
    RESULT = surface_lib.finish(p, water=-120, keep=('SM_Arch',))   # waterline 120 cm below the entrance, arches stay concrete

or once for the whole open map, for example at the end of strata_finish.py, right before it saves:

    surface_lib.skin_map(problems)

Safe to run again, also with another table: what is there is always decided by the material of the mesh itself, never by an earlier skin.
`surface_lib.skin(actors, None)` takes all skins away.
"""
import unreal

import strata

FOLDER = '/Game/Stratum/Greybox'
lib = unreal.EditorAssetLibrary

# What every stratum shares: the materials of the kit with fine detail up close and worn edges
SHARP = {'M_Concrete': 'M_Concrete_Fine', 'M_Concrete_Block': 'M_Concrete_Fine_Block', 'M_Metal': 'M_Metal_Fine', 'M_Deck': 'M_Deck_Fine', 'M_Door': 'M_Door_Fine'}

# stratum: {material of the mesh: material it gets}. Materials that are not named stay
SKINS = {
    'shaft': SHARP,
    'works': {**SHARP, 'M_Concrete': 'M_Plate', 'M_Concrete_Block': 'M_Plate_Block'},           # rusty plates with rivets
    'cisterns': {**SHARP, 'M_Concrete': 'M_Plaster', 'M_Concrete_Block': 'M_Plaster_Block', 'M_Plaster_Wall': 'M_Plaster_Wall'},    # smooth, wet, with a waterline
    'layer': {**SHARP, 'M_Concrete': 'M_Fused', 'M_Concrete_Block': 'M_Fused_Block'},           # one dark mass that melted together
    'mist': {**SHARP, 'M_Concrete': 'M_Panel', 'M_Concrete_Block': 'M_Panel_Block'},            # white-grey panels, slightly yellowed
    'planet': {**SHARP, 'M_Concrete': 'M_Sand', 'M_Concrete_Block': 'M_Sand_Block'},            # plain, sand-colored
    'wet': {**SHARP, 'M_Concrete': 'M_Plaster', 'M_Concrete_Block': 'M_Plaster_Wet_Block'},      # no stratum, a room of the benchmark
}
STAGES = {1: 'shaft', 2: 'works', 3: 'cisterns', 4: 'layer', 5: 'mist', 6: 'planet'}
PLACES = {'ring': 'shaft'}          # places that look like another stratum than their stage says

# {(beginning of the name of a mesh, material from SKINS): what it gets instead}
MESHES = {('SM_Dawn_', 'M_Fused'): 'M_Fused_House'}

OURS = {name for table in SKINS.values() for name in table.values()} | set(MESHES.values())
# The material works out how far a point is from the edges of these. It has to be a box of 100 x 100 x 100 around its origin
BOXES = ('SM_Block',)
# Never seen from close by, so they keep the cheaper material
FAR = ('StratumDrifter', 'StratumBuilder')


def stratum_of(place):
    return PLACES.get(place) or STAGES[strata.PLACES[place]['stage']]


def material(name, problems):
    path = f'{FOLDER}/{name}'
    found = lib.load_asset(path) if lib.does_asset_exist(path) else None
    text = f'material {name} is missing, run build_surfaces.py'
    if not found and text not in problems:
        problems.append(text)
    return found


def skin(actors, stratum, water=None, keep=(), edges=True, problems=None):
    """Swaps the materials of every mesh of these actors. Returns how many got each one.
    `stratum`: a name from SKINS, or None to take the skins away. `water`: height in the map in cm up to which water once stood, only for M_Plaster.
    `keep`: beginnings of mesh names that stay as they are. `edges`: chipped edges, streaks below them and trodden ways on SM_Block."""
    table, count = SKINS[stratum] if stratum else {}, {}
    problems = problems if problems is not None else []
    for a in actors:
        if a.get_class().get_name() in FAR:
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            mesh = c.get_editor_property('static_mesh')
            if not mesh:
                continue
            swapped = False
            for i in range(c.get_num_materials()):
                own, now = mesh.get_material(i), c.get_material(i)
                name = table.get(own.get_name()) if own and not mesh.get_name().startswith(tuple(keep)) else None
                name = next((new for (start, old), new in MESHES.items() if old == name and mesh.get_name().startswith(start)), name)
                wanted = material(name, problems) if name else None
                if wanted:
                    # Something else than the material of the mesh or a skin was put there on purpose
                    if now and now != own and now.get_name() not in OURS:
                        continue
                    swapped = True
                    count[name] = count.get(name, 0) + 1
                elif not now or now.get_name() not in OURS or now == own:
                    continue
                if now != wanted:
                    a.modify(True)
                    c.modify(True)
                    c.set_material(i, wanted)       # None gives the material of the mesh back
            if swapped:
                # Read by the materials as `Skin`: height of the water, whether there is any, whether this is a plain box
                values = (float(water or 0.0), 0.0 if water is None else 1.0, 1.0 if edges and mesh.get_name() in BOXES else 0.0)
                a.modify(True)
                c.modify(True)
                for i, value in enumerate(values):
                    c.set_default_custom_primitive_data_float(i, value)
    return count


def save():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    lib.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)


def skin_place(p, stratum=None, water=None, **more):
    """`p`: a place_lib.Place whose actors are there, so after p.finish(). `water` is a height in the coordinates of the place. Saves nothing."""
    actors = [a for a in p.actors.get_all_level_actors() if a.actor_has_tag(p.tag)]
    return skin(actors, stratum or stratum_of(p.place), None if water is None else p.to_map(0, 0, water)[2], problems=p.problems, **more)


def finish(p, **more):
    """p.finish() and then the skin. `more` as in skin_place()."""
    result = p.finish()
    result['skin'] = skin_place(p, **more)
    save()
    return result


def skin_map(problems, water=None, keep=None):
    """All places that are in the open map. `water` and `keep`: {place: value}, `water` in the coordinates of the place. Saves nothing."""
    actors = {}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for tag in a.tags:
            if str(tag).startswith('P_') and str(tag)[2:] in strata.PLACES:
                actors.setdefault(str(tag)[2:], []).append(a)
    result = {}
    for place, found in actors.items():
        height = (water or {}).get(place)
        result[place] = skin(found, stratum_of(place), None if height is None else strata.to_map(place, 0, 0, height)[2], (keep or {}).get(place, ()), problems=problems)
    return result
