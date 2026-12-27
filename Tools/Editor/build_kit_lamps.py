"""Builds what the lamps on walls and ceilings sit in, and the bar all railings are made of, in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_kit.py and build_surfaces.py. place_lib.py (`strip`) puts them around every strip of light.

Without it a lamp was a bare glowing box. X points out of the wall, Y along the lamp, Z is its height. Origin on the wall, in the middle of the lamp. The strip is 12 deep, 24 high and as long as wanted:
  SM_Lamp_Tray   the trough behind it, 100 long (Y), is stretched to the length of the lamp
  SM_Lamp_End    a cap with two screws and a gland for the cable, never stretched in Y
  SM_Lamp_Clip   a strap over the glass, never stretched in Y. Two of them make three panes out of a strip of 160
Every stratum has its own way to hold the glass, see LAMPS in place_lib.py. The straps are those of the shaft. Parts that are 100 long are stretched like the trough.
  SM_Lamp_Guard, _Hoop            works: three wires along the glass and the hoops that carry them
  SM_Lamp_Cap, _Band, _Hood       cisterns: caps that keep the water out, a broad band, and a roof from which it drips (100 long, only for walls)
  SM_Lamp_Blade                   layer: a plate that stands across the glass, many of them side by side
  SM_Lamp_Frame, _Plate           mist: a slim frame over the edges of the glass (100 long), flat plates at its ends
  SM_Lamp_Shade, _Cheek           planet: an enamel shade that opens to the front (100 long), and its sides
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

guard = Shape()
for z in (-8.5, 0, 8.5):
    guard.tube(18.4, 0, z, 0.55, 100, 6, roll=90, size=40)
meshes['SM_Lamp_Guard'] = static_mesh('SM_Lamp_Guard', guard, metal, None)
hoop = Shape().path([(1, 0, 16.6), (12, 0, 16.6), (16.6, 0, 14.2), (18.2, 0, 9.5), (18.4, 0, 0), (18.2, 0, -9.5), (16.6, 0, -14.2), (12, 0, -16.6), (1, 0, -16.6)], 0.75, 6, size=60)
meshes['SM_Lamp_Hoop'] = static_mesh('SM_Lamp_Hoop', hoop, metal, None)

paint = existing('M_Bar')
cap = Shape().box(8.4, 0, 0, 16.8, 6.4, 33, size=400, bevel=3.0).box(8.4, 0, 0, 18.4, 2.0, 35, size=400, bevel=0.9)
for z in (-11, 11):
    cap.tube(8.4, 3.4, z, 1.5, 1.2, 6, roll=90, size=8).tube(8.4, -3.4, z, 1.5, 1.2, 6, roll=90, size=8)
meshes['SM_Lamp_Cap'] = static_mesh('SM_Lamp_Cap', cap, paint, None)
band = Shape().box(15.7, 0, 0, 1.6, 6.5, 32, size=60, bevel=0.5)
for side in (-1, 1):
    band.box(8.2, 0, side * 16.0, 16.4, 6.5, 1.4, size=60, bevel=0.4)
meshes['SM_Lamp_Band'] = static_mesh('SM_Lamp_Band', band, paint, None)
hood = Shape().box(13, 0, 21.4, 28, 100, 1.2, pitch=-14, size=400, bevel=0.3).box(26.4, 0, 16.9, 1.0, 100, 3.4, size=100, bevel=0.2).box(0.8, 0, 20, 1.6, 100, 10, size=400)
meshes['SM_Lamp_Hood'] = static_mesh('SM_Lamp_Hood', hood, paint, None)

blade = Shape().box(11.2, 0, 0, 16.4, 1.7, 33, size=60, bevel=0.4)
meshes['SM_Lamp_Blade'] = static_mesh('SM_Lamp_Blade', blade, metal, None)

frame = Shape()
for side in (-1, 1):
    frame.box(15.2, 0, side * 12.4, 1.4, 100, 7.2, size=400, bevel=0.3).box(7.8, 0, side * 15.6, 15.6, 100, 1.0, size=400, bevel=0.2)
meshes['SM_Lamp_Frame'] = static_mesh('SM_Lamp_Frame', frame, paint, None)
plate = Shape().box(8.0, 0, 0, 16.0, 6.4, 33, size=400, bevel=0.5)
meshes['SM_Lamp_Plate'] = static_mesh('SM_Lamp_Plate', plate, paint, None)

enamel = existing('M_Door')
shade = Shape()
for side in (-1, 1):
    shade.box(16.5, 0, side * 21.6, 25, 100, 1.0, pitch=side * 32, size=400, bevel=0.2).box(27.1, 0, side * 28.3, 1.8, 100, 1.8, size=100, bevel=0.5).box(3, 0, side * 15.2, 6, 100, 1.4, size=400)
meshes['SM_Lamp_Shade'] = static_mesh('SM_Lamp_Shade', shade, enamel, None)
cheek = Shape().box(3.4, 0, 0, 6.8, 2.4, 31, size=400, bevel=0.4).box(10.5, 0, 0, 8, 1.2, 40, size=400).box(17.6, 0, 0, 7.4, 1.2, 48, size=400).box(23.8, 0, 0, 6.4, 1.2, 55, size=400)
meshes['SM_Lamp_Cheek'] = static_mesh('SM_Lamp_Cheek', cheek, enamel, None)

bar = Shape().box(0, 0, 0, 100, 100, 100)
meshes['SM_Bar'] = static_mesh('SM_Bar', bar, existing('M_Bar_Block'), bar, lods=False)

RESULT = report(meshes)
