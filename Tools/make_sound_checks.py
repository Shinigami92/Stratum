"""Writes Tools/sound_checks_strata.txt: places of L_Strata where one listens, for Tools/run_sound_check.sh. Plain Python.

    python Tools/make_sound_checks.py

Every lever is heard from where the player stands while pulling it: two seconds before, then what the lever does. Where that is, and which light sphere comes before it,
is read from Tools/strata_route.txt, so run this again when a place was built anew. FAR are places with something large in the distance, where nothing is pulled.
"""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
# Lever: seconds that are recorded, from two seconds before
LEVERS = {'Lever_Tank': 8, 'Lever_Power': 14, 'Lever_Descent': 12, 'Lever_Weights': 14, 'Lever_Supply': 16, 'Chain_Valve_2': 12, 'Lever_Plug': 14, 'Lever_Wind': 16,
          'Lever_Seam_1': 10, 'Lever_Plate': 18, 'Lever_Beacons': 24, 'Lever_Column': 16, 'Lever_Towers': 24, 'Lever_Ring': 16}
# Name: sphere it begins at, where one stands (None: at the sphere), seconds
FAR = {'far_deep': ('Sphere_Lookout', None, 14), 'far_horizon': ('Sphere_Dawn', None, 14), 'far_stacks': ('Sphere_Roof', None, 14), 'far_chain': ('Sphere_Hollow', None, 14),
       'far_mist': ('Sphere_Mist', None, 12), 'far_rise': ('Sphere_Rise', None, 12), 'quiet_seam': ('Sphere_Seam', None, 8), 'quiet_spiral': ('Sphere_Spiral', None, 8)}

out = ['# What can be heard where in L_Strata. Written by Tools/make_sound_checks.py, played by Tools/run_sound_check.sh']
sphere, stand, after = None, None, {}
for line in (HERE / 'strata_route.txt').read_text(encoding='utf-8').splitlines():
    w = line.split()
    if not w or w[0].startswith('#'):
        continue
    if w[0] in ('walk', 'place', 'part', 'sprint') and len(w) >= 4:
        stand = w[1:4]
    elif w[0] == 'climb':
        stand = None
    elif w[0] == 'expect':
        sphere = w[1]
        after.setdefault(sphere, stand)
    elif w[0] == 'use' and w[1] in LEVERS and stand:
        seconds = LEVERS.pop(w[1])
        out += [f'# loop {w[1]}', f'# from {sphere}', f'part {" ".join(stand)}', 'sleep 3', f'listen {w[1]} {seconds}', 'sleep 2', f'use {w[1]}', 'done']
for name, (ball, place, seconds) in FAR.items():
    place = place or after.get(ball)
    if place:
        out += [f'# loop {name}', f'# from {ball}', f'part {" ".join(map(str, place))}', 'sleep 3', f'record {name} {seconds}', 'done']
    else:
        print(f'{name}: nothing is known about {ball}')
if LEVERS:
    print('Not in the route:', ', '.join(LEVERS))
(HERE / 'sound_checks_strata.txt').write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
print(sum(l.startswith('# loop') for l in out), 'places')
