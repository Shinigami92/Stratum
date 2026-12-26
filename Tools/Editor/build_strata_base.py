"""The part of L_Strata that belongs to no place: the map itself, all data layers, the one actor for mist and light from everywhere, the black behind
everything, and where the player starts. Run it first, then place_<name>.py for each place, then strata_finish.py. See Tools/strata.sh.

With -PlaceMap=<name> it makes a map of its own for trying out single places.
"""
import importlib
import os
import re
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import map_lib
importlib.reload(map_lib)
import place_lib
importlib.reload(place_lib)
import strata

wanted = re.search(r'-PlaceMap=(\w+)', unreal.SystemLibrary.get_command_line())
m = map_lib.Map(wanted.group(1) if wanted else strata.MAP, 'Strata_Base')
m.shared = True
m.existing = {label: a for label, a in m.existing.items() if a.actor_has_tag(m.tag)}      # not the views of the places

# Far enough for everything that is seen, on both ends of the train. The planet is drawn in front of it at a smaller size, see build_blinds.py
m.backdrop(3000000.0)
m.exposure(2.0)
m.put(m.spawn(unreal.StratumAtmosphere, 'Atmosphere', 'Strata_Base/Light'), dust_mesh=m.mesh('SM_Air'))

x, y, z = strata.to_map('cell', *(100 * v for v in strata.START[:3]))
m.player_start(x, y, z, strata.START[3])

for name in strata.PLACES:
    place_lib.layer(name, m.problems)

RESULT = m.finish()
