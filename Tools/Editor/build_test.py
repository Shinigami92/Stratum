"""L_Test: every kind of control in the look of every stratum side by side, a course for walking, jumping and climbing, and the usual mechanisms. Only for testing, not in the
packaged game. Nothing in here gives anything away. Units are cm.

    Tools/test_level.sh build           this script. The kits come first, see docs/spoilers/WORLD_ROUTE.md
    Tools/test_level.sh                 the automatic player with both pawns, Tools/test_level.txt, which this script writes
    Tools/play.ps1 -Test [-Flat]        for a person

One hall, x 0 to 5080. The player begins at its low end and looks along +X.

    y  600     six bays, open towards the hall, one per stratum with its surfaces, its light and its air. On the back wall of each, from the left as one looks at it:
               Button, Crank, Chain, Lever_Both (up and down), Lever_Back (springs back up), Lever (stays down). What works moves the small light above it
    y -500     50 m to walk straight ahead, between two lines on the floor
    y -1200    the course: steps of 25 cm, gaps of 1.5 m, 2.4 m and 3 m, a ladder of 4 m, then drops of 2.4 m, 2 m, 1.1 m and 0.5 m. Beside the ladder 6 m down, too deep
    y -2300    a door, a lift to a gallery, a platform that goes to and fro by itself
    y -3000    something that turns, two buttons that only work together, a lamp for the hand
"""
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import surface_lib
import loose_lib
importlib.reload(place_lib)
importlib.reload(surface_lib)
importlib.reload(loose_lib)
import strata
from place_lib import ACT, COLD, L, WARM

NAME, FILE = 'L_Test', f'{HERE}/../test_level.txt'

# One place that is always loaded: no data layer, nothing for the connections of L_Strata
strata.PLACES['test'] = dict(stage=1, at=(0, 0, 0), yaw=0, box=(0, 51, -34, 7, 0, 10), mood='inside')
place_lib.strata.PLACES['test'] = strata.PLACES['test']
place_lib.strata.MAP = NAME
place_lib.layer = lambda name, problems: (None, None)
place_lib.LINKS = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'TestLevel'


class Level(place_lib.Place):
    look = 'shaft'              # of the controls that come next

    def styled(self, name):
        return name if self.look == 'shaft' else f'{name}_{self.look.capitalize()}'

    def areas(self):
        pass


p = Level('test')
p.backdrop(100000.0)
p.exposure(2.0)
p.put(p.spawn(unreal.StratumAtmosphere, 'Atmosphere', 'Test/Light'), dust_mesh=p.mesh('SM_Air'))

# --- Hall and bays --------------------------------------------------------------------------------------------------------

BAY, WALL, DEEP, HIGH = 800, 40, 600, 420                 # inside of a bay
END = 6 * (BAY + WALL) + WALL                             # 5080
LOW_Y, ROOF = -3400, 1000
LOOKS = {                                                 # the stratum, its mood in strata.MOODS, the color and the strength of its lamp
    'shaft': ('shaft', COLD, 11), 'works': ('works', WARM, 13), 'cisterns': ('cisterns', (150, 225, 215), 10),
    'layer': ('layer', WARM, 6), 'mist': ('mist', COLD, 12), 'planet': ('planet', (255, 226, 190), 12),
}
KINDS = ('Lever', 'Lever_Back', 'Lever_Both', 'Chain', 'Crank', 'Button')
PLACES = dict(zip(KINDS, (90, 210, 330, 450, 580, 710)))   # along the back wall

p.room('Hall', 0, END, LOW_Y, 0, 0, ROOF, sides='-x+x-y', floor=False)
p.block('Hall', -100, END + 100, LOW_Y - 100, 0, -100, 0)
p.block('Hall', -100, END + 100, 0, 740, HIGH + 40, ROOF + 100)
p.mood('Hall', -100, END + 100, LOW_Y - 100, 0, -100, ROOF, blend=0.8, priority=-1)
p.zone('Hall', 0, END, LOW_Y, -60, -50, ROOF)
for i in range(3):
    for y, z in ((-700, 0), (-1900, 0), (-2950, 0)):
        p.ceiling_lamp(f'Hall_{i}_{-y}', 850 + 1700 * i, y, ROOF - 100, intensity=60, radius=2300, length=300, color=COLD)
for y in (-620, -380):
    p.block('Lines', 300, END - 60, y - 3, y + 3, -1, 0.8, False)          # to see whether one walks straight

bays = {}
for i, (look, (mood, color, strength)) in enumerate(LOOKS.items()):
    p.look = look
    x0 = WALL + i * (BAY + WALL)
    x1, group = x0 + BAY, f'Bay_{look}'
    bays[look] = x0
    p.block(group, x0 - WALL / 2, x1 + WALL / 2, 0, DEEP + 100, -100, 0)
    p.block(group, x0 - WALL / 2, x1 + WALL / 2, 0, DEEP + 100, HIGH, HIGH + 40)
    p.block(group, x0 - WALL / 2, x1 + WALL / 2, DEEP, DEEP + 100, 0, HIGH)
    for x in (x0 - WALL / 2, x1):
        p.block(group, x, x + WALL / 2, 0, DEEP, 0, HIGH)
    p.mood(look, x0 - 20, x1 + 20, -60, DEEP + 20, -50, HIGH + 20, like=mood, blend=0.8)
    p.zone(look, x0 - 20, x1 + 20, -60, DEEP + 20, -50, HIGH + 20)
    p.ceiling_lamp(f'Bay_{look}', x0 + 400, 330, HIGH - 60, yaw=90, intensity=strength, radius=1000, color=color)

    name = look.capitalize()
    for kind in KINDS:
        x, label = x0 + PLACES[kind], f'{kind}_{name}'
        # What works moves a small light up in its slot
        p.block(f'{group}/Slot', x - 9, x + 9, DEEP - 3, DEEP, 262, 372, False)
        p.mover(f'Light_{label}', 'SM_LightStrip_Warm', x, DEEP - 6, 282, (0, 0, 70), 90, -90, None, (0.5, 0.03, 1.0))
        on, off, turn = ([(L(f'Light_{label}'), action, 0.1)] for action in (ACT.MOVE_TO_END, ACT.MOVE_TO_START, ACT.TOGGLE))
        if kind == 'Lever':
            if name == 'Works':         # the only one that lets off steam
                p.jet('Jet_Works', x - 66, DEEP - 6, 232, -60, 12)
                on = [*on, (L('Jet_Works'), ACT.POWER_ON, 0.1)]
            p.lever(label, x, DEEP, 125, -90, on, link=True)
        elif kind == 'Lever_Back':
            p.lever(label, x, DEEP, 125, -90, turn, once=False)
        elif kind == 'Lever_Both':
            p.lever(label, x, DEEP, 125, -90, on, back=off)
        elif kind == 'Chain':
            a = p.chain(label, x, DEEP - 62, 150, -90, turn if i % 2 else on, up=HIGH - 150)
            p.put(a, once=not i % 2)                       # every second one springs back
        elif kind == 'Crank':
            p.crank(label, x, DEEP, 112, -90, driven=L(f'Light_{label}'), turns=1.5)
        else:
            p.button(label, x, DEEP, 125, -90, turn)
p.look = 'shaft'

p.player_start(250, -500, 0)
p.sphere('Sphere_Test', 0, -500, 0, 0, view=0)

# --- The course -----------------------------------------------------------------------------------------------------------

CY, HALF, UP, TOP = -1200, 160, 200, 600


def slab(x0, x1, top):
    p.block('Course', x0, x1, CY - HALF, CY + HALF, 0, top)


for i in range(8):
    slab(500 + 40 * i, 540 + 40 * i, 25 * (i + 1))
STONES = ((820, 1200), (1350, 1730), (1970, 2350), (2650, 3100))           # gaps of 1.5 m, 2.4 m and 3 m
for x0, x1 in STONES:
    slab(x0, x1, UP)
slab(3100, 3500, TOP)
p.ladder('Ladder_Test', 3100, CY, UP, 180, TOP - UP)
DROPS = ((3500, 3850, 360), (3850, 4200, 160), (4200, 4500, 50))
for x0, x1, top in DROPS:
    slab(x0, x1, top)
p.sphere('Sphere_Course', 0, CY, 0, 0, view=0)

# --- Mechanisms -----------------------------------------------------------------------------------------------------------

# A door in a wall of its own, with a button on both sides
DX, DY = 900, -2100
for x0, x1, z0 in ((600, DX - 120, 0), (DX + 120, 1200, 0), (DX - 120, DX + 120, 260)):
    p.block('Door', x0, x1, DY - 40, DY + 40, z0, 600)
p.door('Door_Test', DX, DY, 0, 90, opens='control')
p.button('Button_Door', DX + 190, DY + 40, 125, 90, [(L('Door_Test'), ACT.TOGGLE, 0)])
p.button('Button_Door_Behind', DX + 190, DY - 40, 125, -90, [(L('Door_Test'), ACT.TOGGLE, 0)])

# Lift, gallery, and a platform between its two halves
LX, LY, GALLERY = 1800, -2300, 400
PART_1, PART_2, WIDE = (LX + 260, 2900), (3900, 4700), 150
p.lift('Lift_Test', LX, LY, 0, GALLERY, speed=200, calls=[(1440, LY - 330, 180, 'start'), (PART_1[0] + 210, LY - WIDE - 40, 90, 'end')])
p.stand('Stands', 1440, LY - 330, 0, 180)
for x0, x1 in (PART_1, PART_2):
    p.block('Gallery', x0, x1, LY - WIDE, LY + WIDE, GALLERY - 40, GALLERY)
    for x in (x0 + 30, x1 - 30):
        for y in (LY - WIDE + 30, LY + WIDE - 30):
            p.block('Gallery', x - 20, x + 20, y - 20, y + 20, 0, GALLERY - 40)
    p.rail('Gallery/Rail', x0 + 5, LY + WIDE - 5, x1 - 5, LY + WIDE - 5, GALLERY)
    p.rail('Gallery/Rail', x0 + 5, LY - WIDE + 5, x1 - 5, LY - WIDE + 5, GALLERY)
p.stand('Stands', PART_1[0] + 210, LY - WIDE - 40, GALLERY, 90, sunk=GALLERY)
SIZE, GAP = 300, 12
WAY = PART_2[0] - PART_1[1] - SIZE - 2 * GAP
p.mover('Platform_Test', 'SM_Block', PART_1[1] + GAP + SIZE / 2, LY, GALLERY - 20, (WAY, 0, 0), 180, sounds='weight', scale=(SIZE / 100, SIZE / 100, 0.4), cycle_pause=4.5, cycle_ramp=1.5,
        loop_volume=0.3, sound_radius=1500.0)
p.ladder('Ladder_Gallery', PART_2[1], LY, 0, 0, GALLERY)

# Something to stand on that turns. The view must not turn with it
TX, TY = 1000, -3000
p.turntable('Turntable_Test', 'SM_Deck_Slab', TX, TY, 18, (0, 90, 180, 270), speed=12)
p.stand('Stands', TX + 330, TY, 0, 0)
p.button('Button_Turntable', TX + 330, TY, 125, 0, [(L('Turntable_Test'), ACT.TOGGLE, 0)])

# Two buttons that only work together, and a way into the light
for i, x in enumerate((2000, 2300)):
    p.button(f'Button_Pair_{i}', x, LOW_Y, 125, 90, [(L('Relay_Test'), ACT.POWER_ON, 0)], once=True)
p.light_row('Row_Pair', [(1950 + 200 * i, LOW_Y + 30, 260, 90) for i in range(3)], interval=0.3)
p.relay('Relay_Test', 2150, LOW_Y + 100, 100, 2, [(L('Row_Pair'), ACT.POWER_ON, 0.2)])
p.light_row('Row_Trigger', [(3000 + 250 * i, LOW_Y + 30, 260, 90) for i in range(5)], interval=0.25)
p.trigger('Trigger_Test', 2850, 3150, LOW_Y, LOW_Y + 500, 0, 250, [(L('Row_Trigger'), ACT.POWER_ON, 0.1)])
# A lamp that goes out in steps, and its cord
_, cord = p.cord_lamp('Lamp_Home', 'Cord_Home', 3750, LOW_Y, 212, 90, 97, (3750, LOW_Y + 300, 260), once=False)
p.link(cord, after=[L('Button_Pair_1')])          # until then it has no power, and the lamp only answers
p.button('Button_Home', 3600, LOW_Y, 125, 90, [(L('Lamp_Home'), ACT.POWER_OFF, 0)])
p.block('Hall/Shelf', 4240, 4360, LOW_Y, LOW_Y + 50, 60, 100)
p.lamp_to_take('Lamp_Test', 4300, LOW_Y + 25, 109.2, 90)
p.single('Hall_Motes', 'SM_Dust', 4300, LOW_Y + 200, 0)         # the menu test looks whether the setting turns it off

# One of every loose thing on a bench. What one takes with the hand lies at the height of a table
LOOSE_X = sorted(name for name in loose_lib.LOOSE if name.startswith('SM_Loose_'))
LOOSE_X = {name: 4440 + 570 / (len(LOOSE_X) - 1) * i for i, name in enumerate(LOOSE_X)}          # between the shelf and the end of the floor
p.block('Hall/Bench', min(LOOSE_X.values()) - 40, max(LOOSE_X.values()) + 40, LOW_Y, LOW_Y + 60, 0, 78)
p.thing_to_take('Loose_Rider', 'SM_Loose_Stone_2', LX + 45, LY - 60, 0.5, 30)       # goes up with the lift
for name, x in LOOSE_X.items():
    p.thing_to_take('Loose_' + name.replace('SM_Loose_', ''), name, x, LOW_Y + 34, 78, 90)

# --- The automatic player -------------------------------------------------------------------------------------------------

HEAD = '''# L_Test, written by Tools/Editor/build_test.py. Tools/test_level.sh plays it'''
lines = [HEAD]


def loop(name, x, y, z=0):
    """What follows is a test of its own, so several can run at the same time."""
    p.route.clear()
    p.go('part', x, y, z)
    p.go('sleep', 0.5)


def end(name):
    lines.extend(['', f'# loop {name}', '# from -', *p.route, 'done'])


def stand_at(look, kind, away=78):
    p.go('walk', bays[look] + PLACES[kind], DEEP - away - (62 if kind == 'Chain' else 0), 0)


TURNS = ((25, 0, 0), (-10, -15, -60), (0, 0, 0), (40, 0, -30), (10, 0, -20), (20, 10, 0))     # how the hand is turned: from above, from the side, straight
for number, looks in enumerate((('shaft', 'works', 'cisterns'), ('layer', 'mist', 'planet'))):
    loop('Controls', bays[looks[0]] + 90, 300)
    for look in looks:
        turn = TURNS[list(LOOKS).index(look)]
        name = look.capitalize()
        if look != looks[0]:
            p.go('walk', bays[look] + 90, -120, 0)
        p.go('walk', bays[look] + 90, 300, 0)
        for kind in KINDS:
            stand_at(look, kind)
            if kind == 'Crank':
                p.go('crank', f'Crank_{name}', *(['knob'] if look in ('works', 'mist') else []))
            elif kind == 'Button':
                p.go('use', f'Button_{name}')
            else:
                p.go('pull', f'{kind}_{name}', *turn)
                if kind == 'Lever_Both':
                    p.go('pull', f'{kind}_{name}', *turn)                # and up again
        p.go('walk', bays[look] + 400, 300, 0)
        p.go('shot', f'bay_{look}', 90, 0)
        p.go('walk', bays[look] + 400, -120, 0)
    end(f'Controls_{number + 1}')

loop('Walking', 250, -500)
for more in ('head 15 0 1 60 60', 'kept 15 0 1 60 0', 'hand 15 0 1 0 -40 -40', 'hand 15 0 1 30 -10 -40', 'head 15 0.25 1 0 0', 'head 15 1 1 0 36', 'head 15 0 -1 0 180', 'head 15 1 0 0 90',
             'head 0 0.25 1 0 14', 'head 0 1 1 0 45'):
    p.go('place', 800, -500, 0)
    p.go('sleep', 0.3)
    p.go('stick', more=' ' + more)
p.go('mark')
p.go('walk', 250, CY, 0)
p.go('expect', 'Sphere_Course')
p.go('walk', 1000, CY, UP)
for (_, a), (b, _) in zip(STONES, STONES[1:]):
    p.go('jump', a - 40, CY, b + 90, CY, UP)
p.go('climb', 3100, CY, UP, TOP, 180)
p.go('walk', 3300, CY, TOP)
p.go('shot', 'tower', 0, -20)
p.fall_zone('Fall_Open', 3100, 3500, CY + HALF + 40, CY + 700, -50, TOP - 100, (3300, CY, TOP), 0, no_way_out=False)       # leads back whoever falls deeper, but from here there is a way on
p.go('drop', 3300, CY + 100, 3300, CY + 290, 0)          # 6 m are a jump, not a fall: one lands and goes on, also in a fall zone
p.go('at', 3300, CY + 290, 0)
p.go('place', 3300, CY, TOP)
p.fall_zone('Fall_Test', 3100, 3500, CY - 700, CY - HALF - 40, -50, TOP - 100, (3300, CY, TOP), 0, no_way_out=True)       # on the other side is a pit, and that leads back
p.go('fall', 3300, CY - 420, more=' Fall_Test')
p.go('place', 3300, CY, TOP)
for (x0, x1, top) in (*DROPS, (4500, 4900, 0)):
    p.go('drop', x0 - 60, CY, x0 + 130, CY, top)
end('Walking')

# Two flights of stairs one behind the other, 10 m down, beside the hall. All of it is one fall zone that nobody gets out of, and next to the stairs lies a real hole. Down the stairs one
# may jump as fast as one likes, because there is always a step below. Into the hole a jump of 4 m has to lead back
SX, SY, STEP, RUN = END + 600, -1750, 500, 800            # beginning of the upper floor, middle of the stairs, height and length of a flight
EDGE, PIT = SX + 500, -1370
p.block('Stairs', SX, SX + 3200, -2000, -1000, -100, 0)
p.block('Stairs', SX, EDGE, -2000, -1000, 0, 2 * STEP)
p.block('Stairs/Pit', EDGE, EDGE + 1400, PIT - 170, PIT + 170, 0, 2 * STEP - 400)
for i in (1, 0):
    p.add('Stairs/Flight', 'SM_Stair', EDGE + (2 - i) * RUN, SY, i * STEP - 0.5, yaw=180, collide=True)
p.zone('Stairs', SX, SX + 3200, -2000, -1000, -50, ROOF + 400)
p.mood('Stairs', SX, SX + 3200, -2000, -1000, -100, ROOF + 400, blend=0.8, priority=-1)
for x, z in ((SX + 250, 1300), (EDGE + 900, 900), (EDGE + 2100, 500)):
    p.lamp(f'Stairs_{x}', x, -1150, z, 40, 1600, color=COLD, strip=0)
p.fall_zone('Fall_Stairs', EDGE, SX + 3200, -2000, -1000, -50, 2 * STEP - 20, (SX + 200, PIT, 2 * STEP), 0, no_way_out=True)
loop('Stairs', SX + 60, SY, 2 * STEP)
p.go('leap', EDGE - 40, SY, SX + 2500, SY, 0)
p.go('place', SX + 60, PIT, 2 * STEP)
p.go('leap', EDGE - 40, PIT, EDGE + 900, PIT, more=' back')
p.go('place', SX + 60, PIT, 2 * STEP)
p.go('fall', EDGE + 300, PIT, more=' Fall_Stairs')
end('Stairs')

# --- Where a fall leads back to: 100 m of walkway with a light at each end and three holes beside it. See AStratumCharacterBase::FindReturn ---
FX, FY, WALK = END + 600, -3900, 600
p.block('Falls', FX, FX + 11000, FY - 150, FY + 150, WALK - 60, WALK)
p.sphere('Sphere_Falls', FX + 20, FY, WALK, 0, view=0)
p.sphere('Sphere_Falls_2', FX + 10980, FY, WALK, 180, view=180)
p.zone('Falls', FX, FX + 11000, FY - 1000, FY + 500, -50, ROOF + 400)
p.mood('Falls', FX, FX + 11000, FY - 1000, FY + 500, -100, ROOF + 400, blend=0.8, priority=-1)
for i in range(6):
    p.lamp(f'Falls_{i}', FX + 1000 + 1900 * i, FY + 130, WALK + 320, 40, 1500, color=COLD, strip=0)
# 20 m from the light, a floor in sight. The place of the zone is one where nobody has been yet, so it must not be taken
p.block('Falls/Pit', FX + 1600, FX + 2400, FY - 900, FY - 150, WALK - 480, WALK - 380)
p.fall_zone('Fall_Near', FX + 1400, FX + 2600, FY - 1000, FY - 155, 0, WALK - 10, (FX + 4000, FY, WALK), 0, no_way_out=True)
# 75 m from the light, and the place of the zone is right behind. Water below
wet = p.fall_zone('Fall_Own', FX + 6900, FX + 8100, FY - 1000, FY - 155, 0, WALK - 10, (FX + 7000, FY, WALK), 0, no_way_out=True)
p.single('Falls_Water', 'SM_Water_Disc', FX + 7500, FY - 600, WALK - 330)
p.link(wet, water=place_lib.L('Falls_Water'))
p.block('Falls/Catch', FX + 6900, FX + 8100, FY - 1000, FY - 155, WALK - 590, WALK - 570)          # as below the lake of `cistern`
# 95 m, and the place of the zone is 30 m behind: the ledge from where the player fell. Nothing below, so the body has left the zone before the fall counts
p.fall_zone('Fall_Far', FX + 8900, FX + 10100, FY - 1000, FY - 155, 0, WALK - 10, (FX + 6500, FY, WALK), 0, no_way_out=True)
# The walkway is also the only place that is long enough to run at full speed: every way to run that the menu offers, with the speed on a screen and in a headset. The right stick only counts in a hand
loop('Running', FX + 300, FY, WALK)
for i, (style, button, flat, vr) in enumerate((('always', 'none', 560, 430), ('always', 'hold', 400, 300), ('hold', 'none', 400, 300), ('hold', 'hold', 560, 430), ('hold', 'tap', 400, 300),
                                               ('toggle', 'tap', 560, 430), ('toggle', 'twice', 400, 300), ('stick', 'push', 400, 430), ('stick', 'hold', 400, 300))):
    p.go('run', style)
    p.go('sleep', 1)
    p.go('pace', FX + 1300 + 1000 * i, FY, more=f' {button} {flat} {vr}')
end('Running')
loop('Falls', FX + 900, FY, WALK)
p.go('walk', FX + 250, FY, WALK)
p.go('expect', 'Sphere_Falls')
for x, zone, way in ((2000, 'Fall_Near', 'sphere'), (7500, 'Fall_Own', 'zone'), (9500, 'Fall_Far', 'ledge')):
    p.go('walk', FX + x, FY, WALK)
    p.go('fall', FX + x, FY - 450, more=f' {zone} {way}')
p.go('walk', FX + 10750, FY, WALK)
p.go('expect', 'Sphere_Falls_2')
p.go('place', FX + 900, FY, WALK)         # visited once more, so it counts again
p.go('walk', FX + 250, FY, WALK)
p.go('expect', 'Sphere_Falls')
p.go('walk', FX + 2000, FY, WALK)
p.go('fall', FX + 2000, FY - 450, more=' Fall_Near sphere')
end('Falls')

# Small towers of loose pieces, each on a table of its own. A hammer is thrown at the first one, a hand pushes the second one over, the third one is hit by a hammer that is held, the next one
# is used: without a hand nobody can be careful, so there it comes down. From the last one the highest piece is taken, and the rest stays
KX, KY, KZ = END + 600, -2700, 44
p.block('Stack', KX, KX + 1000, -3200, -2400, -100, 0)
p.zone('Stack', KX, KX + 1000, -3200, -2400, -50, 400)
p.mood('Stack', KX, KX + 1000, -3200, -2400, -100, 400, blend=0.8, priority=-1)
p.lamp('Stack_Light', KX + 500, -3000, 330, 14, 1100, color=COLD, strip=0, shadows=True)
STACKS = {name: KX + 100 + 200 * i for i, name in enumerate(('Throw', 'Push', 'Held', 'Used', 'Care'))}
for name, x in STACKS.items():
    p.block('Stack/Table', x - 58, x + 58, KY - 44, KY + 44, 0, KZ)
    p.loose_stack(f'Stack_{name}', x, KY, KZ, loose_lib.tower() + [('SM_Loose_Cut_1', -48, -36 + 8.2 * i, 0, 5 * i) for i in range(8)])
p.thing_to_take('Stack_Hammer', 'SM_Loose_Hammer', STACKS['Throw'] + 45, KY - 210, 0, 130)
p.thing_to_take('Stack_Hammer_2', 'SM_Loose_Hammer', STACKS['Held'] + 40, KY - 130, 0, 130)
# The other loose things, on a bench of their own: the one in the hall is full
SMALL_X = {name: KX + 160 + 50 * i for i, name in enumerate(sorted(name for name in loose_lib.LOOSE if name not in LOOSE_X))}
p.block('Stack/Bench', min(SMALL_X.values()) - 40, max(SMALL_X.values()) + 40, -3200, -3140, 0, 78)
for name, x in SMALL_X.items():
    p.thing_to_take('Loose_' + name, name, x, -3166, 78, 90)
loop('Small', KX + 100, -3000)
for name, x in SMALL_X.items():
    p.go('walk', x, -3075, 0)
    p.go('carry', 'Loose_' + name, x, -3112, 112, name.lower())
    p.go('walk', x, -3000, 0)
end('Small')
loop('Stack', STACKS['Throw'], KY - 240)
p.go('shot', 'stack_start', 90, -20)
p.go('stack', 'Stack_Throw', 60, 63, more=' both')
p.go('throw', 'Stack_Hammer', 90, 3.5, 0.5)
p.go('stack', 'Stack_Throw', 0, 45, more=' vr stack_thrown')
p.go('walk', STACKS['Push'], KY - 95, 0)
p.go('touch', STACKS['Push'], KY + 12, KZ + 36, 0, 90, 0, more=' 0')
p.go('stack', 'Stack_Push', 0, 45, more=' vr stack_pushed')
p.go('walk', STACKS['Held'], KY - 95, 0)
p.go('carry', 'Stack_Hammer_2', STACKS['Held'], KY + 5, KZ + 34)
p.go('stack', 'Stack_Held', 0, 45, more=' vr stack_held')          # on the screen it is held so close to the eyes that it does not reach the tower
p.go('walk', STACKS['Used'], KY - 95, 0)
p.go('use', 'Stack_Used')
p.go('stack', 'Stack_Used', 0, 45, more=' flat stack_used')
p.go('stack', 'Stack_Used', 0, 63, more=' vr stack_used')           # a piece from the middle with a hand: some of it may come down
p.go('walk', STACKS['Care'], KY - 95, 0)
p.go('carry', 'Stack_Care', STACKS['Care'] - 8, KY - 8, KZ + 82, more=' stack_care')
p.go('stack', 'Stack_Care', 50, 63, more=' both stack_care')
end('Stack')

loop('Mechanisms', DX, DY + 300)
p.go('walk', DX + 190, DY + 120, 0)
p.go('use', 'Button_Door')
p.go('wait', 'Door_Test', 1)
p.go('walk', DX, DY + 150, 0)
p.go('walk', DX, DY - 200, 0)
p.go('walk', 1350, LY - 330, 0)
p.go('use', 'Button_Lift_Test_Start')
p.go('walk', 1350, LY, 0)
p.go('walk', LX, LY + 60)
p.go('use', 'Button_Lift_Test')
p.go('wait', 'Lift_Test', 1)
p.go('carry', 'Loose_Rider', LX + 40, LY - 30, GALLERY + 110)
p.go('walk', PART_1[0] + 210, LY, GALLERY)
p.go('walk', PART_1[1] - 90, LY, GALLERY)
p.go('arrive', 'Platform_Test', 0)
p.go('walk', PART_1[1] + GAP + SIZE / 2, LY, GALLERY)
p.go('arrive', 'Platform_Test', 1)
p.go('walk', PART_2[0] + 200, LY, GALLERY)
p.go('place', 4950, LY, 0)
p.go('climb', PART_2[1], LY, 0, GALLERY, 0)
p.go('shot', 'gallery', 180, -8)
p.go('place', 4600, LOW_Y + 300, 0)
p.go('walk', 4300, LOW_Y + 110, 0)
p.go('use', 'Lamp_Test')
p.go('lamp', 0)
p.go('lamp', 1)
p.go('walk', 3600, LOW_Y + 90, 0)
p.go('use', 'Button_Home')
p.go('sleep', 8)
p.go('walk', 3740, LOW_Y + 190, 0)
p.go('shot', 'lamp_out', -90, 0)
p.go('use', 'Cord_Home')
p.go('lit', 'Lamp_Home', 'try')
p.go('sleep', 0.15)
p.go('shot', 'lamp_tries', -90, 0)
p.go('lit', 'Lamp_Home', 0)
p.go('walk', 3000, LOW_Y + 300, 0)
p.go('sleep', 2)
p.go('shot', 'trigger', -60, 5)
for i, x in enumerate((2300, 2000)):
    p.go('walk', x, LOW_Y + 90, 0)
    p.go('use', f'Button_Pair_{1 - i}')
p.go('sleep', 1.5)
p.go('shot', 'pair', -60, 5)
p.go('walk', 3740, LOW_Y + 190, 0)
p.go('use', 'Cord_Home')
p.go('lit', 'Lamp_Home', 1)
p.go('sleep', 3)
p.go('shot', 'lamp_on', -90, 0)
p.go('walk', TX + 410, TY, 0)
p.go('use', 'Button_Turntable')
p.go('turn', 'Turntable_Test', 1)
end('Mechanisms')

loop('Loose', 4700, LOW_Y + 400)
for i, (name, x) in enumerate(LOOSE_X.items()):
    label = 'Loose_' + name.replace('SM_Loose_', '')
    p.go('walk', x, LOW_Y + 125, 0)
    p.go('carry', label, x, LOW_Y + 88, 112, label.lower())
    p.go('walk', x, LOW_Y + 200, 0)
p.go('walk', LOOSE_X['SM_Loose_Stone_1'], LOW_Y + 200, 0)
end('Loose')

loop('Throw', 4700, LOW_Y + 400)
for name, yaw, speed, least in (('Stone_1', 60, 7, 3), ('Spanner', 90, 5, 2), ('Mug', 120, 4, 1.2), ('Stone_2', 90, 9, 4)):
    p.go('walk', LOOSE_X['SM_Loose_' + name], LOW_Y + 125, 0)
    p.go('throw', 'Loose_' + name, yaw, speed, least)
p.go('walk', LOOSE_X['SM_Loose_Pipe'], LOW_Y + 125, 0)
p.go('carry', 'Loose_Pipe', LOOSE_X['SM_Loose_Pipe'], LOW_Y - 12, 125, 'wall')      # into the wall: it stops there and comes down on this side
end('Throw')

RESULT = p.finish()
everything = [a for a in p.actors.get_all_level_actors() if a.actor_has_tag(p.tag)]
RESULT['skin'] = {'hall': surface_lib.skin([a for a in everything if not a.get_actor_label().startswith('Bay_')], 'shaft', problems=p.problems)}
for look in LOOKS:
    RESULT['skin'][look] = surface_lib.skin([a for a in everything if a.get_actor_label().startswith(f'Bay_{look}')], look, problems=p.problems)
surface_lib.save()
with open(FILE, 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(lines) + '\n')
