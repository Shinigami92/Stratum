"""Cuts tests for saving and loading out of the way of the automatic player, so they follow every change of the route. Plain Python:  python Tools/make_save_tests.py
Then:  MAP=L_Strata Tools/run_save_check.sh <name> -StratumNoEnding

The first run plays a place up to a step and quits. The second one loads the game, stands at the last light sphere, checks what has to be as it was left and goes on to the end.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
# name: place, last step of the first run, step at which the second goes on, what it checks before
TESTS = {
    'strata_save_wheel': ('wheel', 'wait Wheel_Chain 1', 'expect Sphere_Hub', ['wait Bridge_Wheel 1', 'wait Wheel_Chain 1']),
    'strata_save_leaning': ('board', 'expect Sphere_Leaning', 'expect Sphere_Leaning', []),
    'strata_save_board': ('board', 'wait Board_Slide_B 1', 'expect Sphere_Board', ['wait Board_Bridge 1', 'wait Board_Slide_B 1']),
    'strata_save_lake': ('cistern', 'wait Cistern_Gate_3 1', 'expect Sphere_Tower', ['wait Cistern_Water_2 1', 'wait Cistern_Gate_2 1', 'wait Cistern_Gate_Loop 1', 'wait Cistern_Water_3 1']),
    'strata_save_seam': ('seam', 'wait Door_Plug 1', 'expect Sphere_Hum', ['wait Seam_Plug_Carriage 1', 'wait Door_Plug 1']),
    'strata_save_crane': ('crane', 'wait Loft_Gate 1', 'expect Sphere_Loft', ['wait Gantry 0', 'wait Brake_1 1', 'wait Loft_Shutter_1 1', 'wait Loft_Gate 1']),
    'strata_save_fans': ('fans', 'wait Fans_Door 1', 'expect Sphere_Axle', ['wait Fans_Gate_1_Pier 0', 'wait Fans_Gate_2_Left_Pier 0', 'wait Fans_Air 1', 'wait Fans_Door 1']),
    'strata_save_dawn': ('dawn', 'wait Dawn_Dust_West 1', 'expect Sphere_Corner', ['turn Dawn_Crane 1', 'wait Dawn_Hook 0', 'wait Dawn_Set 1', 'wait Dawn_Cage 1']),
    'strata_save_rift': ('builders', 'wait Builders_Step 1', 'expect Sphere_Rift', ['wait Builders_Great 1']),
    'strata_save_mist': ('mist', 'wait Mist_Gate 1', 'expect Sphere_Outpost', ['wait Mist_Gate 1']),
    'strata_save_stacks': ('stacks', 'wait Stacks_Column 1', 'expect Sphere_Stacks', ['wait Stacks_Column 1']),
    'strata_save_chain': ('chain', 'expect Sphere_Hollow', 'expect Sphere_Hollow', []),
    'strata_save_scale': ('chain', 'wait Chain_Bar_Across 1', 'expect Sphere_Hollow', ['wait Chain_Bar_Across 1']),
    'strata_save_blinds': ('blinds', 'wait Blinds_Door_Out 1', 'expect Sphere_Center', ['wait Blinds_Bolt_0 1', 'wait Blinds_Post 0', 'wait Blinds_Door_Out 1']),
    'strata_save_towers': ('blinds', 'wait Blinds_Door_In 1', 'expect Sphere_Outside', ['wait Blinds_Door_Out 1', 'wait Blinds_Door_In 1']),
    'strata_save_rise': ('rise', 'wait Rise_Door_Drums 1', 'expect Sphere_Rise', ['wait Rise_Town 0', 'wait Rise_Gate_Pier 0']),
    'strata_save_ring': ('ring', 'wait Ring_Shutter 1', 'expect Sphere_Ring', ['wait Ring_Door 1', 'wait Ring_Shutter 1']),
}
places, before, name = {}, {}, None
for line in (ROOT / 'strata_route.txt').read_text(encoding='utf-8').splitlines():
    if line.startswith('# place'):
        name = line.split()[2]
        places[name] = []
        before[name] = line.split()[-1]
    elif name and line.strip() and not line.startswith('#'):
        places[name].append(line)

def write(test, one, two):
    for number, lines in ((1, one), (2, two)):
        text = '\n'.join([f'# written by make_save_tests.py, do not edit. Run {number}: MAP=L_Strata Tools/run_save_check.sh {test} -StratumNoEnding', *lines])
        (ROOT / f'{test}_{number}.txt').write_text(text + '\n', encoding='utf-8', newline='\n')
    print(test, len(one), len(two))


for test, (place, last, first, checks) in TESTS.items():
    way = [l for l in places[place] if l != 'done']
    stop, go_on = way.index(last), way.index(first)
    used = {l for l in way[go_on:stop + 1] if l.split()[0] in ('use', 'crank')}        # done in the first run already
    later = dict(c.split()[1:3] for c in checks if c.startswith('wait'))
    used |= {l for l in way[go_on:stop + 1] if l.startswith('wait') and later.get(l.split()[1], l.split()[2]) != l.split()[2]}      # it was so on the way, but not at the end of the first run
    one = [f'# from {before[place]}'] + way[:stop + 1] + ['sleep 12', 'done']          # effects that still wait are not saved, their control can be used again then
    two = [first, f'shot loaded_{place} 0 0'] + checks + [l for l in way[go_on + 1:] if l not in used] + ['done']
    if test == 'strata_save_dawn':      # the cage is on the roof already, so it has to be called down before one can ride in it
        cage = max(i for i, l in enumerate(two) if l == 'wait Dawn_Cage 1')
        x, y, z = map(float, two[cage - 2].split()[1:])                        # in front of the cage. The button that calls it is 2.2 m beside that
        two[cage - 1:cage] = [f'walk {x - 74:.0f} {y - 224:.0f} {z:.0f}', 'use Button_Dawn_Cage_Start', 'wait Dawn_Cage 0', two[cage - 2], two[cage - 1], 'use Button_Dawn_Cage']
    write(test, one, two)

# Quits in the middle of the scale of `chain`: once with one plate on it, and once while the last one is still in the air. The first has to be as it was left and can be finished, the second is level at once
chain = [l for l in places['chain'] if l != 'done']
sphere, pulls = chain.index('expect Sphere_Hollow'), [i for i, l in enumerate(chain) if l.startswith('use Lever_Scale')]
begin = [f'# from Sphere_Hollow', 'part ' + chain[sphere - 1].split(' ', 1)[1]]
write('strata_save_scale_one', [*begin, *chain[sphere:pulls[0] + 1], 'sleep 9', 'done'],
      ['expect Sphere_Hollow', 'sleep 2', 'shot loaded_one 217.5 14', 'wait Chain_Bar_Across 0', *chain[pulls[0] + 1:], 'done'])
write('strata_save_scale_air', [*begin, *chain[sphere:pulls[-1] + 1], 'sleep 0.6', 'done'],
      ['expect Sphere_Hollow', 'sleep 2', 'shot loaded_air 217.5 14', 'wait Chain_Bar_Across 1', *chain[chain.index('wait Chain_Bar_Across 1') + 1:], 'done'])

# Quits while the town of `rise` is on its way: the lever stands on it, the last sphere is down on the pier. So the town has to come back by itself, with its gate open
blinds, rise = ([l for l in places[name] if l != 'done'] for name in ('blinds', 'rise'))
to_pier = [l for l in blinds[blinds.index('expect Sphere_Outside') + 1:] if not l.startswith(('shot', 'sleep'))]
pull = rise.index('use Lever_Rise')
pier = next(i for i, l in enumerate(rise) if l.startswith('walk'))
sphere = next(l for l in reversed(blinds[:blinds.index('expect Sphere_Outside')]) if l.startswith('walk')).split()[1:]
write('strata_save_ride',
      ['# from Sphere_Outside', 'part ' + ' '.join(sphere), 'expect Sphere_Outside', *to_pier, *rise[1:pull + 4], 'sleep 12', 'done'],
      ['expect Sphere_Outside', 'sleep 3', 'wait Rise_Gate_Pier 0', *(l for l in to_pier if not l.startswith('use')), rise[pier], 'wait Rise_Town 0', *rise[pier + 1:], 'done'])

# Quits while the player builds in `builders`: one stone is in its place and the next one hangs on the hook, half way to where it should go. The crane counts every use at once,
# so after loading it stands at the stop that it was going to, with its stone, and the rest of the row can be built from there
builders = [l for l in places['builders'] if l != 'done']
sphere, pull = builders.index('expect Sphere_Site'), builders.index('use Button_Site_Hook')
steps = [i for i, l in enumerate(builders) if l == 'use Button_Site_On']
write('strata_save_site',
      ['# from Sphere_Site', 'part ' + builders[sphere - 1].split(' ', 1)[1], *builders[sphere:steps[1] + 1], 'sleep 2', 'done'],
      ['expect Sphere_Site', 'sleep 1', *(l for l in builders[sphere + 1:pull] if l.startswith('walk')), 'shot loaded_site 0 -14', *builders[steps[1] + 1:], 'done'])

# Quits on the ropeway of loop L7, half way over the mist. After loading both cars stand where they were going to. So the one that left the roof has to be called back before it can be taken again
loops = (ROOT / 'strata_loops.txt').read_text(encoding='utf-8').split('# loop ')
cable = [l for l in next(b for b in loops if b.startswith('L7_Cable\n')).splitlines()[2:] if l.strip() and l != 'done']
pull, cars = cable.index('use Lever_Cable'), [i for i, l in enumerate(cable) if l.startswith('carrier')]
write('strata_save_cable',
      ['# from Sphere_Roof', cable[0], 'expect Sphere_Roof', *cable[1:cars[3] + 1], 'done'],
      ['expect Sphere_Roof', 'sleep 3', *(l for l in cable[1:pull + 1] if not l.startswith('shot')), 'sleep 9', cable[cars[-1]], 'sleep 2', *cable[pull:], 'done'])

# Quits in the yard of `line`, once with everything done and once 4 s after the last push, while the row rolls back with the player and the train goes down. After loading the player is on the
# balcony again, and everything has to be as at the end. The way of the first run is gone then, so the second one takes the one that is open now
line = [l for l in places['line'] if l != 'done']
sphere, push, down = line.index('expect Sphere_Yard'), line.index('use Lever_Wagon_4'), line.index('turn Line_Drawbridge 1')
across = [f'walk {x - 11600} {y + 22000} {z - 45200}' for x, y, z in ((400, 50, 0), (420, -385, 0), (420, -1500, -600), (900, -1700, -600), (900, -2600, -600), (1695, -2600, -600), (1695, -1700, -600), (2300, -1700, -600),
                                                                   (2530, -1700, -600), (2820, -1700, -600), (3245, -1700, -600), (3245, 150, -600))]
ends = ['wait Line_Row_1 1', 'wait Line_Row_2 1', 'wait Line_Row_3 0', 'wait Line_Crane 1', 'wait Line_Door_Home 1', 'wait Line_Grille_End_L 1', 'wait Line_Door_Porch 1', 'gone Line_Drop_0', 'gone Line_Drop_5']
for test, stop in (('strata_save_yard', down), ('strata_save_push', push)):
    write(test,
          [f'# from {before["line"]}', *line[:stop + 1], 'sleep 12' if stop == down else 'sleep 4', 'done'],
          ['expect Sphere_Yard', 'shot loaded_line 0 -11', 'sleep 3', *ends, *across, *line[down:], 'done'])
