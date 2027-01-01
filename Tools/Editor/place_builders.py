"""`builders`, place 15 of L_Strata: a crack 40 m wide, without ends, that is being filled with blocks. See docs/spoilers/WORLD_PLAN.md.
Needs build_kit_builders.py, build_kit_seam.py for the old mass (and the shared kits). Run it after place_seam.py, its slit at y = 17.5 m looks into this place.

The way, all of it on or beside blocks that are being built in (cm, own coordinates, the crack runs along Y):
  Notch       where one comes out of the old mass. Its open side is the gap that gets closed. A gallery inside the wall leads around to
  Station A   Sphere_Rift. Blocks on hooks stop here, one of them carries the player back past the notch
  the gap     a groan, and a block of 60 m comes from ahead, passes the player 3.5 m away and closes it. The gallery stays open, so it locks nobody in
  Station B   then a ledge along the east wall. One of its blocks is missing and arrives while one walks towards it
  Lift        a block with a cage, 26 m up a pier to the yard, Sphere_Yard_2
  Ride        a block that goes 39 m back and 27 m up over everything so far, and is the missing piece of the upper deck
  Above       west ledge, over blocks that hang on ropes to the east side, two flights of stairs to the landing with Sphere_Site
  The site    11 m of nothing, 1.6 m up to the other side, and five empty seats in it. From the look-out above, the player runs a crane with three buttons and sets
              three stones. They are the way over. On the other side the site accepts the work: the crane drives away, and a house of 10 m comes down on exactly these
              stones. It is a gate with steps in it, so the way stays open in both directions
  The top     third flight, back over a bridge with a gap, from where one looks down on the house. The door to `dawn`

What one sees at a glance: pale and raw is new, and only what is new can be walked on. Dark and streaked is finished. Red primer is the steel that holds it until then: rails,
frames, and a red edge wherever one steps or jumps over. The crack is full of white dust, lit from below by the lamps of the stock, where hundreds of blocks wait in rows. So the
machines are black in front of it and the new blocks white, after the dark rooms of `seam`. White work lamps point at what is being set, small warm ones stand where the way goes on.

Safety: rift_check() below walks through all states of the moving parts. Nothing that moves ever comes closer than 5 cm to a floor, no two of them share any space,
so nothing can squeeze the player and nothing depends on the order in which they move. What carries the player goes 150 cm/s at most, with 45 cm/s².
site_check() walks through all states of the site: whatever was built, one can go on building until there is a way. Stone and house wait while somebody is below them.
"""
import importlib
import math
import os
import random
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
import build_kit_builders as kit
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(kit)
from place_lib import ACT, CLIP, COLD, L, WARM

p = place_lib.Place('builders')
r = p.rng

# --- To tune ------------------------------------------------------------------------------------

WEST, EAST = 210.0, 3580.0              # origin of the wall panels. Their blocks reach up to 79 out of it
WALK_WEST, WALK_EAST = 290.0, 3500.0    # where one can walk beside them
Y0, Y1, Z0, Z1 = -6000.0, 26000.0, -12000.0, 15900.0
END_Y = -5600.0                         # here the crack is closed already

NOTCH = (0.0, 600.0, -450.0, 450.0, 520.0)      # x, y, height
GALLERY = (190.0, 410.0, -3300.0, 300.0)        # x from, to, its end, height
BULGE = (-3300.0, 900.0)                        # y of the thick part of the wall that contains both

RIDE_X, RIDE_UP = 2050.0, 900.0         # the blocks on hooks: middle of the line, height of the way back
RIDE_Y = (-4900.0, 3000.0)
RIDE_N, RIDE_SPEED, RIDE_WAIT, RIDE_RAMP = 8, 130.0, 5.0, 3.0
STOP_A, STOP_B = -3900.0, 500.0
RIFT_TOUCH = 900.0      # so far that nobody can come out of the gallery without waking Sphere_Rift: only then the gap may close
A_DECK = (150.0, 1838.0, -4700.0, -3200.0)
B_DECK = (2262.0, 3500.0, 0.0, 1200.0)

GREAT_X, GREAT_LOW, GREAT_REST = 1070.0, -900.0, 8600.0         # it ends at y = 0, in front of the notch
GREAT_SPEED, GREAT_SOFT = 300.0, 45.0
GIRDER = GREAT_LOW + kit.GREAT[2] + 664.0

LEDGE = 3090.0                          # x of the edge of the lower ledge
JUMP = (3000.0, 3260.0)
L1 = 30.0
STEP_Y, STEP_FROM = 5963.0, 2200.0      # the missing block, and x where it waits
STEP_HOLE = (5660.0, 6266.0)
L1_END = 9500.0

LIFT = (2876.0, 8800.0)
YARD = 2630.0
PIER = (1600.0, 2660.0, 7400.0, 9800.0)
PACE, SOFT = 150.0, 45.0                # of everything that carries the player on its own. Limits for comfort

HIGH = 5300.0
DIAGONAL = ((1384.0, 7900.0, YARD), (1384.0, 4000.0, HIGH))
DOCK = (150.0, 1172.0, 3500.0, 4500.0)
L3_JUMP = (6000.0, 6270.0)
L3_STEP = 40.0
SWING_Y = 8100.0
CROSS_Y = 9700.0
HANGING = ((1470.0, HIGH + 70), (2340.0, HIGH + 40))            # x and height of the two blocks to jump over, 600 long
SITE = HIGH + 1000                      # the landing in front of the gap that the player closes. Everything about the row of stones is in the kit
GOAL, UPPER = SITE + kit.GOAL, SITE + kit.GOAL + 500        # behind the gap, and above the third flight of stairs
ROW_X, ROW_Y, ROW_END = 2500.0, 14700.0, 2500.0 - kit.ROW   # the row begins at ROW_X and leads towards -X
LOOK, LOOK_X, STAND = SITE + 500, 3170.0, (1950.0, 13380.0)             # the look-out, x of the stairs up to it, and where one stands to run the crane
PANEL_TOP = 102.0                       # of the plate with the buttons for the crane, above LOOK
EYES = 156.0                            # of the player above the floor, rather low: those of the VR pawn are at 165
PILE = -650.0                           # along the row: where the stones wait
CRANE_AT = 9000.0                       # height of the girders that its runway hangs from
RAIL, HANG, STONES = 760.0, 580.0, 3    # above SITE: the crane, and the upper side of a stone that hangs. How many stones there are
CRANE_AWAY = 680.0                      # so far it drives towards the look-out in the end
HOUSE_UP = 2700.0                       # the house waits so high above its place
STAIRS = ((3330.0, 11200.0, HIGH), (2700.0, 13200.0, HIGH + 500), (475.0, 15000.0, GOAL))       # x, first step, height
GAP_2 = (1760.0, 2030.0)                # x, the gap in the second bridge
EXIT = (4000.0, 17000.0, 7000.0)
SLIT = (1600.0, 1900.0, 45.0, 155.0)    # the hole of place_seam.py goes on here

GANTRIES = (-4450.0, -2600.0, -600.0, 1400.0, 2550.0, 4000.0, 5400.0, 7150.0, 10050.0, 11300.0)
WHITE = (255, 250, 240)

RAW, DONE, PRIMER, IRON, GROWN = *(f'M_Builders_{n}_Box' for n in ('Raw', 'Done', 'Primer', 'Iron')), 'M_Seam_Grown'
PAINT = (('Stock/Floor', 'M_Builders_Stock_Floor', 'SM_Block'), ('Stock/Blocks', 'M_Builders_Stock', 'SM_Block'), ('Stock/Dim', 'M_Builders_Stock_Dim', 'SM_Block'),
         ('Track', 'M_Builders_Track', 'SM_Builders_Block'),                                                   # what the plain boxes are made of, see paint() in the kit
         *((group, material, mesh) for group, material in (
             ('Pier/Marks', PRIMER), ('Pier/Lines', IRON), ('Pier/Patch', RAW), ('Way/Rail', PRIMER), ('Yard/Rail', PRIMER), ('Way/Edge', PRIMER), ('Way/Guide', PRIMER), ('Way/Seats', PRIMER), ('Crossing/Frames', PRIMER), ('Light', PRIMER), ('Fixed/Light', PRIMER),
             ('Walls/Exit/Frame', PRIMER), ('Way/Stands', RAW), ('Way/Station_A', RAW), ('Way/Ramp', RAW), ('Yard/Sphere', RAW), ('Walls/Exit', RAW), ('Walls/Kerb', RAW),
             ('Old/Rail', IRON), ('Old/Floor', DONE), ('Old/Side', DONE), ('Old/Ribs', DONE), ('Old/Relief', DONE), ('Old', GROWN), ('Way', IRON), ('Stacks', IRON), ('Yard', IRON), ('Stock', IRON), ('Rails', IRON), ('Girder', IRON), ('Far', IRON),
             ('Walls', DONE), ('Pier', DONE)) for mesh in ('SM_Block', 'SM_Bar')))               # map_lib.py makes thin boxes out of SM_Bar

# --- The proof ------------------------------------------------------------------------------------

FLOORS = {}         # name: boxes (x0, x1, y0, y1, z) to stand on, filled by deck()
B, C = kit.BLOCK, kit.CAGE + 118
LUG = 3.0           # the eyes of the blocks stick out this much


SLOPE_RUN = 585.0   # height of the sloping rail above the block. Its cage stays level, so its rear end comes 196 closer to the rail than its middle


def carried(x, y, z, high=C):
    """Space that a block with its cage takes."""
    return x - B[0] / 2 - LUG, x + B[0] / 2 + LUG, y - B[1] / 2 - LUG, y + B[1] / 2 + LUG, z - B[2], z + high


def swept():
    """Every space that a moving part passes on its way, as boxes. Those of the diagonal ride are many small steps."""
    a, b = DIAGONAL
    ring = (RIDE_X - 203, RIDE_X + 203, RIDE_Y[0] - 303, RIDE_Y[1] + 303)
    lift, top = carried(*LIFT, L1), carried(*LIFT, YARD)
    return {
        'ride': [(*ring, -B[2], RIDE_UP + C)],
        'great': [(GREAT_X - 430, GREAT_X + 442, -3125, GREAT_REST + 3105, GREAT_LOW - 44, GREAT_LOW + kit.GREAT[2]),
                  (GREAT_X - 265, GREAT_X + 265, -2110, GREAT_REST + 2110, GREAT_LOW + kit.GREAT[2], GREAT_LOW + kit.GREAT[2] + 756)],
        'step': [(1550, LEDGE + 403, STEP_Y - 303, STEP_Y + 303, L1 - 1 - 160, L1 - 1)],
        'lift': [(*lift[:4], lift[4], top[5])],
        'diagonal': [carried(*(a[k] + (b[k] - a[k]) * i / 80 for k in range(3)), high=SLOPE_RUN) for i in range(81)],
        # The stones above the seats, and the whole crane with a stone on its hook, also on its way aside. Above the pile the hook waits for whoever stands there
        'crane': [(ROW_X - kit.SEATS[-1][0] - 200, ROW_X - kit.SEATS[0][0], ROW_Y - 164, ROW_Y + 164, SITE - kit.STONE[2] - 20, SITE + RAIL),
                  (ROW_X - kit.BRIDGE[1] - 25, ROW_X - kit.BRIDGE[0] + 25, ROW_Y - CRANE_AWAY - 185, ROW_Y + 185, SITE + HANG - kit.STONE[2] - 4, SITE + RAIL + 146)],
        'house': [(ROW_X - kit.HOUSE[1], ROW_X - kit.HOUSE[0], ROW_Y - kit.HOUSE[2], ROW_Y + kit.HOUSE[2], SITE + 5, SITE + HOUSE_UP + kit.HOUSE[3] + 45)],
    }


def rift_check():
    """(mistakes, number of states). First the spaces, then every state that can be reached by walking, riding, falling and loading: from each one the exit and
    station A have to be reachable on foot and with the controls alone."""
    wrong, spaces = [], swept()

    def meet(p0, p1):
        return all(p0[2 * k] < p1[2 * k + 1] and p1[2 * k] < p0[2 * k + 1] for k in range(3))

    names = list(spaces)
    for i, n in enumerate(names):
        for m in names[i + 1:]:
            if (n, m) != ('crane', 'house') and any(meet(q, w) for q in spaces[n] for w in spaces[m]):         # one after the other, see site_check()
                wrong.append(f'{n} and {m} pass through the same space')
    for name, boxes in FLOORS.items():
        for x0, x1, y0, y1, z in boxes:
            for n in names:             # the floor itself and the body on it. One may lean over an edge, then the side of a block pushes back and never the edge of one
                if any(meet((x0 - 4, x1 + 4, y0 - 2, y1 + 2, z - 100, z + 200), q) for q in spaces[n]):
                    if not (n == 'step' and name in ('Ledge_1b', 'Ledge_1c')):
                        wrong.append(f'{n} passes through {name}')
    if STEP_Y - B[1] / 2 - STEP_HOLE[0] < 2 or STEP_HOLE[1] - STEP_Y - B[1] / 2 < 2:
        wrong.append('the missing block does not fit')

    if math.hypot(GALLERY[1] - 379, GALLERY[2] + 4000) > RIFT_TOUCH - 100:
        wrong.append('one can leave the gallery without waking Sphere_Rift')

    # state: where, missing block there, lift up, diagonal up, last sphere (0 none, 1 Rift, 2 Yard)
    def on_foot(s):
        at, step, lift, up, last = s
        out = []
        go = lambda place, st=step, li=lift, u=up, la=last: out.append((place, st, li, u, la))
        if at == 'notch':
            go('A', la=max(last, 1))
        elif at == 'A':
            go('notch'), go('ride')
        elif at == 'ride':              # it never stands for long, and it passes both stations again and again
            go('A'), go('B')
        elif at == 'B':
            go('ride'), go('1a')
        elif at == '1a':
            go('B'), go('1b', st=1)     # the ledge behind the jump calls the missing block
        elif at == '1b':
            go('1a')
            if step:
                go('1c')
        elif at == '1c':
            if step:
                go('1b')
            go('1c', li=0)              # the button at the wall
            if not lift:
                go('yard', li=1)
        elif at == 'yard':
            go('yard', la=2), go('yard', li=1), go('yard', u=0)
            if lift:
                go('1c', li=0)
            if not up:
                go('dock', u=1)
        elif at == 'dock':
            go('dock', u=1), go('west')
            if up:
                go('yard', u=0)
        elif at == 'west':
            go('dock'), go('crossing')
        elif at == 'crossing':
            go('west'), go('east')
        elif at == 'east':              # the site between them is proved by site_check(). The gap in the bridge works in both directions
            go('crossing'), go('west_top')
        elif at == 'west_top':
            go('east'), go('exit')
        return out

    back = {'ride': ('A', 'B'), 'A': ('A',), 'B': ('B', 'A'), '1a': ('B', '1a'), '1b': ('1a', '1b'), '1c': ('1b', '1c'), 'yard': ('yard', '1c'), 'dock': ('dock', 'yard'),
            'west': ('dock', 'west'), 'crossing': ('west', 'yard'), 'east': ('west', 'east'), 'west_top': ('east', 'west_top')}
    spheres = {0: 'notch', 1: 'A', 2: 'yard'}

    def reach(start, all_ways):
        found, now = {start}, [start]
        while now:
            s = now.pop()
            near = on_foot(s)
            if all_ways:
                near += [(place, *s[1:]) for place in back.get(s[0], ())] + [(spheres[s[4]], *s[1:])]
                # out of the lift or off the diagonal half way: it goes on alone
                near += [(place, s[1], li, u, s[4]) for place in ('1c', 'yard') if s[0] in ('1c', 'yard') for li in (0, 1) for u in (s[3],)]
                near += [(place, s[1], s[2], u, s[4]) for place in ('yard', 'dock') if s[0] in ('yard', 'dock') for u in (0, 1)]
            for n in near:
                if n not in found:
                    found.add(n)
                    now.append(n)
        return found

    states = reach(('notch', 0, 0, 0, 0), True)
    for s in states:
        places = {q[0] for q in reach(s, False)}
        for goal in ('exit', 'A', 'notch'):
            if goal not in places and s[0] != 'exit':
                wrong.append(f'from {s} there is no way to {goal}')
    return wrong, len(states)


# The site. A state: (stones on every stop, the pile is stop 0; is one on the hook; stop of the crane; is the crane done; is the house down)


def crane_does(state, what):
    """The same rules as in AStratumBlockCrane, or None if the control refuses. what: -1 and 1 the arrows to the sides, 0 the one down."""
    counts, loaded, stop, done, house = state
    if done:
        return None
    if what:
        return (counts, loaded, stop + what, done, house) if 0 <= stop + what < len(counts) else None
    n = list(counts)
    if loaded:
        if stop == 0 or n[stop]:
            return None
        n[stop], loaded = 1, False
        if n[0]:                        # it fetches the next one by itself
            n[0], loaded, stop = n[0] - 1, True, 0
    elif n[stop]:
        n[stop], loaded = n[stop] - 1, True
    else:
        return None
    return tuple(n), loaded, stop, done, house


SITE_START = ((STONES - 1, 0, 0, 0, 0, 0), True, 3, False, False)


def crane_time(way, speed, soft=260.0):
    return speed / soft + way / speed if way > speed * speed / soft else 2 * math.sqrt(way / soft)


def crane_works(state):
    """Seconds that the hook keeps the crane busy, with the fetching of the next stone."""
    counts, loaded, stop, *_ = state
    along = [PILE, *(u + kit.STONE[0] / 2 for u, _ in kit.SEATS)]
    time = 0.5 + 2 * crane_time(HANG - kit.SEATS[stop - 1][1] if stop else HANG - counts[0] * kit.STONE[2], 280.0)
    if loaded and counts[0]:
        time += 0.5 + crane_time(along[stop] - along[0], 260.0) + 2 * crane_time(HANG - counts[0] * kit.STONE[2], 280.0)
    return time


def site_check():
    """(mistakes, states, ways). Every state that can be reached by building, jumping, falling and loading has to lead to the other side. A saved game holds exactly such a state,
    because the crane counts a use at once and nothing is ever half way."""
    wrong = []

    def places(state):
        out = [(-1e4, 0.0, 0.0)] + [(u, u + kit.STONE[0], z) for (u, z), n in zip(kit.SEATS, state[0][1:]) if n] + [(kit.ROW, 1e4, kit.GOAL)]
        return [(-1e4, 1e4, 0.0)] if state[4] else out

    def jump(a, b, far):
        """From one surface to another one. `far`: what the body can do at its best, else what everybody can do without thinking."""
        gap, up = max(b[0] - a[1], a[0] - b[1], 0.0), b[2] - a[2]
        if not far:
            return gap <= 260 and up <= 60
        return up <= 104 and gap <= (345 if up <= 0 else 450 * (0.378 + math.sqrt(max(2 * (70 - up) / 980, 0.0))) + 40)

    def over(state, far=False):
        at = places(state)
        found, now = {0}, [0]
        while now:
            i = now.pop()
            for j in range(len(at)):
                if j not in found and jump(at[i], at[j], far):
                    found.add(j)
                    now.append(j)
        return len(at) - 1 in found

    def back(state):
        """The other direction, down over the same stones."""
        at = [(-b, -a, z) for a, b, z in reversed(places(state))]
        found = {0}
        for _ in at:
            found |= {j for i in found for j in range(len(at)) if jump(at[i], at[j], False)}
        return len(at) - 1 in found

    found, now, leads = {SITE_START}, [SITE_START], {}
    while now:
        s = now.pop()
        leads[s] = [n for n in (crane_does(s, w) for w in (-1, 0, 1)) if n]
        if over(s) and not s[3]:
            leads[s].append((*s[:3], True, s[4]))
        if s[3]:
            leads[s].append((*s[:4], True))
            if not back(s):
                wrong.append(f'no way back over {s}')
        for n in leads[s]:
            if sum(n[0]) + n[1] != STONES:
                wrong.append(f'a stone got lost in {n}')
            if n not in found:
                found.add(n)
                now.append(n)
    good = {s for s in found if over(s)}
    ways = {s[0][1:] for s in good if not s[4]}
    while True:                         # everything from which some use of the controls leads there
        more = {s for s in found - good if any(n in good for n in leads[s])}
        if not more:
            break
        good |= more
    wrong += [f'the site: from {s} there is no way over' for s in sorted(found - good)]
    if len(ways) < 2:
        wrong.append('the site has only one solution')
    wrong += [f'the site: {s[0]} is enough for a good jumper' for s in found if sum(s[0][1:]) < 3 and not s[4] and over(s, True)]
    for u, z in kit.SEATS:              # a seat without a stone must be no step
        if z - kit.STONE[2] > -10:
            wrong.append('a seat is as high as the landing')
    # The house comes only after the crane has left. Quickest: running to the trigger, its delay, and falling to the height of the crane. Slowest: the hook has just begun to go down
    quick = 8.0 / 6.0 + HOUSE_WAIT + math.sqrt(2 * 300 / HOUSE_SOFT) + (HOUSE_UP - RAIL - 150 - 300) / HOUSE_SPEED
    slow = 2 * crane_time(HANG, 280.0) + 0.5 + crane_time(CRANE_AWAY, 150.0, 60.0)
    if quick < slow:
        wrong.append(f'the house is there after {quick:.1f} s, the crane needs {slow:.1f} s')
    # From where one stands, right above the plate, the lower edge of the stones
    if (EYES - PANEL_TOP) / (13452 - STAND[1]) < (LOOK - SITE + EYES + kit.STONE[2]) / (ROW_Y - kit.STONE[1] / 2 - STAND[1]):
        wrong.append('the buttons for the crane hide the seats')
    if math.hypot(STAND[0] - 1950, ROW_Y - kit.STONE[1] / 2 - CRANE_AWAY - STAND[1]) < 100:
        wrong.append('a stone comes too close to who runs the crane')
    return wrong, len(found), sorted(ways)


HOUSE_WAIT, HOUSE_SPEED, HOUSE_SOFT = 5.0, 300.0, 60.0

# --- Helpers ----------------------------------------------------------------------------------------


def deck(name, x0, x1, y0, y1, z, along='y', worn=lambda i, j: True):
    """A floor of the same blocks that everything here is made of. `along`: the direction of their long side. `worn`: which ones have the track of those who came by,
    by number in x and y. It runs along the long side."""
    FLOORS.setdefault(name, []).append((x0, x1, y0, y1, z))
    a, b = (B[0], B[1]) if along == 'y' else (B[1], B[0])
    nx, ny = max(1, round((x1 - x0) / a)), max(1, round((y1 - y0) / b))
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            scale = (dx / B[0], dy / B[1], 1) if along == 'y' else (dy / B[0], dx / B[1], 1)
            p.add(f'{"Track" if worn(i, j) else "Way"}/{name}', 'SM_Builders_Block', x0 + dx * (i + 0.5), y0 + dy * (j + 0.5), z - 0.25 * ((i + j) % 2), yaw=0 if along == 'y' else 90, scale=scale, collide=True)


def nobody(i, j):
    return False


def edge(x0, x1, y0, y1, z):
    """Red paint on the floor where one steps over or jumps."""
    p.block('Way/Edge', x0, x1, y0, y1, z - 0.6, z + 0.8, False)


def edges_y(y, x0, x1, z, out):
    """The same across a way along Y. `out`: 1 if the floor ends towards +Y."""
    edge(x0 + 5, x1 - 5, *sorted((y - 2 * out, y - 17 * out)), z)


def edges_x(x, y0, y1, z, out):
    edge(*sorted((x - 2 * out, x - 17 * out)), y0 + 5, y1 - 5, z)


def iron(group, x, y, z, yaw, wide=380.0, roll=0.0):
    """Rods that stick out of the edge of a block, where the next one will join it."""
    p.add(group, 'SM_Builders_Rods', x, y, z, yaw=yaw, roll=roll, scale=(1, wide / 380, 1))


def fresh(side, at, z, rows, ends=''):
    """New blocks in the finished wall, 600 wide and 400 high each. rows: from below, (number of the first column, how many). `ends`: what comes after the last one of each row:
    i the bare iron, h the next block, held in front of its place, f the frame of an empty cell, - nothing."""
    yaw = {'west': 0, 'east': 180, 'end': 90}[side]
    place = lambda u, d: {'west': (WEST + d, u), 'east': (EAST - d, u), 'end': (u, END_Y + d)}[side]
    for j, (first, n) in enumerate(rows):
        for i in range(first, first + n):
            p.add(f'Walls/Fresh_{side}', 'SM_Builders_Block', *place(at + 600 * i + 300, 64 - 3.0 * ((i + 2 * j) % 3)), z + 400 * j + 200, yaw=yaw, pitch=-90, scale=(0.985, 0.985, 1))
        edge_u, up, kind = at + 600 * (first + n), z + 400 * j + 200, ends[j:j + 1]
        if kind == 'i':
            along = 0 if side == 'end' else 90
            iron('Walls/Iron', *place(edge_u - 6, 58), up, along, roll=90 if side in ('end', 'east') else -90)
        elif kind == 'h':
            x, y = place(edge_u + 330, 142)
            p.add(f'Walls/Fresh_{side}', 'SM_Builders_Block', x, y, up + 24, yaw=yaw + 4, pitch=-87, scale=(0.985, 0.985, 1))
            for u in (120, 540):
                x, y = place(edge_u + u, 96)
                rope((x, y, up + 214), (x, y, up + 1500), 0.8, 'Hanging/Ropes')
        elif kind == 'f':
            p.add('Frames', 'SM_Builders_Frame', *place(edge_u + 300, 30), up - 200, yaw=yaw, scale=(0.27, 0.98, 0.98))       # flat enough for the shoes of the machines
    # The next row is already prepared in some places, so the new part doesn't end like cut with a knife. Its random numbers are its own
    next_ones, (first, n), top = random.Random(f'{side} {at} {z}'), rows[-1], z + 400 * len(rows)
    for i in range(first - 1, first + n):
        if next_ones.random() < 0.6:
            for k in range(next_ones.choice((1, 1, 2))):
                p.add('Frames', 'SM_Builders_Frame', *place(at + 600 * i + 300, 30), top + 400 * k + 2, yaw=yaw, scale=(0.27, 0.98, 0.98))


def cable(a, b, sag, thick=0.9, group='Light/Ropes', n=7):
    """Hangs through between two points."""
    at = [tuple(a[k] + (b[k] - a[k]) * i / n - (sag * 4 * (i / n) * (1 - i / n) if k == 2 else 0) for k in range(3)) for i in range(n + 1)]
    for q, w in zip(at, at[1:]):
        rope(q, w, thick, group)


def work_lamp(label, x, y, z, target, power, radius, cone=44.0, top=None, floor=None, dust=1.0):
    """White work light: a head that points at `target`, with its light in the dusty air. It hangs from something at the height `top`, or stands on a pole on the floor.
    `power` 0: far away, only to look at."""
    dx, dy, dz = (target[0] - x, target[1] - y, target[2] - z)
    yaw, pitch = math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    c, s = rp.direction(yaw)
    if power:
        p.spot(p.name_of(label), x + 14 * c, y + 14 * s, z, target, power, radius, cone, cone * 0.35, False, WHITE)
    p.add('Light/Heads', 'SM_Builders_Lamp', x, y, z, yaw=yaw, pitch=pitch)
    wide = math.tan(math.radians(cone * 0.72)) / 0.40
    p.single(f'Builders_Beam_{label}', 'SM_Builders_Dust', x, y, z, yaw, pitch, scale=(dust, wide * dust, wide * dust), folder='Effects')
    bx, by = x - 22 * c, y - 22 * s                         # what holds it, at the middle of its frame
    if floor is not None:
        p.turned('Light/Poles', bx, by, z - 50, 8, 8, z - 50 - floor, yaw, collide=False)
        for k in range(3):
            lx, ly = rp.direction(yaw + 60 + 120 * k)
            p.turned('Light/Poles', bx + 34 * lx, by + 34 * ly, floor + 56, 118, 5, 5, yaw + 60 + 120 * k, -55, collide=False)
    else:
        for side in (-1, 1):
            q = bx - 70 * side * s, by + 70 * side * c
            rope((*q, z), (*q, top), 0.8, 'Light/Ropes')
        cable((bx, by, z + 30), (bx - 240 * s, by + 240 * c, top), 70, 0.7)


def weld(label, x, y, z, radius=300.0, seed=0.0):
    """The light of welding, on and off."""
    return p.single(f'Builders_Weld_{label}', 'SM_Builders_Sparks', x, y, z, scale=(radius / 100,) * 3, data=(seed,), folder='Effects')


def brackets(plane, out, ys, z, long=1.0):
    """Below a ledge that sits on a side wall. `out`: 1 on the west side, -1 on the east side."""
    for y in ys:
        p.add('Way/Brackets', 'SM_Works_Bracket', plane, y, z - B[2] - 1, yaw=0 if out > 0 else 180, scale=(long, 1.2, 1.1))


def rope(a, b, thick=1.0, group='Ropes'):
    """Straight, in pieces of up to 15 m."""
    n = max(1, math.ceil(math.dist(a, b) / 1500))
    flat = math.hypot(b[0] - a[0], b[1] - a[1])
    for i in range(n):
        p.add(group, 'SM_Cable', *(a[k] + (b[k] - a[k]) * i / n for k in range(3)), yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
              pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / n / 1000, thick, thick))


def truss(y, low, x0=200.0, x1=3560.0, group='Gantries'):
    """A girder across the crack, its underside at `low`."""
    n = max(1, round((x1 - x0) / 1050))
    for i in range(n):
        p.add(group, 'SM_Truss', x0 + (x1 - x0) * i / n, y, low + 162, scale=((x1 - x0) / n / 1000, 1, 1))


def rails(a, b, group='Rails'):
    """What the hooks run on, from a to b, given at its lower side."""
    long = math.dist(a, b)
    n = max(1, round(long / 1000))
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    pitch = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
    for i in range(n):
        p.add(group, 'SM_Builders_Rail', *(a[k] + (b[k] - a[k]) * i / n for k in range(3)), yaw=yaw, pitch=pitch, scale=(long / n / 1000, 1, 1))


def frames(x, y, z, n, yaw=0.0, group='Frames'):
    """`n` empty cells on top of each other."""
    for i in range(n):
        p.add(group, 'SM_Builders_Frame', x, y, z + 400 * i, yaw=yaw + 180 * (i % 2))


def stack(x, y, z, n, yaw=0.0, group='Stacks', collide=False):
    """Blocks that wait to be used, on wooden thin slabs, not quite above each other."""
    for i in range(n):
        p.add(group, 'SM_Builders_Block', x + r.uniform(-12, 12), y + r.uniform(-12, 12), z + 100 + 112 * i, yaw=yaw + r.uniform(-2, 2), collide=collide)
        for side in (-1, 1):
            c, s = rp.direction(yaw + 90)
            p.add(group, 'SM_Block', x + side * 190 * c, y + side * 190 * s, z + 112 * i - 5, yaw=yaw, scale=(3.6, 0.3, 0.13), collide=False)


def stand(x, y, z, yaw, wide=60.0, high=165.0, deep=40.0):
    """A stub of wall that holds a control: its flat front is at x, y and faces `yaw`."""
    c, s = rp.direction(yaw)
    p.turned('Way/Stands', x - c * deep / 2, y - s * deep / 2, z + high, deep, wide, high + 4, yaw)
    p.turned('Way/Stands', x - c * deep / 2, y - s * deep / 2, z + 14, deep + 16, wide + 16, 18, yaw, collide=False)


def strip(label, x, y, z, yaw, intensity, radius, long=200):
    """A lamp beside the way below a beam that no ray finds: dark until the player comes, see on_trail(). `z`: the underside of the beam, `yaw`: across it."""
    q = p.strip(None, (x, y, z), (0, 0, -1), yaw, long, 1.0, 0, True)
    p.on_trail(label, 'SM_Lamp_Trail', q, (x, y, z - 30), intensity, radius, yaw, -90.0, scale=(1.2, long / 400, 0.5), reach=1200)


# --- The walls of the crack -----------------------------------------------------------------------------


WALLS = ('SM_Builders_Wall_A', 'SM_Builders_Wall_B')


def panels():
    """The finished wall in pieces of 20 x 20 m, further up, down and along larger ones. `skip`: tiles that have a hole of their own."""
    size, skip = kit.PANEL, {'west': [(y, -1000) for y in (-4000, -2000, 0)], 'east': [(16000, 7000)]}
    for side, plane, yaw in (('west', WEST, 0.0), ('east', EAST, 180.0)):
        out = 1 if side == 'west' else -1

        def tile(group, deep, y, wide, z, tall, k):
            upside = r.random() < 0.5
            p.add(f'Walls/{side}/{group}', WALLS[k % 2], plane - out * deep, y + wide / 2, z + (tall if upside else 0), yaw=yaw, roll=180 if upside else 0, scale=(1, wide / size, tall / size))

        for i in range(12):
            for j in range(6):
                y, z = -6000 + 2000 * i, -3000 + 2000 * j
                if (y, z) not in skip[side]:
                    low = 5 if side == 'east' and (y, z + size) == (16000, EXIT[2]) else 0          # below the floor of the way out, and not level with it
                    tile(i // 3, r.uniform(0, 5) if side == 'west' else 0.0 if r.random() < 0.6 else r.uniform(8, 50), y, size, z, size - low, i + j)         # behind the west wall `seam` begins
        if side == 'west':
            tile(0, 0, 1000, 1000, -1000, 1000, 0)
        else:
            tile(3, 0, 16000, 2000, 8000, 1000, 1)
        far = [(-6000 + 32000 / 11 * i, 32000 / 11, z, 3000) for i in range(11) for z in (-12000, -9000, -6000, 9000, 12000)]
        far += [(18000 + 8000 / 3 * i, 8000 / 3, z, 3000) for i in range(3) for z in (-3000, 0, 3000, 6000)]
        for k, (y, wide, z, tall) in enumerate(far):
            tile('Far', r.uniform(0, 5 if side == 'west' else 90), y, wide, z, tall, k)
    # Where the crack ends already
    for i in range(2):
        for j in range(8):
            p.add('Walls/End', WALLS[(i + j) % 2], 975 + 1950 * i, END_Y - 30 * ((i + 2 * j) % 3), -5600 + size * j, yaw=90, scale=(1, 0.975, 1))
    p.block('Walls/End', 0, 3900, Y0, Y0 + 60, Z0, Z1, False)
    p.block('Walls/Caps', 0, 4000, Y0, Y1, Z0 - 100, Z0, False)
    p.block('Walls/Caps', 0, 4000, Y0, Y1, Z1, Z1 + 100, False)
    p.block('Walls/Caps', 0, 4000, Y1 - 100, Y1, Z0, Z1, False)
    for x0, x1 in ((WEST - 180, WEST), (EAST, EAST + 180)):       # solid behind the way
        p.block(CLIP, x0, x1, -5600, 1000 if x0 > 1000 else -4000, -900, 9000)
        p.block(CLIP, x0, x1, 1000 if x0 > 1000 else 2000, 16000, -900, 9000)


panels()

# --- Notch and gallery: the last of the old mass ------------------------------------------------------------

X0, X1, NY0, NY1, NH = NOTCH
G0, G1, GEND, GH = GALLERY
G = 'Old'
p.block(f'{G}/Floor', 0, 640 - 40, NY0, NY1, -100, 0)                   # floor and ceiling of the notch
p.block(G, 0, X1, NY0 - 100, NY1 + 100, NH, NH + 120)
for y0, y1, z0, z1 in ((NY0, -130, 0, NH), (130, NY1, 0, NH), (-130, 130, 270, NH)):       # around the opening of the last place
    p.block(G, 0, 24, y0, y1, z0, z1)
p.block(f'{G}/Side', 0, X1, NY1, BULGE[1], -100, NH + 120)                        # right
p.block(G, 0, G0, NY0 - 100, NY0, -100, NH)                             # left, with the way into the gallery
p.block(G, G1, X1, NY0 - 100, NY0, -100, NH)
p.block(G, G0, G1, NY0 - 100, NY0, 250, NH)
FLOORS['Notch'] = [(24, X1, NY0, NY1, 0)]
FLOORS['Gallery'] = [(G0, G1, GEND, NY0, 0)]
p.block(f'{G}/Floor', 0, X1, GEND, NY0 - 100, -100, 0)
p.block(f'{G}/Floor', G0, G1, NY0 - 100, NY0, -100, 0)
p.block(G, G0 - 90, X1, GEND, NY0 - 100, GH, NH + 119)
p.block(G, 0, G0, GEND, NY0 - 100, 0, NH + 118)
WINDOWS = ((-1050, 300), (-1800, 1040), (-2550, 300))                   # y, width. The great block shuts them too. The large one is where one looks down on the rows for the first time
SILL, LINTEL = 60, 205                  # low enough to look down, too narrow to climb through
at = NY0 - 100
for y, wide in WINDOWS:
    p.block(G, G1, X1, y + wide / 2, at, 0, GH)
    p.block(f'{G}/Side', G1, X1, y - wide / 2, y + wide / 2, 0, SILL)
    p.block(f'{G}/Side', G1, X1, y - wide / 2, y + wide / 2, LINTEL, GH)
    at = y - wide / 2
p.block(G, G1, X1, GEND, at, 0, GH)
for i in range(9):                                                      # ribs, pipes and what grew over them
    y = -800 - 290 * i
    if all(abs(y - w) > wide / 2 + 30 for w, wide in WINDOWS):
        p.block(f'{G}/Ribs', G1 - 14, G1 + 4, y - 24, y + 24, 0, GH, False)
    p.block(f'{G}/Ribs', G0 - 4, G0 + 12 + 3 * (i % 2), y - 30, y + 30, 0, GH, False)
    p.block(f'{G}/Ribs', G0, G1, y - 20, y + 20, GH - 22, GH + 2, False)
for k, (x, z, thick) in enumerate(((216, 262, 1.3), (232, 268, 0.9), (384, 266, 1.1))):
    rope((x, NY0 - 90, z), (x, GEND + 20, z), thick, f'{G}/Pipes')
for y in (NY0 + 20, 440 - 20):                                          # the mouth of the notch
    p.block(f'{G}/Ribs', X1 - 70, X1 + 14, y - 34, y + 34, 0, NH, False)
p.block(f'{G}/Ribs', X1 - 60, X1 + 12, NY0, NY1, NH - 46, NH + 6, False)
for i, (y, wide, z0, z1) in enumerate(((-380, 90, 270, 500), (-270, 110, 290, 510), (250, 130, 60, 480), (380, 100, 20, 380), (0, 220, 330, 480))):
    p.block(f'{G}/Relief', 20, 36 + 7 * (i % 3), y - wide / 2, y + wide / 2, z0, z1, False)
for x, z0, z1 in ((90, 0, 515), (250, 0, 517), (420, 60, 420), (530, 0, 513)):
    p.block(f'{G}/Relief', x - 34, x + 34, NY1 - 12 - 0.02 * x, NY1 + 5, z0, z1, False)
for i in range(2):                                                      # the outer skin of the thick part
    y = BULGE[0] + 1050 + 2100 * i
    p.add(f'{G}/Skin', WALLS[i], 538, y, NH + 122, yaw=0, scale=(1, 1.05, 0.5))
    p.add(f'{G}/Skin', WALLS[1 - i], 538, y, -1100, yaw=0, scale=(1, 1.05, 0.5))
for y, half in ((BULGE[0] + 150, 60), (-2360, 34), (-1240, 34), (620, 60), (820, 60)):
    p.block(f'{G}/Relief', X1 - 6, X1 + 13, y - half, y + half, 10, NH + 90, False)
p.block(f'{G}/Relief', X1 - 6, X1 + 10, BULGE[0] + 6, NY0 - 110, GH + 60, GH + 150, False)
p.block(G, 0, 520, *BULGE, NH + 121, NH + 1100, False)
p.block(G, 0, 520, *BULGE, -1080, -101, False)
p.rail(f'{G}/Rail', X1 - 15, NY0 + 58, X1 - 15, NY1 - 58, 0)
# West wall beside station A and around the slit of the last place
p.block('Walls/West_A', 0, WEST + 30, -4000, BULGE[0], -1000, 1000)
p.block('Walls/West_S', 0, WEST + 30, BULGE[1], 1000, -1000, 1000)
S0, S1, SZ0, SZ1 = SLIT
for (y0, y1, z0, z1), (a0, a1) in (((S0, S1, SZ0, SZ1), (0, 26)), ((1352, 1998, -160, 332), (26, WEST + 30))):        # wider towards the crack. A deep and narrow hole would shine in one's own lamp
    for box in ((1000, y0, -1000, 1000), (y1, 2000, -1000, 1000), (y0, y1, -1000, z0), (y0, y1, z1, 1000)):
        p.block('Walls/West_S', a0, a1, *box, False)
for i, (y, z0, z1) in enumerate(((1120, 20, 900), (1300, 300, 980), (1470, 350, 700), (1750, 360, 940), (2000 - 60, 345, 960), (-3700, 480, 900), (-3500, 20, 940))):
    p.block('Walls/Relief', WEST + 20, WEST + 52 + 6 * (i % 3), y - 50, y + 50, z0, z1, False)

# --- Station A --------------------------------------------------------------------------------------------------

GATE = 280.0            # half the opening in the railings where a block stops
x0, x1, y0, y1 = A_DECK
for low, high in ((y0, STOP_A - 200), (STOP_A - 200, STOP_A + 200), (STOP_A + 200, y1)):       # the track leads to where the blocks stop
    deck('Station_A', x0, x1, low, high, 0, 'x', nobody if high - low != 400 else lambda i, j: i > 0)
p.block('Way/Station_A', 100, 334, -4330, -3670, -20, 430)              # what the sphere sits on
for y, wide, z0, z1 in ((-4290, 60, 0, 440), (-3710, 60, 0, 440), (-4000, 660, 380, 446)):
    p.block('Way/Station_A', 300, 352, y - wide / 2, y + wide / 2, z0, z1, False)
p.sphere('Sphere_Rift', 334, -4000, 0, 0, view=0, touch=RIFT_TOUCH)
x0, x1, y0, y1 = A_DECK
p.rail('Way/Rail', x1 - 9, y0 + 9, x1 - 9, STOP_A - GATE, 0)
p.rail('Way/Rail', x1 - 9, STOP_A + GATE, x1 - 9, y1 - 9, 0)
p.rail('Way/Rail', 615, y1 - 9, x1 - 9, y1 - 9, 0)
p.rail('Way/Rail', 300, y0 + 9, x1 - 9, y0 + 9, 0)
for x in (430, 1000, 1500):
    p.add('Way/Below_A', 'SM_Beam', x, y0 + 40, -101, yaw=90, scale=((y1 - y0 - 80) / 1000, 1.2, 1.3))
for y in (y0 + 160, y1 - 160):
    p.turned('Way/Below_A', 890, y, -590, 1760, 44, 60, 0, 38, collide=False)
stack(1180, -4490, 0, 2, 90, collide=True)
stack(560, -4520, 0, 1, 90, collide=True)
frames(3020, -4700, -2600, 9)
frames(3020, -4060, -2600, 6)

# --- The ride past the gap ------------------------------------------------------------------------------------------

# At the beginning the line stands still, with one block at the station and warm lamps on all of them. It starts as soon as one steps on that block, so nobody waits without knowing for what.
# Who hesitates sees it start after a while, then the next one comes 22 s later. Where the carriers are is a function of the clock, so three lines with the same numbers move as one:
# the blocks, their cages and their lamps. A line has only one part that is always drawn
RIDE = dict(corner_radius=RIDE_UP / 2, pause_at=[STOP_A - RIDE_Y[0]], pause_time=RIDE_WAIT, pause_ramp=RIDE_RAMP, start_time=4.0, powered=False)
RIDE_WAY = [(RIDE_X, RIDE_Y[0], 0), (RIDE_X, RIDE_Y[1], 0), (RIDE_X, RIDE_Y[1], RIDE_UP), (RIDE_X, RIDE_Y[0], RIDE_UP)]
for name in ('Cage', 'Lamp'):
    p.carriers(f'Builders_Ride_{name}', f'SM_Builders_Ride_{name}', RIDE_WAY, RIDE_N, RIDE_SPEED, **RIDE)
RIDE_ON = [(L(f'Builders_Ride{name}'), ACT.POWER_ON, 0) for name in ('', '_Cage', '_Lamp')]
p.trigger('Builders_Ride_Board', RIDE_X - 150, RIDE_X + 150, STOP_A - 250, STOP_A + 250, -20, 260, RIDE_ON)
p.trigger('Builders_Ride_Waits', 700, A_DECK[1], A_DECK[2], A_DECK[3], -20, 260, [(target, action, 15.0) for target, action, _ in RIDE_ON])
line = p.carriers('Builders_Ride', 'SM_Builders_Block_Railed', RIDE_WAY, RIDE_N, RIDE_SPEED, **RIDE,
                  loop_sound='Chains_Loop', start_sound='Lift_Start', stop_sound='Lift_Stop', sound_radius=3500.0, loop_volume=0.8)
RUN = kit.CAGE + 82                                     # from a floor up to the rail
BEND = RIDE_UP / 2
rails((RIDE_X, RIDE_Y[0] + BEND + 60, RUN), (RIDE_X, RIDE_Y[1] - BEND - 60, RUN))
rails((RIDE_X, RIDE_Y[0] + BEND, RUN + RIDE_UP), (RIDE_X, RIDE_Y[1] - BEND, RUN + RIDE_UP))
for y, s in ((RIDE_Y[0] + BEND, -1), (RIDE_Y[1] - BEND, 1)):          # at the ends two hoops take over, one on each side. A rail in the middle would cut through the blocks
    ring = [(y + s * BEND * math.sin(math.pi * k / 10), RUN + BEND - BEND * math.cos(math.pi * k / 10)) for k in range(11)]
    for side in (-1, 1):
        x = RIDE_X + side * 256
        for a, b in zip(ring, ring[1:]):
            rails((x, *a), (x, *b))
        p.block('Rails/Hangers', x + side * 48 - 12, x + side * 48 + 12, y - 20, y + 20, RUN - 10, GIRDER + 180, False)
for y in GANTRIES:
    truss(y, GIRDER + 176)
    if RIDE_Y[0] + BEND + 200 < y < RIDE_Y[1] - BEND - 200:     # hangers around the blocks
        for side in (-1, 1):
            x = RIDE_X + side * 262
            p.block('Rails/Hangers', x - 11, x + 11, y - 14, y + 14, RUN + 119, GIRDER + 180, False)
        p.block('Rails/Hangers', RIDE_X - 273, RIDE_X + 273, y - 12, y + 12, RUN + 113, RUN + 141, False)
        p.block('Rails/Hangers', RIDE_X - 273, RIDE_X + 273, y - 12, y + 12, RUN + RIDE_UP + 113, RUN + RIDE_UP + 141, False)
for x in range(8):                                      # nets below the ride and the ledge
    p.add('Nets', 'SM_Builders_Net', RIDE_X, -4500 + 1000 * x, -450, collide=True)
for x in range(6):
    p.add('Nets', 'SM_Builders_Net', 3000, 1700 + 1000 * x, -520, collide=True)
for x, z in ((RIDE_X - 500, -450), (RIDE_X + 500, -450)):
    rope((x, -5000, z), (x, 3000, z), 1.6, 'Nets')
    for y in GANTRIES:
        if -5000 < y < 3000 and (x < RIDE_X or not B_DECK[2] - 50 < y < B_DECK[3] + 50) and not (x < A_DECK[1] and A_DECK[2] < y < A_DECK[3]):
            rope((x, y, z), (x, y, GIRDER + 180), 0.8, 'Nets')

# --- The great one -----------------------------------------------------------------------------------------------------------

TOP = GREAT_LOW + kit.GREAT[2]
great = p.mover('Builders_Great', 'SM_Builders_Great', GREAT_X, GREAT_REST, GREAT_LOW, (0, -GREAT_REST, 0), GREAT_SPEED, sounds='weight', acceleration=GREAT_SOFT,
                slow_parts=[(5200.0, GREAT_REST, 110.0)], start_sound='Structure_Groan_1', stop_sound='Mass_Set', sound_radius=14000.0)       # cm. Slow before its front reaches the ride
p.attach(p.single('Builders_Yoke', 'SM_Builders_Yoke', GREAT_X, GREAT_REST, TOP), great)
# Its front end carries work lamps, low enough to be seen from the ride
for k, (x, up) in enumerate(((-250, 1120), (250, 1120), (-250, 2180), (250, 2180), (0, 1650))):
    p.attach(p.single(f'Builders_Great_Lamp_{k}', 'SM_LightStrip', GREAT_X + x, GREAT_REST - 3112, GREAT_LOW + up, -90, scale=(1.4, 0.6, 0.8)), great)
for k, dy in enumerate((-2700, -1500, 0, 1500, 2700)):
    p.attach(p.single(f'Builders_Great_Side_{k}', 'SM_LightStrip', GREAT_X + 434, GREAT_REST + dy, GREAT_LOW + 1290, 0, scale=(1, 0.5, 0.6)), great)
# In the middle of its side one looks into a stair hall, lit already. It is what remains to be seen when the gap is closed
for k, (x, y, up, high) in enumerate(((-240, 380, 1444, 0.5), (-240, 865, 1084, 0.4))):
    p.attach(p.single(f'Builders_Great_Door_{k}', 'SM_LightStrip_Warm', GREAT_X + x, GREAT_REST + y, GREAT_LOW + up, 0, scale=(1, 0.32, high)), great)
p.attach(p.single('Builders_Great_Hall', 'SM_LightStrip_Warm', GREAT_X + 120, GREAT_REST + 591, GREAT_LOW + 1520, 0, scale=(1, 0.7, 0.6)), great)
p.attach(p.lamp('Builders_Great_Room', GREAT_X + 90, GREAT_REST + 480, GREAT_LOW + 1400, 70, 1300, False, 0, (255, 212, 164), 0, 0), great)
for side in (-1, 1):
    p.block('Girder', GREAT_X + side * 128 - 22, GREAT_X + side * 128 + 22, -2700, 11400, GIRDER, GIRDER + 150, False)
p.block('Girder', GREAT_X - 151, GREAT_X + 151, -2701, 11401, GIRDER + 150, GIRDER + 175, False)
# It groans a moment before it moves. Everybody who sees it stands on the ride by then
p.trigger('Builders_Close', RIDE_X - 220, RIDE_X + 220, -3400, -2400, -20, 260, [(L('Builders_Great'), ACT.MOVE_TO_END, 0.3)])

# --- Station B and the ledge on the east side ---------------------------------------------------------------------------------

# The line everything hangs on (docs/spoilers/REASON.md): the crack has cut it. One end hangs out of the west wall, the other one over the ledge at the east wall
p.thread('Builders')
for x, y, z in ((WEST + 30, 1720, 1130), (EAST - 30, 2560, 965)):                      # what it comes out of
    for k, wide in ((0, 96), (1, 76)):
        p.block('Thread/Box', x - 34 - 12 * k, x + 34 + 12 * k, y - wide / 2, y + wide / 2, z - wide / 2, z + wide / 2, collide=False)

x0, x1, y0, y1 = B_DECK
for low, high in ((y0, STOP_B - 200), (STOP_B - 200, STOP_B + 200), (STOP_B + 200, y1)):
    deck('Station_B', x0, x1, low, high, 0, 'x', nobody if high - low != 400 else lambda i, j: True)
p.rail('Way/Rail', x0 + 9, y0 + 9, x0 + 9, STOP_B - GATE, 0)
p.rail('Way/Rail', x0 + 9, STOP_B + GATE, x0 + 9, y1 - 9, 0)
p.rail('Way/Rail', x0 + 9, y0 + 9, WALK_EAST - 6, y0 + 9, 0)
p.rail('Way/Rail', x0 + 9, y1 - 9, LEDGE - 9, y1 - 9, 0)
for x in (2600, 3200):
    p.add('Way/Below_B', 'SM_Beam', x, y0 + 40, -101, yaw=90, scale=((y1 - y0 - 80) / 1000, 1.2, 1.3))
for y in (y0 + 160, y1 - 160):
    p.turned('Way/Below_B', 2960, y, -560, 1330, 44, 60, 180, 38, collide=False)
stack(3230, 250, 0, 2, 0, collide=True)
deck('Ledge_1a', LEDGE, WALK_EAST, 1200, JUMP[0], 0)
deck('Ledge_1b', LEDGE, WALK_EAST, JUMP[1], STEP_HOLE[0], L1)
deck('Ledge_1c', LEDGE, WALK_EAST, STEP_HOLE[1], L1_END, L1)
brackets(EAST - 60, -1, (1500, 2100, 2800), 0, 1.15)
brackets(EAST - 60, -1, (3460, 4100, 4800, 5480, 6450, 7100, 7750, 8300, 9300), L1, 1.15)
p.rail('Way/Rail', LEDGE + 9, 1209, LEDGE + 9, 2300, 0)
p.rail('Way/Rail', LEDGE + 9, 3900, LEDGE + 9, 4700, L1)
p.rail('Way/Rail', LEDGE + 9, 6700, LEDGE + 9, 8480, L1)
p.rail('Way/Rail', LEDGE + 9, 9120, LEDGE + 9, L1_END - 9, L1)
p.rail('Way/Rail', LEDGE + 9, L1_END - 9, WALK_EAST - 6, L1_END - 9, L1)

# The missing block. It comes on two beams that end in front of the ledge
step = p.mover('Builders_Step', 'SM_Builders_Block', STEP_FROM, STEP_Y, L1 - 1, (LEDGE + 200 - STEP_FROM, 0, 0), PACE, sounds='weight', acceleration=SOFT, start_sound='Structure_Groan_2',
               stop_sound='Block_Set', sound_radius=5000.0)
p.attach(p.single('Builders_Step_Fork', 'SM_Beam', STEP_FROM - 640, STEP_Y, L1 - 102, scale=(0.7, 3.0, 1.2)), step)
for side in (-1, 1):
    p.add('Way/Slide', 'SM_Beam', 1560, STEP_Y + side * 200, L1 - 163, scale=(1.5, 1, 1.4))
for y in (STEP_Y - 200, STEP_Y + 200):
    for x in (1590, 2980):
        rope((x, y + math.copysign(130, y - STEP_Y), L1 - 200), (x, 5400 if y < STEP_Y else 7150, GIRDER + 178), 0.9)
    p.block('Way/Slide', 1570, 1610, STEP_Y - 340, STEP_Y + 340, L1 - 222 - (y > STEP_Y), L1 - 200, False)
    p.block('Way/Slide', 2960, 3000, STEP_Y - 340, STEP_Y + 340, L1 - 222 - (y > STEP_Y), L1 - 200, False)
# A red cage around the hole says what is missing
for i, y in enumerate((STEP_HOLE[0] - 10, STEP_HOLE[1] + 10)):
    for x in (LEDGE + 9, WALK_EAST - 9):
        p.block('Way/Guide', x - 8, x + 8, y - 8, y + 8, L1 - 1, L1 + 300, False)
    p.block('Way/Guide', LEDGE + 1.5, WALK_EAST - 1.5, y - 7, y + 7, L1 + 286, L1 + 302, False)
    edges_y(STEP_HOLE[i], LEDGE, WALK_EAST, L1, 1 if i == 0 else -1)
for x in (LEDGE + 9, WALK_EAST - 9):
    p.block('Way/Guide', x - 7, x + 7, STEP_HOLE[0] - 2, STEP_HOLE[1] + 2, L1 + 287, L1 + 301, False)
p.trigger('Builders_Step_Comes', LEDGE - 60, WALK_EAST, JUMP[1], 4300, L1 - 20, L1 + 260, [(L('Builders_Step'), ACT.MOVE_TO_END, 0)])

# --- Pier, lift and yard ---------------------------------------------------------------------------------------------------------

x0, x1, y0, y1 = PIER
p.block('Pier', 1700, x1 + 1, y0 + 100, y1 - 100, Z0, YARD - 100)
for j in range(4):
    z = YARD - 100 - 2000 * (j + 1)
    p.add('Pier/Skin', WALLS[j % 2], x0 + 82, (y0 + y1) / 2, z, yaw=180, scale=(1, 1.2, 1))
    p.add('Pier/Skin', WALLS[1 - j % 2], (x0 + x1) / 2, y0 + 84, z, yaw=-90, scale=(1, 0.525, 1))
    p.add('Pier/Skin', WALLS[j % 2], (x0 + x1) / 2, y1 - 84, z, yaw=90, scale=(1, 0.525, 1))
for k in range(9):                                      # joints beside the lift, flat enough for it to pass
    z = L1 + 290 * k + 60
    p.block('Pier/Joints', x1 - 4, x1 + 5, y0 + 104, y1 - 104, z, z + 22 + 6 * (k % 3), False)
for a, b in ((y0 + 104, LIFT[1] - 400), (LIFT[1] + 400, y1 - 104)):       # beside the lift there is room for real beams: what is left of the scaffold, and it throws a shadow down the wall
    for k in range(1, 9, 2):
        z = L1 + 290 * k + 60
        p.block('Pier/Beams', x1 - 4, x1 + 24, a, b, z - 6, z + 32, False)
        for i in range(1, max(2, round((b - a) / 230))):
            y = a + (b - a) * i / max(2, round((b - a) / 230))
            p.block('Pier/Beams', x1 - 4, x1 + 20, y - 5, y + 5, z - 44, z - 5, False)
        for up in (39, 46):
            p.block('Pier/Beams', x1 + 4, x1 + 9, a + 12, b - 12, z + up, z + up + 4, False)
for i in range(round((y1 - y0 - 208) / 260) + 1):       # and upright ones, with the holes of the ties that held the boards
    y = y0 + 104 + (y1 - y0 - 208) * i / round((y1 - y0 - 208) / 260)
    if 0 < i < round((y1 - y0 - 208) / 260):
        p.block('Pier/Joints', x1 - 4, x1 + 2, y - 2.5, y + 2.5, L1 - 60, YARD - 101, False)
    for k in range(9):
        for up in (95, 215):
            if abs(y + 65 - LIFT[1]) < 1200 and y + 65 < y1 - 110:
                p.block('Pier/Joints', x1 - 4, x1 + 1.8, y + 61, y + 69, L1 + 290 * k + up, L1 + 290 * k + up + 8, False)
for k in range(1, 25):                                  # how high one is: a painted line every meter, a long one with its number in squares every five
    y, z = LIFT[1] - 150, L1 + 100 * k
    p.block('Pier/Marks', x1 - 4, x1 + 1.5, y - (75 if k % 5 == 0 else 26), y + 26, z - (4 if k % 5 == 0 else 2), z + (4 if k % 5 == 0 else 2), False)
    for q in range(k // 5 if k % 5 == 0 else 0):
        p.block('Pier/Marks', x1 - 4, x1 + 1.5, y - 75 + 21 * q, y - 62 + 21 * q, z + 12, z + 25, False)
for y in (LIFT[1] - 360, LIFT[1] + 360):
    for k in range(3):
        p.add('Pier/Rack', 'SM_Works_Rail', x1 + 1, y, L1 - 60 + 880 * k, scale=(1, 1, 0.88))
for k in range(9):                                      # what holds the blocks to each other, close enough to the lift to look at: a plate with four bolts in every course
    y, z = LIFT[1] - 255, L1 + 290 * k + 205
    p.block('Pier/Lines', x1 - 4, x1 + 3, y - 19, y + 19, z - 19, z + 19, False)
    for dy in (-12, 12):
        for dz in (-12, 12):
            p.block('Pier/Lines', x1 + 2, x1 + 7, y + dy - 3, y + dy + 3, z + dz - 3, z + dz + 3, False)
for dy, thick in ((-470, 7), (-484, 4), (-494, 4)):     # lines beside the rack, held in every course, with a box in every third
    p.block('Pier/Lines', x1 + 3, x1 + 3 + thick, LIFT[1] + dy - thick / 2, LIFT[1] + dy + thick / 2, L1 - 60, YARD - 101, False)
for k in range(17):
    z = L1 + 145 * k + 20
    p.block('Pier/Lines', x1 - 4, x1 + 12, LIFT[1] - 499, LIFT[1] - 463, z, z + 4, False)
    if k % 6 == 3:
        p.block('Pier/Lines', x1 - 4, x1 + 22, LIFT[1] - 508, LIFT[1] - 456, z + 30, z + 104, False)
        p.block('Pier/Lines', x1 + 21, x1 + 23.5, LIFT[1] - 503, LIFT[1] - 461, z + 35, z + 99, False)
for y, z, wide, tall in ((LIFT[1] - 40, L1 + 940, 120, 84), (LIFT[1] - 760, L1 + 520, 170, 110), (LIFT[1] - 620, L1 + 1700, 90, 130), (LIFT[1] + 60, L1 + 1990, 100, 70)):       # mended with raw stone
    p.block('Pier/Patch', x1 - 4, x1 + 4, y - wide / 2, y + wide / 2, z, z + tall, False)
# The wall on the other side of the lift, high above the heads on the ledge: pipes that go up in racks, and boxes on their lines
for y in (8560, 7640, 6860):
    for dy, radius in ((0, 26), (66, 15), (106, 15)):
        for k in range(2):
            p.add('Walls/Pipes', 'SM_Pipe', 3400, y - dy, 470 + 850 * k, yaw=180, scale=(radius / 60, radius / 60, 0.85), collide=False)
    for k in range(4):
        p.block('Way/Pipes', 3374, 3502, y - 132, y + 40, 520 + 440 * k, 534 + 440 * k, False)
        for dy in (-126, 34):
            p.block('Way/Pipes', 3440, 3502, y + dy - 5, y + dy + 5, 480 + 440 * k, 521 + 440 * k, False)
    for z0, z1 in ((420, 476), (2164, 2240)):           # above that are the new blocks, see fresh()
        p.block('Way/Pipes', 3362, 3502, y - 146, y + 52, z0, z1, False)
for y, z in ((8180, 1520), (7220, 1500), (7960, 980)):
    p.block('Way/Pipes', 3432, 3502, y - 62, y + 62, z, z + 190, False)
    p.block('Way/Pipes', 3428, 3434, y - 55, y - 2, z + 8, z + 182, False)
    p.block('Way/Pipes', 3428, 3434, y + 2, y + 55, z + 8, z + 182, False)
    p.block('Way/Pipes', 3420, 3430, y + 6, y + 12, z + 84, z + 108, False)
    for dy in (-30, 0, 24):
        rope((3478, y + dy, z + 186), (3478, y + dy, 1850), 0.7, 'Walls/Lines')
deck('Yard', *PIER, YARD, 'x', lambda i, j: j in (1, 3))            # from the lift, and to the ride
lift = p.mover('Builders_Lift', 'SM_Builders_Block_Railed', *LIFT, L1, (0, 0, YARD - L1), PACE, sounds='lift', acceleration=SOFT, slow_parts=[(YARD - L1 - 230, YARD - L1, 95)])
p.attach(p.single('Builders_Lift_Cage', 'SM_Builders_Cage', *LIFT, L1), lift)
p.attach(p.single('Builders_Lift_Strip', 'SM_LightStrip_Warm', LIFT[0], LIFT[1] + 60, L1 + kit.CAGE + 50, 0, scale=(0.6, 0.35, 0.5)), lift)
p.attach(p.lamp('Builders_Lift_Lamp', LIFT[0] - 90, LIFT[1] + 60, L1 + kit.CAGE + 20, 9, 900, strip=0), lift)          # its light goes up the pier with it, and every joint passes by
PLATE = B[1] / 2 - 21                                   # from the middle of a block to the plate for its button
p.attach(p.button('Button_Builders_Lift', LIFT[0], LIFT[1] + PLATE, L1 + 125, -90, [(L('Builders_Lift'), ACT.TOGGLE, 0)]), lift)
stand(3400, LIFT[1] + 420, L1, 180)
p.button('Button_Builders_Lift_Start', 3400, LIFT[1] + 420, L1 + 125, 180, [(L('Builders_Lift'), ACT.MOVE_TO_START, 0)])
stand(2560, LIFT[1] + 420, YARD, -90)
p.button('Button_Builders_Lift_End', 2560, LIFT[1] + 420, YARD + 125, -90, [(L('Builders_Lift'), ACT.MOVE_TO_END, 0)])
p.rail('Yard/Rail', x1 - 9, y0 + 9, x1 - 9, LIFT[1] - 280, YARD)
p.rail('Yard/Rail', x1 - 9, LIFT[1] + 280, x1 - 9, y1 - 9, YARD)
p.rail('Yard/Rail', x0 + 9, y0 + 9, x1 - 9, y0 + 9, YARD)
p.rail('Yard/Rail', x0 + 9, y1 - 9, x1 - 9, y1 - 9, YARD)
p.rail('Yard/Rail', x0 + 9, DIAGONAL[0][1] + GATE, x0 + 9, y1 - 9, YARD)
p.rail('Yard/Rail', x0 + 9, y0 + 9, x0 + 9, DIAGONAL[0][1] - GATE, YARD)
p.block('Yard/Sphere', 1640, 1760, 8560, 9040, YARD - 20, YARD + 330)
for y, z0, z1 in ((8580, 0, 340), (9020, 0, 340)):
    p.block('Yard/Sphere', 1626, 1776, y - 26, y + 26, YARD + z0, YARD + z1, False)
p.block('Yard/Sphere', 1622, 1779, 8550, 9050, YARD + 300, YARD + 346, False)
p.sphere('Sphere_Yard_2', 1760, 8800, YARD, 0, view=math.degrees(math.atan2(DIAGONAL[0][1] - 8800, 1600 - 1910)))
stack(2320, 9560, YARD, 3, 90, 'Yard/Stacks', True)
stack(1880, 9570, YARD, 1, 90, 'Yard/Stacks', True)
frames(2440, 7640, YARD, 2, 90, 'Yard/Frames')
p.block(CLIP, 2140, 2660, 7440, 7840, YARD, YARD + 400)

# --- The diagonal ride -------------------------------------------------------------------------------------------------------------

a, b = DIAGONAL
ride = p.mover('Builders_Diagonal', 'SM_Builders_Block_Railed', *a, tuple(b[k] - a[k] for k in range(3)), PACE, sounds='weight', acceleration=SOFT, slow_parts=[(math.dist(a, b) - 420, math.dist(a, b), 95)],
               start_sound='Structure_Groan_4', stop_sound='Block_Set', sound_radius=5000.0)
p.attach(p.single('Builders_Diagonal_Cage', 'SM_Builders_Cage', *a), ride)
p.attach(p.single('Builders_Diagonal_Strip', 'SM_LightStrip_Warm', a[0], a[1] + 60, a[2] + kit.CAGE + 50, 0, scale=(0.6, 0.35, 0.5)), ride)
p.attach(p.single('Builders_Diagonal_Hook', 'SM_Block', a[0], a[1], a[2] + (kit.CAGE + 90 + SLOPE_RUN - 12) / 2, scale=(0.16, 0.2, (SLOPE_RUN - 12 - kit.CAGE - 90) / 100)), ride)
p.attach(p.single('Builders_Diagonal_Trolley', 'SM_Block', a[0], a[1], a[2] + SLOPE_RUN - 20, -90, math.degrees(math.atan2(b[2] - a[2], a[1] - b[1])), scale=(1.7, 0.44, 0.2)), ride)
p.attach(p.button('Button_Builders_Diagonal', a[0], a[1] + PLATE, a[2] + 125, -90, [(L('Builders_Diagonal'), ACT.TOGGLE, 0)]), ride)
stand(1690, a[1] + 440, YARD, 0)
p.button('Button_Builders_Diagonal_Start', 1690, a[1] + 440, YARD + 125, 0, [(L('Builders_Diagonal'), ACT.MOVE_TO_START, 0)])
stand(1110, b[1] + 420, HIGH, 180)
p.button('Button_Builders_Diagonal_End', 1110, b[1] + 420, HIGH + 125, 180, [(L('Builders_Diagonal'), ACT.MOVE_TO_END, 0)])
way = [(b[k] - a[k]) / math.dist(a, b) for k in range(3)]
rails(tuple(a[k] - way[k] * 470 + (SLOPE_RUN if k == 2 else 0) for k in range(3)), tuple(b[k] + way[k] * 330 + (SLOPE_RUN if k == 2 else 0) for k in range(3)))
for t in (-0.088, 0.2, 0.45, 0.7, 1.05):                   # arms out of the west wall hold its rail
    x, y, z = (a[k] + (b[k] - a[k]) * t + (SLOPE_RUN + 150 if k == 2 else 0) for k in range(3))
    p.add('Rails/Arms', 'SM_Beam', 190, y, z, scale=(1.26, 0.9, 1.1))
    p.turned('Rails/Arms', 720, y, z - 350, 1180, 22, 30, 0, 34, collide=False)

# --- Above: west side ----------------------------------------------------------------------------------------------------------------

for low, high in ((DOCK[2], b[1] - 200), (b[1] - 200, b[1] + 200), (b[1] + 200, DOCK[3])):
    deck('Dock', DOCK[0], DOCK[1], low, high, HIGH, 'x', nobody if high - low != 400 else lambda i, j: True)
W3 = 690.0                                              # edge of the upper west ledge
deck('West_a', 250, W3, DOCK[3], L3_JUMP[0], HIGH)
deck('West_b', 250, W3, L3_JUMP[1], 9100, HIGH + L3_STEP)
for low, high in ((9100, CROSS_Y - 200), (CROSS_Y - 200, CROSS_Y + 200), (CROSS_Y + 200, 10100)):
    deck('West_c', 250, 900, low, high, HIGH + L3_STEP, 'x', nobody if high - low != 400 or low == 9100 else lambda i, j: True)
brackets(WEST + 40, 1, (4700, 5300, 5880), HIGH, 1.0)
brackets(WEST + 40, 1, (6400, 7000, 7600, 8200, 8900, 9400, 9950), HIGH + L3_STEP, 1.05)
for y in (DOCK[2] + 160, DOCK[3] - 160):
    p.add('Way/Below_3', 'SM_Beam', 190, y, HIGH - 101, scale=(0.96, 1.2, 1.3))
    p.turned('Way/Below_3', 640, y, HIGH - 520, 1180, 40, 54, 0, 38, collide=False)
x0, x1, y0, y1 = DOCK
p.rail('Way/Rail', 300, y0 + 9, x1 - 9, y0 + 9, HIGH)
p.rail('Way/Rail', x1 - 9, y0 + 9, x1 - 9, b[1] - GATE, HIGH)
p.rail('Way/Rail', x1 - 9, b[1] + GATE, x1 - 9, y1 - 9, HIGH)
p.rail('Way/Rail', W3 + 9, y1 - 9, x1 - 9, y1 - 9, HIGH)
p.rail('Way/Rail', W3 - 9, y1 + 9, W3 - 9, 5500, HIGH)
p.rail('Way/Rail', W3 - 9, 6900, W3 - 9, SWING_Y - 95, HIGH + L3_STEP)
p.rail('Way/Rail', W3 - 9, SWING_Y + 95, W3 - 9, 9091, HIGH + L3_STEP)
p.rail('Way/Rail', 300, 10091, 891, 10091, HIGH + L3_STEP)
p.rail('Way/Rail', 891, 9960, 891, 10091, HIGH + L3_STEP)
for i, y in enumerate((7500, 8100, 8700)):              # empty cells above the ledge, the next row of blocks will go in there
    p.add('Frames', 'SM_Builders_Frame', 480, y, HIGH + L3_STEP + 300 + 5 * i, yaw=0)
    p.add('Frames', 'SM_Builders_Frame', 480, y, HIGH + L3_STEP + 700 + 5 * i, yaw=180)
stack(420, 3700, HIGH, 2, 0, collide=True)

# --- Over the crack ----------------------------------------------------------------------------------------------------------------------

CEIL = 8000.0
truss(CROSS_Y, CEIL)
for i, (x, z) in enumerate(HANGING):
    deck('Crossing', x - 300, x + 300, CROSS_Y - 200, CROSS_Y + 200, z, along='x')
    edges_x(x - 300, CROSS_Y - 200, CROSS_Y + 200, z, -1)
    edges_x(x + 300, CROSS_Y - 200, CROSS_Y + 200, z, 1)
    # Held by stiff steel, so one sees that it hangs still and may be stepped on at any time
    for sy in (-193, 193):
        y = CROSS_Y + sy
        for sx in (-290, 290):
            p.block('Crossing/Frames', x + sx - 9, x + sx + 9, y - 9, y + 9, z - 128, CEIL + 10, False)
        p.block('Crossing/Frames', x - 299, x + 299, y - 8, y + 8, z - 124, z - 100.5, False)
        for k in range(3):
            low, high = z + 345 + (CEIL - z - 345) / 3 * k, z + 345 + (CEIL - z - 345) / 3 * (k + 1)         # high enough to jump below it
            p.block('Crossing/Frames', x - 282, x + 282, y - 6, y + 6, low - 7, low + 7, False)
            p.turned('Crossing/Frames', x, y, (low + high) / 2 + 4, math.hypot(566, high - low), 7, 8, 0, math.degrees(math.atan2(high - low, 566)) * (1 if (k + i) % 2 else -1), collide=False)
    for sx in (-290, 290):
        for up in (-117, 345):
            p.block('Crossing/Frames', x + sx - 6, x + sx + 6, CROSS_Y - 184, CROSS_Y + 184, z + up - 6, z + up + 6, False)
E3 = 2910.0
deck('East_a', E3, WALK_EAST, 9100, 10500, HIGH)
deck('East_b', LEDGE, WALK_EAST, 10500, STAIRS[0][1] + 20, HIGH)
deck('East_c', 2500, WALK_EAST, STAIRS[0][1] + 800, STAIRS[1][1] + 20, HIGH + 500, worn=lambda i, j: i != j)
deck('East_d', ROW_X, 3000, STAIRS[1][1] + 800, 15000, SITE, worn=lambda i, j: j == 0)
deck('East_d', 3000, WALK_EAST, 13980, 15000, SITE, worn=nobody)
deck('West_c2', 900, ROW_END, ROW_Y - 200, ROW_Y + 200, GOAL, 'x', nobody)
deck('West_d', 250, 900, 14400, STAIRS[2][1] + 20, GOAL, worn=lambda i, j: i == 0)
deck('West_e', 250, 900, STAIRS[2][1] + 800, 16400, UPPER, worn=lambda i, j: i == 0)
deck('Bridge_2', 900, GAP_2[0], 15900, 16200, UPPER, along='x')
deck('Bridge_2', GAP_2[1], 2900, 15900, 16200, UPPER, along='x')
deck('East_e', 2900, WALK_EAST, 15800, 16220, UPPER, 'x')
deck('East_f', 2900, WALK_EAST, 16800, 17200, EXIT[2], 'x')
deck('East_f', 2900, WALK_EAST, 17200, 17400, EXIT[2], 'x', nobody)
for x, y, z in STAIRS:
    p.add('Way/Stairs', 'SM_Stair', x, y, z - 0.5, yaw=90, collide=True)
low, high = UPPER, EXIT[2]
p.turned('Way/Ramp', 3200, 16505, (low + high) / 2, math.hypot(610, high - low), 560, 60, 90, math.degrees(math.atan2(high - low, 610)))
FLOORS['Ramp'] = [(2920, 3480, 16200, 16810, high)]
for i in range(8):
    p.turned('Way/Ramp', 3200, 16260 + 70 * i, low + (16260 + 70 * i - 16200) * (high - low) / 610 + 3, 8, 540, 6, 90, math.degrees(math.atan2(high - low, 610)), collide=False)
for y, z, x0 in ((12300, HIGH + 500, 190), (13000, HIGH + 500, 190), (14250, SITE, ROW_X + 10), (14850, SITE, ROW_X + 10), (16050, UPPER, 190), (17100, EXIT[2], 190), (9300, HIGH, 2400), (10300, HIGH, 2400)):
    truss(y, z - 101 - 324, x0, 3560)
    if x0 > 2000:
        p.turned('Way/Below_3', 2960, y, z - 760, 1300, 40, 54, 180, 38, collide=False)
brackets(EAST - 60, -1, (10750, 11100), HIGH, 1.1)
for y in (14550, 14860):
    truss(y, GOAL - 101 - 324, 190, ROW_END - 20)
    p.turned('Way/Below_3', 720, y, GOAL - 790, 1250, 40, 54, 0, 38, collide=False)
p.rail('Way/Rail', E3 + 9, 9109, E3 + 9, CROSS_Y - 260, HIGH)
p.rail('Way/Rail', E3 + 9, CROSS_Y + 260, E3 + 9, 10491, HIGH)
p.rail('Way/Rail', E3 + 9, 9109, WALK_EAST - 6, 9109, HIGH)
p.rail('Way/Rail', E3 + 9, 10491, LEDGE, 10491, HIGH)
p.rail('Way/Rail', LEDGE + 9, 10509, LEDGE + 9, 11190, HIGH)
UP_1, UP_2, UP_LOOK = (3170, 3490), (2540, 2860), (LOOK_X - 160, LOOK_X + 160)      # x of the stairs that end or begin at a landing
for y0, y1, z, x0, ahead, behind in ((12000, 13220, HIGH + 500, 2500, (UP_2,), (UP_1,)), (14000, 15000, SITE, ROW_X, (), (UP_2, UP_LOOK)),
                                     (15800, 16220, UPPER, 2900, None, ()), (16800, 17400, EXIT[2], 2900, (), None)):
    gate = {14000: (ROW_Y - 160, ROW_Y + 160), 15800: (15900, 16200)}.get(y0)
    for u0, u1 in (((y0 + 9, gate[0]), (gate[1], y1 - 9)) if gate else ((y0 + 9, y1 - 9),)):
        if u1 - u0 > 25:
            p.rail('Way/Rail', x0 + 9, u0, x0 + 9, u1, z)
    for y, holes in ((y1 - 9, ahead), (y0 + 9, behind)):
        at = x0 + 9
        for h0, h1 in holes or ():
            if h0 - at > 60:
                p.rail('Way/Rail', at, y, h0 - 10, y, z)
            at = h1 + 10
        if holes is not None and WALK_EAST - 6 - at > 60:
            p.rail('Way/Rail', at, y, WALK_EAST - 6, y, z)
for x0, x1, y0, y1, z in ((909, ROW_END - 9, ROW_Y - 191, ROW_Y + 191, GOAL), (909, GAP_2[0] - 60, 15909, 16191, UPPER), (GAP_2[1] + 60, 2891, 15909, 16191, UPPER)):
    p.rail('Way/Rail', x0, y0, x1, y0, z)
    p.rail('Way/Rail', x0, y1, x1, y1, z)
for x0, y0, x1, y1, z in ((300, 14409, 891, 14409, GOAL), (891, 14409, 891, ROW_Y - 200, GOAL), (891, ROW_Y + 200, 891, 15011, GOAL), (640, 15011, 891, 15011, GOAL),
                          (640, 15809, 891, 15809, UPPER), (891, 15809, 891, 15900, UPPER), (891, 16200, 891, 16391, UPPER), (300, 16391, 891, 16391, UPPER)):
    p.rail('Way/Rail', x0, y0, x1, y1, z)
for x in (2911, 3489):
    p.turned(CLIP, x, 16505, (low + high) / 2 + 110, math.hypot(610, high - low), 10, 130, 90, math.degrees(math.atan2(high - low, 610)))
    for h in (38, 74, 110):
        p.turned('Way/Rail', x, 16505, (low + high) / 2 + h, math.hypot(610, high - low), 5, 5, 90, math.degrees(math.atan2(high - low, 610)), collide=False)

# Between the floors and the east wall, where the dust gathers
for y0, y1, z in ((0, JUMP[0], 0), (JUMP[1], STEP_HOLE[0], L1), (STEP_HOLE[1], L1_END, L1), (9100, STAIRS[0][1] + 20, HIGH), (12000, 13220, HIGH + 500), (13980, 15000, SITE), (12850, 13220, LOOK),
                  (15800, 16220, UPPER)):
    p.block('Walls/Kerb', WALK_EAST - 1.5, EAST + 8, y0 + 1, y1 - 1, z - 70, z + 11)
edges_y(JUMP[0], LEDGE, WALK_EAST, 0, 1)
edges_y(JUMP[1], LEDGE, WALK_EAST, L1, -1)
edges_y(L3_JUMP[0], 250, W3, HIGH, 1)
edges_y(L3_JUMP[1], 250, W3, HIGH + L3_STEP, -1)
edges_x(900, CROSS_Y - 200, CROSS_Y + 200, HIGH + L3_STEP, 1)
edges_x(E3, CROSS_Y - 250, CROSS_Y + 250, HIGH, -1)
edges_x(ROW_X, ROW_Y - 160, ROW_Y + 160, SITE, -1)
edges_x(ROW_END, ROW_Y - 160, ROW_Y + 160, GOAL, 1)
edges_x(GAP_2[0], 15900, 16200, UPPER, 1)
edges_x(GAP_2[1], 15900, 16200, UPPER, -1)
for x, y, z, yaw, wide in ((3295, JUMP[0], 0, 90, 380), (3295, JUMP[1], L1, -90, 380), (470, L3_JUMP[0], HIGH, 90, 400), (470, L3_JUMP[1], HIGH + L3_STEP, -90, 400),
                           (GAP_2[0], 16050, UPPER, 0, 270), (GAP_2[1], 16050, UPPER, 180, 270)):
    iron('Way/Iron', x, y, z, yaw, wide)
for x, at, z, out in ((A_DECK[1], STOP_A, 0, 1), (B_DECK[0], STOP_B, 0, -1), (PIER[1], LIFT[1], YARD, 1), (LEDGE, LIFT[1], L1, -1), (PIER[0], DIAGONAL[0][1], YARD, -1), (DOCK[1], DIAGONAL[1][1], HIGH, 1)):
    edges_x(x, at - GATE + 10, at + GATE - 10, z, out)

# --- The site: here the player builds ------------------------------------------------------------------------------------------------------

p.block('Way/Stands', WALK_EAST - 60, EAST - 20, 14130, 14570, SITE - 20, SITE + 330)                       # what the sphere sits on
p.sphere('Sphere_Site', WALK_EAST - 60, 14350, SITE, 180, view=165, touch=800.0)

# The seats: a red girder with steps above nothing. It is thin and has no collision, so nobody who falls can get stuck on it
low = SITE - 420
for side in (-1, 1):
    y = ROW_Y + side * 137
    p.block('Way/Seats', ROW_END - 30, ROW_X + 30, y - 11, y + 11, low, low + 36, False)
    p.block('Way/Seats', ROW_END - 30, ROW_X + 30, y - 7, y + 7, low + 118, low + 134, False)
for i, (u, z) in enumerate(kit.SEATS):
    x0, x1, floor = ROW_X - u - kit.STONE[0], ROW_X - u, SITE + z - kit.STONE[2]
    for side in (-1, 1):
        y = ROW_Y + side * 137
        p.block('Way/Seats', x0 + 1, x1 - 1, y - 12, y + 12, floor - 22, floor - 0.5, False)
        for x in (x0 + 12, x1 - 12):
            p.block('Way/Seats', x - 9, x + 9, y - 8, y + 8, low + 30, floor - 20, False)
        for x in (x0 + 26, x1 - 26):                    # they lead a stone into its place
            p.block('Way/Seats', x - 14, x + 14, *sorted((ROW_Y + side * 153, ROW_Y + side * 158)), floor - 12, floor + 46, False)
            p.block('Way/Seats', x - 10, x + 10, *sorted((ROW_Y + side * 147, ROW_Y + side * 155)), floor - 11, floor - 3, False)
        p.turned('Way/Seats', (x0 + x1) / 2, y, (low + 126 + floor) / 2, math.hypot(172, floor - low - 150), 7, 8, 0, math.degrees(math.atan2(floor - low - 150, 172)) * (1 if i % 2 else -1), collide=False)
    for x in (x0 + 12, x1 - 12):
        p.block('Way/Seats', x - 8, x + 8, ROW_Y - 126, ROW_Y + 126, floor - 20, floor - 4, False)
for y in (ROW_Y - 176, ROW_Y + 164):                    # where the stones wait: a red frame on the floor
    p.block('Way/Edge', ROW_X - PILE - 122, ROW_X - PILE + 122, y, y + 12, SITE - 0.6, SITE + 0.8, False)
for x in (ROW_X - PILE - 122, ROW_X - PILE + 110):
    p.block('Way/Edge', x, x + 12, ROW_Y - 176, ROW_Y + 176, SITE - 0.7, SITE + 0.7, False)

# The crane. Two runways across the row, hung from two girders
crane = p.spawn(unreal.StratumBlockCrane, 'Builders_Crane', f'{p.tag}/Mechanisms', ROW_X, ROW_Y, SITE, 180)
for part, mesh in (('bridge', 'Bridge'), ('trolley', 'Trolley'), ('rope', 'Hoist_Rope'), ('hook', 'Grab')):
    crane.get_editor_property(part).set_static_mesh(p.mesh(f'SM_Builders_{mesh}'))
stops = []
for along, floor, blocks, room in ((PILE, 0, STONES - 1, STONES - 1), *((u + kit.STONE[0] / 2, z - kit.STONE[2], 0, 1) for u, z in kit.SEATS)):
    stop = unreal.StratumCraneStop()
    for key, value in (('along', float(along)), ('floor', float(floor)), ('blocks', blocks), ('room', room)):
        stop.set_editor_property(key, value)
    stops.append(stop)
p.put(crane, stops=stops, start_stop=SITE_START[2], block_mesh=p.mesh('SM_Builders_Stone'), block_height=kit.STONE[2], rail_height=RAIL, hang_height=HANG, trolley_speed=260.0, hook_speed=280.0,
      acceleration=260.0, grip_time=0.5, away_offset=unreal.Vector(0, CRANE_AWAY, 0), away_speed=150.0, loop_sound='Crank_Loop', loop_volume=0.8, hook_loop_sound='Chains_Loop',
      start_sound='Chain_Tighten', take_sound='Bolt_Stop', set_sound='Stone_Set', away_sound='Structure_Groan_3', sound_radius=9000.0)          # it hangs 13 m from who runs it
for k, (x, out) in enumerate(((ROW_X - kit.BRIDGE[0], 1), (ROW_X - kit.BRIDGE[1], -1))):
    p.add('Rails/Site', 'SM_Beam', x, ROW_Y - CRANE_AWAY - 240, SITE + RAIL, yaw=90, scale=((CRANE_AWAY + 560) / 1000, 1, 1))
    for y in (14100, 14995):
        if out < 0:
            p.block('Rails/Hangers', x - 48, x - 30, y - 9, y + 9, SITE + RAIL - 84, CRANE_AT + 10, False)
            p.block('Rails/Hangers', x - 48, x + 22, y - 8, y + 8, SITE + RAIL - 84, SITE + RAIL - 66, False)
        else:                                           # close enough to the wall, and above it one of the arms passes
            p.add('Rails/Arms', 'SM_Beam', x - 40, y, SITE + RAIL - 62, scale=(0.24, 0.8, 0.9))
            p.turned('Rails/Arms', x + 92, y, SITE + RAIL - 150, 230, 14, 20, 180, 48, collide=False)
for y in (14100, 15080):                                # so high that they are not in the way when one looks at the house, and beside its way down
    truss(y, CRANE_AT)
START_X = ROW_X - kit.SEATS[SITE_START[2] - 1][0] - kit.STONE[0] / 2
for side in (-1, 1):                                    # its work light goes with the trolley: whatever the player sets down is the brightest thing far and wide
    p.attach(p.single(f'Builders_Crane_Lamp_{side}', 'SM_Builders_Lamp', START_X, ROW_Y + side * 122, SITE + RAIL - 46, 90, -90), crane, 'trolley')
    p.attach(p.single(f'Builders_Beam_Crane_{side}', 'SM_Builders_Dust', START_X, ROW_Y + side * 122, SITE + RAIL - 46, 90, -90, scale=(0.75, 0.55, 0.55), folder='Effects'), crane, 'trolley')
p.attach(p.spot('Builders_Crane_Light', START_X, ROW_Y, SITE + RAIL - 62, (START_X, ROW_Y + 1, SITE), 620, 1700, 46, 14, False, WHITE), crane, 'trolley')

# The look-out: the way goes up another flight and out over the crack
p.add('Way/Stairs', 'SM_Stair', LOOK_X, 14000, SITE - 0.5, yaw=-90, collide=True)
x0, x1, y0, y1 = 1550, WALK_EAST, 12850, 13220
sx0, sx1, sy1 = 1650, 2250, 13520
deck('Lookout', x0, x1, y0, y1, LOOK, 'x', nobody)
deck('Lookout', sx0, sx1, y1, sy1, LOOK, 'x', nobody)
truss(12950, LOOK - 101 - 324)
for x in (sx0 + 90, sx1 - 90):
    p.add('Way/Below_3', 'SM_Beam', x, y0 + 20, LOOK - 101, yaw=90, scale=(0.63, 1.1, 1.2))
p.rail('Way/Rail', x0 + 9, y0 + 9, x1 - 6, y0 + 9, LOOK)
p.rail('Way/Rail', x0 + 9, y0 + 9, x0 + 9, y1 - 9, LOOK)
for a, b in ((x0 + 9, sx0 + 9), (sx1 - 9, UP_LOOK[0] - 10), (UP_LOOK[1] + 10, x1 - 6)):
    p.rail('Way/Rail', a, y1 - 9, b, y1 - 9, LOOK)
p.rail('Way/Rail', sx0 + 9, y1 - 9, sx0 + 9, sy1 - 9, LOOK)
p.rail('Way/Rail', sx1 - 9, y1 - 9, sx1 - 9, sy1 - 9, LOOK)
p.rail('Way/Rail', sx0 + 9, sy1 - 9, sx1 - 9, sy1 - 9, LOOK)
# Three buttons on one plate, with an arrow each: the crane goes to the left, its hook goes down, the crane goes to the right. All of them within reach of one spot without
# a step, and so low that one looks over them at the seats. The lamp above them hangs from a frame, and there the cable to the crane begins
sx, y = STAND[0], 13444
for side in (-1, 1):
    p.block('Way/Guide', sx + side * 164 - 6, sx + side * 164 + 6, y - 6, y + 6, LOOK - 1, LOOK + 338, False)
p.block('Way/Guide', sx - 176, sx + 176, y - 7, y + 7, LOOK + 324, LOOK + 340, False)
p.stand('Rails/Stand', sx, 13452, LOOK, -90, top=PANEL_TOP, wide=122)
for label, arrow, side, action in (('Button_Site_Back', 'Left', 1, ACT.MOVE_TO_START), ('Button_Site_Hook', 'Down', 0, ACT.TOGGLE), ('Button_Site_On', 'Right', -1, ACT.MOVE_TO_END)):
    p.button(label, sx + side * 38, 13452, LOOK + PANEL_TOP - 21, -90, [(L('Builders_Crane'), action, 0)]).get_editor_property('mesh').set_static_mesh(p.mesh(f'SM_Button_Layer_{arrow}'))
cable((sx + 164, y, LOOK + 338), (ROW_X - kit.BRIDGE[0] - 30, 13800, SITE + RAIL - 40), 60, 1.4, 'Rails/Cable')

# What the site makes of it: a house that has waited above all the time comes down on the stones
middle = (ROW_X + ROW_END) / 2
house = p.spawn(unreal.StratumCarefulMover, 'Builders_House', f'{p.tag}/Mechanisms', middle, ROW_Y, SITE + HOUSE_UP, 180)
house.get_editor_property('moving_mesh').set_static_mesh(p.mesh('SM_Builders_House'))
slow = unreal.StratumSlowPart()
for key, value in (('from', HOUSE_UP - 260), ('to', HOUSE_UP), ('speed', 90)):
    slow.set_editor_property(key, float(value))
p.put(house, end_offset=unreal.Vector(0, 0, -HOUSE_UP), speed=HOUSE_SPEED, acceleration=HOUSE_SOFT, slow_parts=[slow], keep_out_center=unreal.Vector(0, 0, 450 - HOUSE_UP),
      keep_out_extent=unreal.Vector(kit.ROW / 2 + 340, 500, 620), loop_sound='Weight_Loop', start_sound='Structure_Groan_5', stop_sound='Mass_Set', sound_radius=14000.0)
for k, (dx, dy) in enumerate(((-430, -100), (-430, 100), (430, -100), (430, 100))):
    p.attach(p.single(f'Builders_House_Rope_{k}', 'SM_Cable', middle + dx, ROW_Y + dy, SITE + HOUSE_UP + kit.HOUSE[3] + 28, 0, 90, scale=(5.0, 1.8, 1.8)), house)
for k, dx in enumerate((-250, 250)):
    p.attach(p.single(f'Builders_House_Strip_{k}', 'SM_LightStrip_Warm', middle + dx, ROW_Y, SITE + HOUSE_UP + 421, 0, scale=(1, 0.5, 0.5)), house)
truss(14400, 12000)
truss(15000, 12000)
# On the other side the work is done. The crane leaves at once, the house begins when one is on the stairs, from where nobody can stand below it in time. It waits for everybody else
p.trigger('Builders_Site_Done', 900, ROW_END - 25, ROW_Y - 190, ROW_Y + 190, GOAL - 20, GOAL + 260, [(L('Builders_Crane'), ACT.POWER_OFF, 0.6)])
p.trigger('Builders_House_Comes', 250, 1700, 15300, 16400, GOAL + 100, UPPER + 260, [(L('Builders_House'), ACT.MOVE_TO_END, HOUSE_WAIT)], look_at='Builders_Crane', look_angle=50, look_patience=3)

# The gap in front of the red door is the next one to be closed: the same red frame as around the missing block, and the block for it already hangs above, going up and down a little.
# It stays 380 above the floor, high enough to jump below it
for i, x in enumerate((GAP_2[0] - 10, GAP_2[1] + 10)):
    for y in (15911, 16189):
        p.block('Way/Guide', x - 8, x + 8, y - 8, y + 8, UPPER - 1, UPPER + 300, False)
    p.block('Way/Guide', x - 7, x + 7, 15903, 16197, UPPER + 286, UPPER + 302, False)
    p.on_trail(('Gap_2', 'Gap_2_B')[i], 'SM_Lamp_Trail', (x + (22 if i == 0 else -22), 16050, UPPER + 294), (1895, 16050, UPPER + 240), (26, 0)[i], 1100, scale=(0.8, 0.6, 0.5), reach=1300)
for y in (15911, 16189):
    p.block('Way/Guide', GAP_2[0] - 2, GAP_2[1] + 2, y - 7, y + 7, UPPER + 287, UPPER + 301, False)
low = UPPER + 380 + B[2]
truss(16050, low + 460, 190, 3560)
following = p.drifter('Builders_Next', 'SM_Builders_Block', 1895, 16050, low, 90, travel=(0, 0, 130), speed=16, scale=(0.72, 0.435, 1))
if following:
    p.put(following, loop_sound='Chains_Loop', loop_volume=0.3, loop_radius=1800.0)
    for i, (dx, dy) in enumerate(((-112, -120), (112, -120), (112, 120), (-112, 120))):
        p.attach(p.single(f'Builders_Next_Rope_{i}', 'SM_Cable', 1895 + dx, 16050 + dy, low - 12, 0, 90, scale=(0.56, 0.9, 0.9)), following, 'mesh')

# The way out: a hole in the east wall
W = 'Walls/Exit'
ey, ez = EXIT[1], EXIT[2]
for box in ((16000, ey - 120, ez - 0, 8000), (ey + 120, 18000, ez - 0, 8000), (ey - 120, ey + 120, ez + 260, 8000)):
    p.block(W, WALK_EAST - 40, 4000, *box)
p.block(W, WALK_EAST - 40, 4000, ey - 220, ey + 220, ez - 100, ez)
FLOORS['Exit'] = [(3460, 4000, ey - 120, ey + 120, ez)]
for i, (y, z0, z1) in enumerate(((16100, 60, 900), (16400, 300, 960), (16700, 20, 700), (17330, 20, 820), (17620, 200, 960), (17850, 20, 600))):
    p.block(W, WALK_EAST - 62 - 5 * (i % 3), WALK_EAST - 30, y - 60, y + 60, ez + z0, ez + z1, False)
for y in (ey - 146, ey + 146):
    p.block(f'{W}/Frame', WALK_EAST - 74, WALK_EAST - 20, y - 26, y + 26, ez, ez + 330, False)
p.block(f'{W}/Frame', WALK_EAST - 80, WALK_EAST - 20, ey - 180, ey + 180, ez + 262, ez + 320, False)
for x in (3560, 3760):
    for y in (ey - 116, ey + 116):
        p.block(W, x - 20, x + 20, y - 8, y + 8, ez, ez + 260, False)
    p.block(W, x - 20, x + 20, ey - 120, ey + 120, ez + 240, ez + 264, False)
p.add('Sill', 'SM_Bar', 4010, ey, ez + 0.2, scale=(0.38, 2.38, 0.012))        # over the line where the floor of `dawn` begins
door = p.door('Builders_Door', EXIT[0] - 30, ey, ez, 0, areas=['builders', 'dawn'], stays=True)
door.get_editor_property('moving_mesh').set_material(0, place_lib.lib.load_asset(f'{place_lib.KIT}/M_Metal'))

# Small lamps on the walls, floor by floor, where nothing moves and nobody walks. Without them the grey says nothing about how high it goes on, and how far down
marks = random.Random('lamps on the walls')
for side, plane, out, yaw in (('west', WEST, 1, 0), ('east', EAST, -1, 180)):
    for z in (-9200, -6900, -4700, -2700, 10300, 11900, 13600):
        start = marks.uniform(-5200, -4000)
        for i in range(20):
            if marks.random() < 0.7:
                p.add('Light/Marks', 'SM_LightStrip', plane + out * 88, start + 1300 * i, z, yaw=yaw, scale=(1, marks.choice((0.10, 0.10, 0.18)), 0.45))

# --- What is still being built, only to look at -----------------------------------------------------------------------------------------

for i, (x, y, z, n) in enumerate(((620, 12600, 3600, 7), (760, 13500, 3000, 5), (2500, 11300, 1000, 5), (3000, 12500, 1400, 6), (700, 16900, 5000, 7), (1500, 17500, 2500, 9), (2900, 18200, 3500, 8),
                                  (900, -5200, 1500, 8), (3150, 6900, 2000, 3), (480, 2600, 3400, 4), (520, 1900, 2600, 6))):
    frames(x, y, z, n, 0)
for i, (x, y, z) in enumerate(((1500, 11900, 5200), (900, 12600, 7700), (700, 13650, 8300), (1900, 15700, 8600), (1300, 17300, 4700), (2000, 1000, 6400), (2700, 2300, 7300), (2300, -1500, 5000))):
    p.add('Hanging', 'SM_Builders_Block', x, y, z, yaw=(12, -8, 90, 4, 97, 80, 3, -10)[i], scale=(1.0, 1.0, 1.0))      # on their way
    up = z + 2600 + 200 * (i % 3)
    truss(y, up)
    for sx, sy in ((-150, -240), (150, -240), (150, 240), (-150, 240)):
        rope((x + sx, y + sy, z - 20), (x, y, up + 6), 0.8, 'Hanging/Ropes')
for i, (x, y, z, scale) in enumerate(((1200, 20500, 9000, 0.35), (2700, 19200, 11000, 0.3), (2500, -3500, 9500, 0.25))):
    p.add('Hanging', 'SM_Drape_A', x, y, z, yaw=70 * i, scale=(scale, scale, scale))
for y0, y1, z, x in ((-5400, 17500, 3700, 3490), (-5400, 9000, 7400, 300), (4000, 17000, 4600, 300), (-5000, 7000, 1850, 3490)):            # lines along the walls
    n = round((y1 - y0) / 1450)
    for k, (dz, thick) in enumerate(((0, 1.6), (14, 1.0), (-17, 1.0))):
        for i in range(n):
            p.add('Walls/Lines', 'SM_Cable', x, y0 + (y1 - y0) * i / n, z + dz, yaw=90, scale=((y1 - y0) / n / 1000, thick, thick))

OFF = 135                                                # from the walls to the shoes of the machines
ARMS = ((WEST + OFF, 4750, HIGH + 1100, 0, (0, 1400, 0), 0.0), (EAST - OFF, -2300, 1050, 180, (0, 1300, 0), 0.35), (EAST - OFF, 6700, 3900, 180, (0, 1700, 0), 0.6),
        (1700, END_Y + OFF, 1950, 90, (1100, 0, 0), 0.2), (EAST - OFF, 14500, 8000, 180, (0, 1200, 0), 0.8))
# What they have done so far
fresh('east', -2700, 60, ((0, 4), (0, 4), (0, 3), (0, 1)), 'ihif')
fresh('east', 1230, 60, ((0, 3), (0, 3), (0, 1)), '-hi')           # behind the slit of `seam`: the first bright thing of this place that anybody sees
p.block(CLIP, EAST - 116, EAST - 50, 1230, 3030, 20, 800)
fresh('east', 6100, 2300, ((0, 5), (0, 4), (1, 2)), 'ihf')
fresh('east', 13900, 7100, ((0, 3), (0, 3), (0, 2), (1, 1)), 'ihif')
fresh('west', 4400, HIGH + 450, ((0, 4), (0, 4), (0, 2)), 'iif')
fresh('west', 13350, GOAL + 330, ((0, 4), (1, 3), (1, 2), (2, 1)), 'ihfi')      # what one sees over the seats
fresh('end', 1000, 1000, ((0, 4), (0, 3), (1, 1)), 'ihf')
fresh('end', 700, 3300, ((0, 4), (0, 4), (0, 3), (1, 1)), 'fihi')          # what one sees from the yard, at the end of everything
for i, (x, y, z, yaw, travel, shift) in enumerate(ARMS):
    arm = p.mover(f'Builders_Arm_{i}', 'SM_Builders_Arm', x, y, z, travel, 110, yaw, sounds=None, cycle_pause=7.0, cycle_shift=shift, cycle_ramp=2.0, loop_sound='Crank_Loop', loop_volume=0.7,
                  start_sound='None', stop_sound='Bolt_Stop', sound_radius=4000.0)            # only the two that work close to the way can be heard there
    c, s = rp.direction(yaw)
    p.attach(p.single(f'Builders_Sparks_{i}', 'SM_Sparks', x + 612 * c, y + 612 * s, z - 86, yaw + 180, folder='Effects'), arm)
    p.attach(weld(f'Arm_{i}', x + 610 * c, y + 610 * s, z - 96, (240, 240, 280, 420, 260)[i], 0.37 * i), arm)
    p.attach(p.single(f'Builders_Held_{i}', 'SM_Builders_Block', x + 628 * c, y + 628 * s, z - 150, yaw + 180, -90, scale=(0.55, 0.55, 0.6)), arm)          # the next block
    for up in (-52, 52):                                # what it runs on
        along = 0 if travel[0] else 1
        a, b = (x, y)[along] - 160, (x, y)[along] + travel[along] + 160
        d0, d1 = sorted(((y, x)[along] - OFF * (s if not along else c), (y, x)[along] + 2 * (s if not along else c)))
        if along:
            p.block('Rails/Machines', d0, d1, a, b, z + up - 9, z + up + 9, False)
        else:
            p.block('Rails/Machines', a, b, d0, d1, z + up - 9, z + up + 9, False)

# Far down the crack a tower grows out of the mist, with the machines that build it
FAR, SMALL = (1900.0, 20800.0, 500.0), 0.055


def far_tower():
    order, u = [], r.uniform
    posts = [(29000 * SMALL * math.cos(math.radians(t)), 29000 * SMALL * math.sin(math.radians(t)), -30000 * SMALL) for t in (38, 130, 222, 310)]
    size = lambda x, y, z, sx, sy, sz: unreal.Transform(location=[x * SMALL, y * SMALL, z * SMALL], rotation=unreal.Rotator(), scale=[sx * SMALL / 8000, sy * SMALL / 8000, sz * SMALL / 5000])
    for i in range(12):
        up, wide, deep = i * 10000, u(7000, 12500), u(7000, 11500)
        order += [size(*at, up, u(2200, 4200), 2600, 10050) for at in ((-wide, -deep), (wide, -deep), (wide, deep), (-wide, deep), (u(-3000, 3000), u(-3000, 3000)))]
        order += [size(u(-6000, 6000), u(-6000, 6000), up + 50, *r.choice(((9500, 7000, 7600), (15000, 2000, 9000), (2200, 13500, 9300))))]
        order += [size(u(-6500, 6500), u(-5000, 5000), up + 10000, u(16000, 33000), u(16000, 28000), u(1500, 3400))]
    b = p.spawn(unreal.StratumBuilder, 'Builders_Far_Tower', f'{p.tag}/Far', *FAR)
    p.put(b, block_mesh=p.mesh('SM_Far_Brick'), climber_mesh=p.mesh('SM_Far_Climber'), arm_mesh=p.mesh('SM_Far_Arm'), lamp_mesh=p.mesh('SM_LightStrip_Warm'),
          lamp=unreal.Transform(location=[-6700 * 1.2, 300, 12700 * 1.2], rotation=unreal.Rotator(), scale=[40, 5, 40]), blocks=order, posts=[unreal.Vector(*q) for q in posts],
          cycle=44.0, placed_at_start=26, clearance=9000 * SMALL, rest_reach=23000 * SMALL, machine_scale=1.2 * SMALL)
    for x, y, _ in posts:
        p.block('Far/Posts', FAR[0] + x - 55, FAR[0] + x + 55, FAR[1] + y - 55, FAR[1] + y + 55, Z0, 9800, False)
    p.block('Far/Posts', FAR[0] - 700, FAR[0] + 700, FAR[1] - 650, FAR[1] + 650, Z0, FAR[2] - 5, False)


far_tower()

# --- Light ----------------------------------------------------------------------------------------------------------------------------------

p.wall_lamp('Notch', 300, 430, 320, -90, 12, 1300, 160, trail=True, reach=900)
p.wall_lamp('Gallery', 200, -2140, 205, 0, 14, 1100, 90, trail=True, reach=900)
p.wall_lamp('Station_A', 348, -4000, 412, 0, 16, 1800, 200, gap=14, trail=True, reach=1000)
# White where something is being set and where one has to go, warm where one has been, and nothing between them
truss(5150, 7300)                                       # what the work lamps hang from
truss(13350, 8500)
truss(16500, 8900)
work_lamp('Window', 2880, -2600, 1500, (3560, -1650, 560), 1500, 4000, 50, GIRDER + 180)
work_lamp('Hole', 2700, 5400, 1150, (3230, 5960, 60), 700, 3400, 40, GIRDER + 180)
work_lamp('Cells', 1650, 5150, 6700, (240, 5700, 6150), 1500, 3900, 50, 7310)
work_lamp('Crossing', 1905, CROSS_Y - 40, 7050, (2900, CROSS_Y + 40, 5500), 1300, 4000, 50, CEIL + 10)
work_lamp('Stairs', 1950, 13350, 7900, (2150, ROW_Y + 100, SITE), 1700, 4200, 32, 8510)           # over the look-out, on the row, and past the controls
work_lamp('Exit_Wall', 2350, 16500, 8250, (3450, 16850, 7250), 1100, 4300, 48, 8910)
work_lamp('End', 1900, END_Y + 1500, 5200, (1800, END_Y, 4000), 0, 4200, 55, 6000)
truss(END_Y + 1500, 6000)
work_lamp('Yard', 1700, 9330, YARD + 300, (2330, 9560, YARD + 120), 110, 2200, 46, floor=YARD, dust=0.5)
work_lamp('Ledge', 2700, 1400, 1050, (3490, 2050, 330), 520, 3000, 50, GIRDER + 180)
p.wall_lamp('Ledge_Wall', 3440, 3420, L1 + 230, 180, length=100, light=False, trail=True, reach=1000)
p.wall_lamp('Lift_Low', 3385, 8800, L1 + 250, 180, 18, 1600, 160, trail=True, reach=1200)
stand(3400, 8800, L1, 180, 220, 320)
p.post_lamp('Yard_2', 1642, 7540, YARD, 0, 22, 1600, 280, trail=True, reach=1200)
p.post_lamp('Dock', 1120, 3570, HIGH, 135, 24, 1800, 260, trail=True, reach=1200)
strip('Row', 480, 7211, HIGH + L3_STEP + 301, 90, 14, 1500)               # below the first beam of the first empty cell
p.post_lamp('Crossing_W', 850, 9990, HIGH + L3_STEP, -45, 24, 1900, 260, trail=True, reach=1400)
p.post_lamp('Crossing_E', 2960, 9330, HIGH, 135, 24, 1900, 260, trail=True, reach=1400)
p.post_lamp('Landing_1', 3440, 12080, HIGH + 500, 180, 22, 1700, 260, trail=True, reach=1200)
p.post_lamp('Landing_2', 2560, 14945, SITE, 0, 22, 1700, 260, trail=True, reach=1200)
p.post_lamp('Goal', 850, 14950, GOAL, 45, 9.9, 1700, 260, color=COLD)
strip('Lookout', STAND[0], 13444, LOOK + 324, 90, 14, 1300, long=250)
p.post_lamp('West_2', 310, 16340, UPPER, -45, 20, 1700, 260, trail=True, reach=1200)
p.wall_lamp('', WALK_EAST - 62, ey - 206, ez + 170, 180, length=110, slope=90, color=COLD)                  # beside the door, not in one's face
p.wall_lamp('', WALK_EAST - 62, ey + 206, ez + 170, 180, length=110, slope=90, color=COLD)
for x, y, z, yaw in ((3440, 4300, 3100, 180), (330, 11200, 3300, 0), (330, 12900, 6900, 0), (3440, 10900, 2400, 180), (330, 6200, 7900, 0)):       # further away, without a light of their own
    p.wall_lamp('', x, y, z, yaw, length=300, gap=20, color=COLD)

# The stock: hundreds of finished blocks in rows on the floor of the crack, far below everything that one can fall to, in the light of long rows of lamps. No real light reaches
# them, their material carries it (STOCK in the kit). In front of them everything that moves is black
FLOOR_Z = -2600.0
for y in range(int(Y0) + 1000, int(Y1), 2000):
    p.block('Stock/Floor', WEST - 100, EAST + 100, y - 1000, y + 1000, FLOOR_Z - 100, FLOOR_Z, False)
for x, dim in ((470, True), (920, False), (2860, False), (3310, True)):
    for i in range(46):
        y = -5250 + 640 * i
        n = r.choice((1, 2, 2, 3, 3, 4, 4, 5)) if r.random() > 0.07 else 0
        for k in range(n):
            p.add('Stock/Dim' if dim else 'Stock/Blocks', 'SM_Block', x + r.uniform(-6, 6), y + r.uniform(-8, 8), FLOOR_Z + 62 + 114 * k, yaw=r.uniform(-1.2, 1.2), scale=(4, 6, 1), collide=False)
for x in (1290, 2510):                                  # their lamps
    for i in range(30):
        y = -5000 + 950 * i
        if not (PIER[2] < y < PIER[3] and x > 1600):
            p.add('Light/Stock', 'SM_LightStrip', x, y, FLOOR_Z + 980, yaw=0, scale=(2.2, 1.35, 0.8))
    p.block('Stock/Rails', x - 9, x + 9, -5500, 23500, FLOOR_Z + 1000, FLOOR_Z + 1018, False)

# Two more layers behind the yard, where the crack was closed before: gantries with small lights that move, dark in front of the lit end
for k, (y, x0, x1, high) in enumerate(((1400, 1150, 3150, 3300), (-2600, 900, 2700, 4300))):
    for x in (x0, x1):
        for i in range(2):
            p.add('Far/Masts', 'SM_Works_Lattice', x, y, GIRDER + 500 + high / 2 * i, scale=(1, 1, high / 2000))
    truss(y, GIRDER + 500 + high, x0 - 300, x1 + 300)
    if k == 0:
        for i, (x, up) in enumerate(((1500, 2350), (2750, 1650))):
            p.add('Hanging', 'SM_Builders_Block', x, y - 20, GIRDER + 500 + up, yaw=86 + 7 * i)
            for dx in (-230, 230):
                rope((x + dx, y - 20, GIRDER + 480 + up), (x + dx * 0.3, y - 20, GIRDER + 510 + high), 0.8, 'Hanging/Ropes')
    else:
        frames(x1 + 420, y, GIRDER + 500, 9)
        frames(x0 - 420, y, GIRDER + 500, 6)
Z = GIRDER + 500
for name, x, y, z, travel, speed, phase in (('Trolley', 1300, 1400, Z + 3180, (1700, 0, 0), 90, 0.0), ('Hoist', 1800, -2600, Z + 300, (0, 0, 3500), 130, 9.0), ('Runner', 900, -2600, Z + 4180, (1700, 0, 0), 110, 4.0)):
    d = p.drifter(f'Builders_Far_{name}', 'SM_Builders_Cage' if name == 'Hoist' else 'SM_Builders_Lamp', x, y, z, 0, travel=travel, speed=speed, phase=phase, scale=(1.0,) * 3 if name == 'Hoist' else (3.0,) * 3)
    if d:
        up = 300 if name == 'Hoist' else -80
        p.attach(p.single(f'Builders_Far_{name}_Lamp', 'SM_LightStrip_Warm', x, y + (0 if name == 'Hoist' else 60), z + up, 90, scale=(2.6, 0.8, 2.2)), d, 'mesh')
for i, (x, y, z, radius) in enumerate(((2300, -2560, Z + 4150, 420), (1150, 1360, Z + 1900, 330), (2500, 19700, 5200, 700), (1350, 20100, 7300, 700))):
    weld(f'Far_{i}', x, y, z, radius, 1.7 + 0.61 * i)
for side, y, z in (('west', 3300, 1050), ('west', 5300, 1050), ('west', 7300, 1050), ('east', 1500, 980), ('east', 3500, 980), ('west', 10400, 5200), ('west', 12200, 5900), ('east', 9200, 1500)):       # cables
    p.add('Walls/Garlands', 'SM_Garland_A' if y % 4000 > 1500 else 'SM_Garland_B', WEST + 70 if side == 'west' else EAST - 40, y if side == 'west' else y + 2000, z, yaw=0 if side == 'west' else 180)

AIR = (0.115, 0.112, 0.104)                             # bright dust, thickest far down where the work lamps stand, so that what moves stands dark in front of it
for label, x, y, z, rx, ry, rz, k in (('End', 1900, 24500, 3500, 3000, 3600, 9500, 2.4), ('Far', 1900, 19500, 3500, 2600, 2300, 7000, 1.1), ('Middle', 1900, 17500, 1500, 2400, 2600, 4200, 0.8),
                                      ('Deep_1', 1900, 1500, -2700, 2300, 7000, 1200, 1.1), ('Deep_2', 1900, 13500, -2400, 2300, 6000, 3000, 2.2), ('Behind', 2100, -5300, 2600, 1900, 500, 2900, 2.0),
                                      ('Above', 1900, 4500, 11500, 2200, 8000, 2200, 0.5), ('Between', 1900, -700, 4600, 1800, 1300, 2600, 0.5), ('Front', 3500, -2700, -700, 1100, 2600, 2500, 1.6), ('Site', 1700, 16300, 5000, 1700, 1300, 1700, 2.2)):
    p.haze(label, x, y, z, rx, ry, rz, [v * k for v in AIR], top=-0.8, noise=0.5, size=6.0)

# --- Sound --------------------------------------------------------------------------------------------------------------------------------------

for label, name, x, y, z, volume, radius in (('Wind_1', 'Wind_Open_Loop', 1900, -2500, 900, 0.5, 6000), ('Wind_2', 'Wind_Open_Loop', 1900, 5500, 4500, 0.55, 7000), ('Wind_3', 'Wind_Strong_Loop', 1900, 14500, 6500, 0.4, 6500),
                                             ('Works_1', 'Works_Loop', 3200, 7900, 3500, 0.7, 4200), ('Works_2', 'Works_Loop', 700, 7600, HIGH + 700, 0.45, 2800), ('Deep', 'Rumble_Loop', 1900, 3000, -4000, 0.7, 11000),
                                             ('Pound', 'Pound_Loop', 1900, 19000, 5000, 0.6, 12000), ('Creak', 'Chains_Loop', 1900, CROSS_Y, HIGH + 700, 0.4, 2600),
                                             ('Weld_1', 'Weld_Loop', EAST - OFF, -1650, 1050, 0.35, 7000), ('Weld_2', 'Weld_Loop', EAST - OFF, 7550, 3900, 0.35, 7000)):
    p.sound(p.name_of(label), name, x, y, z, volume, radius)

# --- Traces of somebody ------------------------------------------------------------------------------------------------------------------------------

# A swing below the empty cells, at a gap in the railing, with the whole crack below and in front of it
p.single('Builders_Swing', 'SM_Builders_Swing', 669, SWING_Y, HIGH + L3_STEP + 306, r.uniform(-3, 3), folder='Things')

# --- Zones ------------------------------------------------------------------------------------------------------------------------------------------------

p.here(-40, 4300, Y0, 18500, Z0, Z1)
# White dust in white light, warmer than the blue haze of `dawn` and the opposite of the black rooms of `seam`: what stands in front of it is black, what is new is white
PALE = dict(fog_color=(0.52, 0.505, 0.47), fog_glow=(0.10, 0.097, 0.09), fog_start_distance=1200.0, ambient_intensity=0.14, ambient_color=(255, 250, 238), sun_color=(255, 248, 235), exposure=1.95)          # the one pale place has to stay pale, also since the whole game is darker
p.mood('Rift', 0, 4000, Y0, Y1, Z0, Z1, fog_density=0.05, **PALE)          # close to the eyes there is none, after 100 m it is a quarter of what one sees
p.mood('Gallery', 0, 600, GEND, NY1, -100, NH, blend=2.0, priority=1, fog_density=0.03, **{**PALE, 'ambient_intensity': 0.03})          # so dark that the windows are bright
A, B_ = (1300, -3950, 0), (2700, 600, 0)
p.fall_zone('Fall_Rift_A', 0, 4000, -5600, -400, -3000, 1500, A, 0)
p.fall_zone('Fall_Rift_B', 0, 4000, -400, JUMP[0] - 400, -3000, 1500, B_, 45)
p.fall_zone('Fall_Rift_Jump', 0, 4000, JUMP[0] - 400, 3500, -3000, 1500, (3290, 2650, 0), 90)
p.fall_zone('Fall_Rift_Step', 0, 4000, 3500, 6900, -3000, 1500, (3290, 5100, L1), 90)
p.fall_zone('Fall_Rift_Lift', 0, 4000, 6900, 12000, -3000, 1500, (3290, 8300, L1), 90)
p.fall_zone('Fall_Rift_Yard', 0, 4000, 3000, 11800, 1500, 3400, (2150, 8450, YARD), -120)
p.fall_zone('Fall_Rift_West', 0, 1183, 3000, 6100, 3400, HIGH + 30, (480, 4900, HIGH), 90)
p.fall_zone('Fall_Rift_Cells', 0, 1183, 6100, 9100, 3400, HIGH + 60, (480, 6700, HIGH + L3_STEP), 90)
p.fall_zone('Fall_Rift_Cross', 0, 4000, 9100, 10500, 3400, HIGH + 60, (560, CROSS_Y, HIGH + L3_STEP), 0)
p.fall_zone('Fall_Rift_East', 0, 4000, 10500, 12000, 3400, HIGH + 480, (3290, 10650, HIGH), 90)
p.fall_zone('Fall_Rift_Landing_1', 0, 4000, 12000, 14000, 3400, 5420, (3300, 12500, HIGH + 500), 150)
p.fall_zone('Fall_Rift_Lookout', 0, 4000, 12000, 14000, 5420, 8000, (2700, 13035, LOOK), 180)
p.fall_zone('Fall_Rift_Site', 900, 4000, 14000, 15700, 3400, UPPER, (2850, 14450, SITE), 163)               # who falls short of the other side is brought back to this one, or a jump would be enough
p.fall_zone('Fall_Rift_West_2', 0, 900, 14000, 15700, 3400, UPPER - 20, (475, 14750, GOAL), 90)
p.fall_zone('Fall_Rift_Top', 0, 4000, 15700, 18000, 3400, 6980, (600, 16050, UPPER), 0)

found, STATES = rift_check()
p.problems += found
found, SITE_STATES, SITE_WAYS = site_check()
p.problems += found

# --- Route and views ------------------------------------------------------------------------------------------------------------------------------------------

go = p.go
go('walk', 200, 0, 0)
go('shot', '01_Notch', 12, 6)
go('walk', 530, -280, 0)
go('shot', '02_TheCrack', 74, 2)
go('walk', 300, -330, 0)
go('walk', 300, -1750, 0)
go('shot', '03_Window', 0, -4)
go('walk', 300, -3420, 0)
go('walk', 620, -4000, 0)
go('expect', 'Sphere_Rift')
go('shot', '04_Station', 8, 4)
go('walk', 1700, STOP_A, 0)
go('carrier', 'Builders_Ride', RIDE_X, STOP_A, 0)          # in the test it starts on its own, the first block leaves empty, and the next one is taken
go('walk', RIDE_X, STOP_A)
go('sleep', 14)
go('shot', '05_ItComes', 100, 5)
go('carrier', 'Builders_Ride', RIDE_X, STOP_B, 0)
go('shot', '06_GapCloses', 118, 0)
go('carrier', 'Builders_Ride', RIDE_X, STOP_B, 0)
go('walk', 2420, STOP_B, 0)
go('walk', 2800, 700, 0)
go('wait', 'Builders_Great', 1)
go('shot', '07_Closed', 188, 3)
go('walk', 3270, 1050, 0)
go('walk', 3300, JUMP[0] - 300, 0)
go('jump', 3300, JUMP[0] - 32, 3300, JUMP[1] + 90, L1)
go('walk', 3300, 4200, L1)
go('walk', 3300, 5200, L1)
go('shot', '08_MissingBlock', 110, -10)
go('wait', 'Builders_Step', 1)
go('walk', 3300, 6600, L1)
go('walk', 3290, LIFT[1], L1)
go('walk', LIFT[0], LIFT[1], L1)
go('walk', LIFT[0], LIFT[1] + 165, L1)
go('use', 'Button_Builders_Lift')
go('ride', 'Builders_Lift', 0.6, '09_UpThePier', -100, -12)
go('wait', 'Builders_Lift', 1)
go('walk', LIFT[0], LIFT[1], YARD)
go('walk', 2480, LIFT[1], YARD)
go('walk', 1980, 8800, YARD)
go('expect', 'Sphere_Yard_2')
go('shot', '10_Yard', -99, 7)
go('walk', 1800, DIAGONAL[0][1], YARD)
go('walk', DIAGONAL[0][0], DIAGONAL[0][1], YARD)
go('walk', DIAGONAL[0][0], DIAGONAL[0][1] + 165, YARD)
go('use', 'Button_Builders_Diagonal')
go('ride', 'Builders_Diagonal', 0.55, '11_OverEverything', 57, -25)
go('wait', 'Builders_Diagonal', 1)
go('walk', DIAGONAL[1][0], DIAGONAL[1][1], HIGH)
go('walk', 900, 4000, HIGH)
go('walk', 480, 4400, HIGH)
go('shot', '12_WestLedge', 82, 3)
go('walk', 470, L3_JUMP[0] - 200, HIGH)
go('jump', 470, L3_JUMP[0] - 32, 470, L3_JUMP[1] + 90, HIGH + L3_STEP)
go('walk', 480, 9300, HIGH + L3_STEP)
go('walk', 560, CROSS_Y, HIGH + L3_STEP)
go('shot', '13_Crossing', 4, 4)
go('jump', 868, CROSS_Y, HANGING[0][0] - 210, CROSS_Y, HANGING[0][1])
go('jump', HANGING[0][0] + 268, CROSS_Y, HANGING[1][0] - 210, CROSS_Y, HANGING[1][1])
go('jump', HANGING[1][0] + 268, CROSS_Y, E3 + 90, CROSS_Y, HIGH)
go('walk', 3200, 9900, HIGH)
go('shot', '14_LookingBack', 215, -14)
go('walk', 3290, 10700, HIGH)
go('walk', 3330, STAIRS[0][1] - 60, HIGH)
go('walk', 3330, STAIRS[0][1] + 900, HIGH + 500)
go('walk', 3000, 12500, HIGH + 500)
go('shot', '15_FarTower', 100, 2)
go('walk', 2700, STAIRS[1][1] - 60, HIGH + 500)
go('walk', 2700, STAIRS[1][1] + 900, SITE)
go('expect', 'Sphere_Site')
go('walk', 2720, ROW_Y, SITE)
go('shot', '16a_TheGap', 176, -2)
go('fall', ROW_X - 110, ROW_Y, more=' Fall_Rift_Site')
go('walk', 2900, 14250, SITE)
go('walk', LOOK_X, 14060, SITE)
go('walk', LOOK_X, 13130, LOOK)
go('walk', STAND[0], 13040, LOOK)
go('walk', *STAND, LOOK)
go('shot', '16b_TheCrane', 90, -14)
CONTROL = {-1: 'Button_Site_Back', 0: 'Button_Site_Hook', 1: 'Button_Site_On'}
now = SITE_START


def build(on):
    """The automatic player sets the stone on this stop. `on`: 1 to 5"""
    global now
    while now[2] != on:
        way = 1 if on > now[2] else -1
        go('use', CONTROL[way])
        go('sleep', 0.8)
        now = crane_does(now, way)
    seconds = crane_works(now)
    go('use', CONTROL[0])
    now = crane_does(now, 0)
    return seconds + 1.5


SITE_SLEEP = [build(3)]
go('sleep', 3.5)
go('shot', '16c_FirstStone', 92, -17)
go('sleep', SITE_SLEEP[0] - 3.5)
SITE_SLEEP.append(build(5))
go('sleep', SITE_SLEEP[-1])
SITE_SLEEP.append(build(1))
go('sleep', SITE_SLEEP[-1])
go('shot', '16d_Built', 92, -19)
if not any(now[0][1:] == way for way in SITE_WAYS):
    p.problems.append('the route builds something else')
go('walk', STAND[0], 13040, LOOK)
go('walk', LOOK_X, 13130, LOOK)
go('walk', LOOK_X, 14060, SITE)
go('walk', 2900, 14250, SITE)
go('walk', 2720, ROW_Y, SITE)
row = lambda u: ROW_X - u                # along the row
S1, S3, S5 = kit.SEATS[0], kit.SEATS[2], kit.SEATS[4]
go('walk', row(S1[0] + 90), ROW_Y, SITE + S1[1])         # only a step of 40 cm. A running jump would go past the stone
go('jump', row(S1[0] + 168), ROW_Y, row(S3[0] + 90), ROW_Y, SITE + S3[1])
go('shot', '16e_OnMyStones', 176, 6)
go('jump', row(S3[0] + 168), ROW_Y, row(S5[0] + 90), ROW_Y, SITE + S5[1])
go('jump', row(S5[0] + 168), ROW_Y, row(kit.ROW + 90), ROW_Y, GOAL)
go('walk', 1050, ROW_Y, GOAL)
go('walk', 600, 14760, GOAL)
go('walk', STAIRS[2][0], STAIRS[2][1] - 60, GOAL)
go('walk', STAIRS[2][0], STAIRS[2][1] + 900, UPPER)
go('walk', 700, 16050, UPPER)
go('walk', 1250, 16000, UPPER)
go('wait', 'Builders_House', 0.55)
go('shot', '16f_HouseComes', -63, 12)
go('wait', 'Builders_House', 1)
go('shot', '16g_HouseStands', -63, -8)
go('walk', 600, 16050, UPPER)
go('shot', '17_BackAcross', 6, 2)
go('jump', GAP_2[0] - 32, 16050, GAP_2[1] + 90, 16050, UPPER)
go('walk', 3200, 16050, UPPER)
go('walk', 3200, 16160, UPPER)
go('walk', 3200, 16860, EXIT[2])
go('walk', 3200, 17000, EXIT[2])
go('shot', '18_Door', 0, 4)
go('walk', 3700, 17000, EXIT[2])
go('wait', 'Builders_Door', 1)
go('walk', EXIT[0] - 20, EXIT[1], EXIT[2])

p.bench('500_RiftNotch', 530, -280, 165, 74, 2)
p.bench('501_RiftStation', 1300, -3950, 165, 30, 6)
p.bench('502_RiftStationB', 2800, 700, 165, 115, 5)
p.bench('503_RiftYard', 1980, 8800, YARD + 165, -108, 6)
p.bench('504_RiftDock', 900, 4000, HIGH + 165, 60, -12)
p.bench('505_RiftStairs', 3000, 12500, HIGH + 665, 100, 2)
p.bench('506_RiftGap', 2720, ROW_Y, SITE + 165, 176, -2)
p.bench('507_RiftLookout', *STAND, LOOK + 165, 90, -14)
p.bench('508_RiftHouse', 1250, 16000, UPPER + 165, -63, -8)
RESULT = {**p.finish(), 'states': STATES, 'site_states': SITE_STATES, 'site_ways': SITE_WAYS}
kit.paint(p, PAINT)
