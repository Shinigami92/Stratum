"""Builds what the lamps on walls and ceilings sit in, and the bar all railings are made of, in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_kit.py and build_surfaces.py. place_lib.py (`strip`) puts them around every strip of light.

Without it a lamp was a bare glowing box. X points out of the wall, Y along the lamp, Z is its height. Origin on the wall, in the middle of the lamp. The strip is 12 deep, 24 high and as long as wanted:
  SM_Lamp_Tray   the trough behind it, 100 long (Y), is stretched to the length of the lamp
  SM_Lamp_End    a cap with two screws and a gland for the cable, never stretched in Y
  SM_Lamp_Clip   a strap over the glass, never stretched in Y. Two of them make three panes out of a strip of 160
  SM_Bar         a box of 100 x 100 x 100 like SM_Block, but painted steel. map_lib.py (`flush`) uses it for every block that is thinner than 20 cm in two directions
"""
import importlib
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
from kit_lib import Shape, existing, report, static_mesh

metal = existing('M_Metal')
meshes = {}

tray = Shape().box(0.6, 0, 0, 1.2, 100, 30, size=400)
for side in (-1, 1):
    tray.box(4.6, 0, side * 14.4, 9.2, 100, 1.4, size=400, bevel=0.3)
    tray.box(9.0, 0, side * 15.6, 1.4, 100, 2.6, size=100, bevel=0.3)          # its edge is folded outwards
meshes['SM_Lamp_Tray'] = static_mesh('SM_Lamp_Tray', tray, metal, None)

end = Shape().box(5.6, 0, 0, 11.2, 4.4, 33, size=400, bevel=0.8)
for z in (-9, 9):
    end.tube(11.4, 0, z, 1.3, 1.0, 8, pitch=90, size=8)
end.box(3.5, 0, 0, 5, 9, 8, size=30, bevel=0.6)                                 # where the cable goes in
meshes['SM_Lamp_End'] = static_mesh('SM_Lamp_End', end, metal, None)

clip = Shape().box(15.3, 0, 0, 1.0, 2.4, 31, size=60, bevel=0.2)
for side in (-1, 1):
    clip.box(7.8, 0, side * 15.6, 15.6, 2.4, 1.0, size=60, bevel=0.2)
meshes['SM_Lamp_Clip'] = static_mesh('SM_Lamp_Clip', clip, metal, None)

bar = Shape().box(0, 0, 0, 100, 100, 100)
meshes['SM_Bar'] = static_mesh('SM_Bar', bar, existing('M_Bar_Block'), bar, lods=False)

RESULT = report(meshes)
