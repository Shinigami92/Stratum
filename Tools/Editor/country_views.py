"""Writes Tools/country_views.txt: from every place that sees far, a picture towards each landmark of country.py. The same thing has to be there, in the right direction, from all of them.
    python Tools/Editor/country_views.py; LOOPFILE=Tools/country_views.txt PAWNS=Flat Tools/run_strata.sh Far loops
The picture is called <landmark>_<bearing>, a landmark is in its middle. Those close together share one."""
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import country

# Where one stands (cm of the map), and the sphere of the place
EYES = (('dawn', 'Sphere_Roofs', 994300, -42220, -34700), ('mist', 'Sphere_Roofs', 1005550, -67800, -34200), ('stacks', 'Sphere_Outpost', 1025560, -69900, -29300),
        ('house', 'Sphere_Roof', 1037340, -67800, -30200), ('tower', 'Sphere_Hollow', 1057340, -67800, -28900), ('rise', 'Sphere_Outside', 1085600, -64320, 11500), ('roofs', 'Sphere_Roofs', 991910, -40040, -34700))
BEFORE = {'rise': ('part 1085700 -65740 11500', 'place 1085700 -65740 11500', 'wait Rise_Door_Drums 1', 'walk 1085700 -65300 11500', 'walk 1085600 -64320 11500')}        # there is a door in front of it
MORE = {'roofs': (('crack', 100, 12), ('crack_left', 125, 12)), 'dawn': (('crack', 118, 8),),
        'house': (('window', 3, 34),), 'stacks': (('window', 0, 22),)}        # what else is out there: name, yaw, pitch
SKIP = {'rise': ('wall',)}              # stands in it

if __name__ == '__main__':
    lines = ['# Written by Tools/Editor/country_views.py']
    for name, sphere, x, y, z in EYES:
        lines += [f'# loop {name}', f'# from {sphere}', *(BEFORE.get(name) or (f'part {x} {y} {z}', f'place {x} {y} {z}')), 'sleep 3']
        found = sorted((country.bearing((x / 100, y / 100), n)[0], n) for n in country.LANDMARKS if n not in SKIP.get(name, ()))
        while found:
            group = [f for f in found if f[0] - found[0][0] < 24]
            found = found[len(group):]
            yaw = sum(f[0] for f in group) / len(group)
            lines += [f'shot {"_".join(f[1] for f in group)} {yaw:.1f} 6']
        lines += [f'shot {what} {yaw} {pitch}' for what, yaw, pitch in MORE.get(name, ())] + ['done']
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'country_views.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
