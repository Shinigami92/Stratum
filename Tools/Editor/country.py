"""What stands far away in strata 3 to 6, once for all places that see it. Plain data, also read outside the editor: python Tools/Editor/country.py prints a table.

Every place used to have its own far towers, so what one saw from a roof was not there any more in the next view. Now each large thing has one true place in the map, and every view takes
it from here: `dawn` to `chain` (Horizon_*), the window of `rise` that looks back (Past_*), the bridge of the first train (Line_B_Land_*). Three or four things look like nothing else out
there, so a player can tell by two of them where they are.

Meters of the map. A row is (kind, x, y, z, yaw, pitch, roll, (sx, sy, sz)), `kind` a mesh of build_kit_far.py without its look, see LOOKS in build_kit_deep.py.
Rows of a place that others see too are written by its script with save(), into country_rows.json, and read with load().
"""
import json
import math
import os
import random

FOOT, NEXT = -677.0, 1153.0             # deeper nothing can be seen through the mist, and the underside of the next layer
WALL_X = 10850.0                        # the great wall. Behind it is the room of the planet, `blinds` and `rise` are built into it
ROWS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'country_rows.json')

# What can be recognized. `at`: x and y, `w`: 1 is about 240 m wide
LANDMARKS = {
    'gate': dict(at=(10430, -230), w=0.24, looks='two thin towers, tied together four times, one looks through between them'),
    'collar': dict(at=(10300, -1120), w=0.50, looks='a thick one with two collars'),
    'lamps': dict(at=(8364.5, -85.5), w=0.95, looks='a line of cold lamps from top to bottom. The left one of the two black masses beside the bridge, space_dark() in build_kit_line.py'),
    'lit': dict(at=(9084.5, 251.5), w=0.33, looks='people live in it: warm windows. The first train passes between its two shafts'),
    'grows': dict(at=(7444, -1948), w=1.0, looks='machines build it, Horizon_Tower of place_dawn.py'),
    'hangs': dict(at=(7554, -638), w=0.6, looks='machines build it from above, Horizon_Tower_Down'),
    'wall': dict(at=(WALL_X, -678), w=0, looks='no end up, down or to the sides. A lit window 400 m above `chain`'),
    'shaft': dict(at=(0, 0), w=0, looks='where everything began, 10 km along -X, with one cold light'),
}
LAMP_LINE = [-640 + 34 * i for i in range(52) if i % 11 != 7]         # heights of the lamps on `lamps`, a few are out
LAMP_OUT = 154.0                        # and how far they are from its middle
WINDOW = (10821.0, -639.0, 116.0, 17.0, 11.0)        # the gate of `rise` in the wall: middle, width, height


# The wall that machines build beside the bridge of the first train, against the tower `lit`. One passes it in the train, and sees it again from the window of `fans`.
# (x, y, z) of the middle of its foot, in courses along Y. Up to its old height it is a thing of the past, the rest is still being built
GROWING = (9114.0, -58.0, -636.0)
BRICK = (40.0, 20.0, 25.0)
BRIDGE = ((8534.5, 244.5, -449.0), (9255.0, 244.5, -449.0))          # of the first train, SM_Line_Deck_* close to it


def courses():
    """(new, old): blocks (along the wall, out of it, height, their three sizes) from GROWING on. New ones in the order in which they are placed."""
    d, new, old = random.Random('wall that grows'), [], []
    for row in range(9):
        half = 3.5 - max(0, row - 4) * 0.35                     # it ends in steps, not in a straight line
        line = [((i - 3) * BRICK[0] + (BRICK[0] / 2 if row % 2 else 0) + d.uniform(-1.5, 1.5)) for i in range(7)]
        line = [u for u in line if abs(u) < half * BRICK[0] + 12]
        d.shuffle(line)
        new += [(u, d.uniform(-3, 3), row * BRICK[2], BRICK[0] - d.uniform(0.4, 1.4), BRICK[1] + d.choice((0, 0, 4, 11)), BRICK[2] - 0.2) for u in line]
    for row in range(13):                       # the older courses below. Some blocks are gone, some stand out
        old += [((i - 4) * 40 + (20 if row % 2 else 0) + d.uniform(-2, 2), d.uniform(-5, 4), -25 * (row + 1) - 0.4, 39.4, 20 + d.choice((0, 3, 9, 16)), 24.8) for i in range(9) if d.random() > 0.07]
    return new, old


class Shapes:
    def __init__(self, seed):
        self.dice = random.Random(seed)             # an own one for each, or a change of one would move the others
        self.rows, self.lamps = [], []

    def big(self, kind, x, y, z, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
        self.rows.append((kind, x, y, z, yaw, pitch, roll, tuple(scale) if isinstance(scale, (tuple, list)) else (scale,) * 3))

    def lamp(self, x, y, z, yaw, wide, high, warm=False):
        """A flat one on a wall, `yaw` points out of it."""
        self.lamps.append((x, y, z, yaw, wide, high, warm))

    def trunk(self, x, y, z0, z1, w, kinds='ABC', masses=3):
        """Pieces on top of each other, never quite in line, with what grew on them, as in place_dawn.py."""
        u = self.dice.uniform
        n = max(1, round((z1 - z0) / (400 * w)))
        parts, z = [u(0.85, 1.15) for _ in range(n)], z0
        for part in parts:
            tall, wide = (z1 - z0) * part / sum(parts), w * u(0.86, 1.12)
            self.big(f'Trunk_{self.dice.choice(kinds)}', x + 9 * w * u(-1, 1), y + 9 * w * u(-1, 1), z, 90 * self.dice.randrange(4) + u(-4, 4), scale=(wide, wide, tall / 400))
            z += tall
        for i in range(masses):
            a, m = u(0, math.tau), w * u(0.55, 1.0)
            self.big(f'Mass_{self.dice.choice("AB")}', x + 90 * w * math.cos(a), y + 90 * w * math.sin(a), z0 + (z1 - z0) * (i + self.dice.random()) / masses, u(0, 360), scale=(m, m, m * u(0.8, 1.6)))

    def post(self, x, y, z0, z1, wide):
        """In pieces: the mist is worked out per vertex."""
        n = max(1, round((z1 - z0) / 110))
        for i in range(n):
            w = wide * (1 + 0.06 * (i % 2))
            self.big('Block', x, y, z0 + (z1 - z0) * (i + 0.5) / n, scale=(w, w, (z1 - z0) / n))


def gate():
    s, (x, y), w = Shapes('gate'), LANDMARKS['gate']['at'], LANDMARKS['gate']['w']
    for side in (-1, 1):
        s.trunk(x + 66 * side, y, FOOT, NEXT + 60, w, masses=3)
        s.big('Roots', x + 66 * side, y, NEXT + 10, s.dice.uniform(0, 360), scale=(0.3, 0.3, 0.3))
    for z, thick, turn in ((-190, 30, 3), (70, 46, -2), (395, 36, 4), (770, 52, -3)):
        s.big('Block', x, y, z, turn, scale=(128, 34, thick))
        s.big('Mass_A', x + s.dice.uniform(-20, 20), y, z + thick * 0.4, 90 * s.dice.randrange(4), scale=(0.24, 0.18, 0.16))
        for i in range(5):
            s.lamp(x - 40 + 20 * i, y - 17.6, z - 4, -90, 5.0, 2.4)
    return s


def collar():
    s, (x, y), w = Shapes('collar'), LANDMARKS['collar']['at'], LANDMARKS['collar']['w']
    s.trunk(x, y, FOOT, NEXT + 60, w, masses=3)
    s.big('Roots', x, y, NEXT + 10, 40, scale=(w, w, 0.45))
    for z, r, n, m in ((120, 88, 11, 0.40), (560, 80, 10, 0.34)):
        for i in range(n):
            a = math.tau * (i + s.dice.uniform(-0.15, 0.15)) / n
            s.big(f'Mass_{"AB"[i % 2]}', x + r * math.cos(a), y + r * math.sin(a), z + s.dice.uniform(-14, 14), math.degrees(a) + s.dice.uniform(-15, 15), scale=(m, m, m * s.dice.uniform(0.7, 1.0)))
        for i in range(9):                          # under its edge, all around
            a = math.tau * (i + 0.5) / 9
            s.lamp(x + (r + 48) * math.cos(a), y + (r + 48) * math.sin(a), z - 34, math.degrees(a), 7.0, 2.6)
    return s


def lamps():
    s, (x, y), w = Shapes('lamps'), LANDMARKS['lamps']['at'], LANDMARKS['lamps']['w']
    s.trunk(x, y, FOOT, NEXT + 60, w, masses=2)
    s.big('Roots', x, y, NEXT + 10, 10, scale=(w, w, 0.5))
    for yaw in (-60, 90):                           # towards `stacks` and `rise`, and towards the train
        c, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        s.post(x + (LAMP_OUT - 5) * c, y + (LAMP_OUT - 5) * k, FOOT, NEXT + 40, 7)
        for z in LAMP_LINE:
            s.lamp(x + LAMP_OUT * c, y + LAMP_OUT * k, z, yaw, 5.5, 11.0)
    return s


def lit():
    """Close to the train it is SM_Line_Tower. This one is for everybody who sees it from far away."""
    s, (x, y) = Shapes('lit'), LANDMARKS['lit']['at']
    shafts = ((x, y + 125, 39, 25, 0.33), (x, y - 125, 33, 21, 0.28))
    for sx, sy, hx, hy, w in shafts:
        s.trunk(sx, sy, FOOT, NEXT + 60, w, masses=2)
        s.big('Roots', sx, sy, NEXT + 10, 0, scale=(w, w, 0.3))
    for z, thick in ((-330, 24), (-150, 34), (120, 30), (520, 40)):
        s.big('Block', x, y, z, scale=(34, 250, thick))
    (x0, by, bz), (x1, _, _) = BRIDGE
    for i in range(8):                              # where the first train drives through
        s.big('Block', x0 + (x1 - x0) * (i + 0.5) / 8, by, bz - 5, scale=((x1 - x0) / 8, 9, 7))
    for sx, sy, hx, hy, w in shafts:
        r = 126 * w * 1.12 + 9 * w
        for yaw in (0, -90, 90):
            c, k = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for _ in range(9):                      # quarters of a few floors with dark ones between them, most of them low
                z, along = -425 + 620 * s.dice.random() ** 1.7, s.dice.uniform(-0.62, 0.62) * r
                for i in range(s.dice.randrange(2, 5)):
                    for j in range(s.dice.randrange(1, 4)):
                        if s.dice.random() < 0.8:
                            q = along + 9 * i
                            s.lamp(sx + (r + 1) * c - q * k, sy + (r + 1) * k + q * c, z + 11 * j, yaw, 4.6, 3.6, True)
    return s


FLAT = ((90, 0, -90), (-90, 0, 90), (0, -90, 0), (180, 90, 0))        # yaw, pitch, roll of a layer that stands upright, its ragged side towards -X, turned in its own plane


def wall():
    """The great wall in front of the planet: pieces of a layer, upright. Finer around the window of `rise`."""
    s = Shapes('wall')
    size = 300.0
    for i in range(-16, 17):
        for k in range(7):
            y, z = -645 + size * i, FOOT + 90 + size * k
            if abs(i) < 1 and -340 < z - 100 < 340:
                continue
            q = s.dice.uniform(1.02, 1.08) * size / 1000
            out = -1.2 * (i % 2 + 2 * (k % 2)) if abs(i) < 3 else s.dice.uniform(-45, 25)         # they overlap, so no two neighbors may stand in one plane
            s.big(f'Ceiling_{s.dice.choice("AB")}', WALL_X + out, y, z, *s.dice.choice(FLAT), scale=(q, q, s.dice.choice((0.10, 0.14, 0.18))))
    for y, w, z1 in ((-1010, 0.34, NEXT), (-330, 0.28, NEXT), (-1580, 0.6, NEXT), (240, 0.55, NEXT), (-2250, 0.8, 420), (930, 0.8, NEXT), (1900, 0.9, NEXT), (-3300, 1.0, NEXT)):     # what leans on it
        s.trunk(WALL_X - 60 * w, y, FOOT, z1, w, masses=4)
    for i in range(70):                             # small cold lamps show how large it is
        y, z = s.dice.gauss(-678, 900), s.dice.uniform(-300, 700)
        if abs(y + 645) > 190:
            s.lamp(WALL_X - 62, y, z, 180, 6.0, 3.0)
    d = random.Random('floors of the wall')         # alone they are only dots: floors that are awake, and stairs from one to the next, tell how many live in there
    for i in range(30):
        y, z, warm = d.gauss(-678, 760), d.uniform(-330, 620), i % 5 < 3
        if i % 4 == 3:                              # a stairwell: one above the other
            lamps, size = [(0.0, 13.0 * k) for k in range(d.randint(6, 13))], (1.6, 4.0)
        else:                                       # one floor, or two or three with dark windows between
            lamps, size = [(7.5 * k, 11.0 * j) for j in range(d.choice((1, 1, 2, 3))) for k in range(d.randint(4, 10)) if d.random() < 0.72], (3.2, 1.8)
        for u, up in lamps:
            if abs(y + u + 645) > 190:
                s.lamp(WALL_X - 62, y + u, z + up, 180, *size, warm)
    x, y, z, wide, high = WINDOW
    front = x + 4                                   # the hall of `rise` lies in the wall, so here it stands a little further out
    for k in range(6):
        for i in (-1, 0, 1):
            if (i, k) != (0, 2):
                q = s.dice.uniform(1.0, 1.03) * 0.1
                s.big(f'Ceiling_{s.dice.choice("AB")}', front + 4 + s.dice.uniform(-2, 4), -645 + 100 * i, -87 + 100 * k, *s.dice.choice(FLAT), scale=(q, q, s.dice.choice((0.05, 0.08, 0.11))))
    y0, y1, z0, z1 = -697, -593, 61, 165            # the plates that leave it open, in two layers
    for a, b, c, d in ((y0, y - wide / 2, z0, z1), (y + wide / 2, y1, z0, z1), (y - wide / 2 - 0.5, y + wide / 2 + 0.5, z0, z - high / 2), (y - wide / 2 - 0.5, y + wide / 2 + 0.5, z + high / 2, z1)):
        s.big('Block', front + 4, (a + b) / 2, (c + d) / 2, scale=(8, b - a, d - c))
    for a, b, c, d in ((y - 14, y + 14, z - 10, z - 7), (y - 15, y - 11, z - 9, z + 14), (y + 11, y + 15, z - 9, z + 14), (y - 17, y + 17, z + 9, z + 13), (y0 + 8, y - 22, z - 30, z - 18), (y + 20, y1 - 6, z + 18, z + 37), (y - 34, y + 26, z - 46, z - 38), (y - 8, y - 4, z0, z - 10)):
        s.big('Block', front - 1.5, (a + b) / 2, (c + d) / 2, scale=(6, b - a, d - c))
    s.lamp(front - 0.4, y, z, 180, wide, high, True)
    return s


NAMES = {'gate': gate, 'collar': collar, 'lamps': lamps, 'lit': lit, 'wall': wall}


def moving():
    """Lamps that move: (name, where, yaw, way in its own directions in meters, cm/s, scale, warm). The train that the player sent on its way still drives, and something goes up and down on `lamps`."""
    (x0, y, z), (x1, _, _) = BRIDGE
    x, k = LANDMARKS['lamps']['at']
    return (('Train', (x0 + 25, y - 5, z + 2.4), -90, (0, x1 - x0 - 50, 0), 3000, (20, 12.0, 9.0), True),
            ('Lift', (x + 96, k - 122, -500), -60, (0, 0, 780), 1900, (20, 2.2, 15.0), False))


def shapes(*names):
    """All rows and lamps of these landmarks, or of every one that is made here."""
    found = [NAMES[n]() for n in names or NAMES]
    return [r for s in found for r in s.rows], [q for s in found for q in s.lamps]


def save(place, rows):
    """`rows`: name of a list -> rows. The other places keep theirs."""
    data = load_all()
    data[place] = {name: [[round(v, 3) if isinstance(v, float) else v for v in (list(q[:-1]) + [[round(k, 5) for k in q[-1]]] if isinstance(q[-1], (tuple, list)) else q)] for q in part] for name, part in rows.items()}
    with open(ROWS, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join(f'"{p}": {{\n' + ',\n'.join(f' "{n}": [\n  ' + ',\n  '.join(json.dumps(q) for q in part) + ']' for n, part in v.items()) + '}' for p, v in sorted(data.items())) + '}\n')


def load_all():
    if not os.path.exists(ROWS):
        return {}
    with open(ROWS, encoding='utf-8') as f:
        return json.load(f)


def load(place, name):
    return load_all()[place][name]


def bearing(eye, name):
    """Direction in the map (0 is +X, 90 is +Y) and distance from a point in meters."""
    x, y = LANDMARKS[name]['at']
    return math.degrees(math.atan2(y - eye[1], x - eye[0])), math.hypot(x - eye[0], y - eye[1])


if __name__ == '__main__':
    EYES = {'dawn, roof': (9905, -385), 'mist, beacons': (9933, -742), 'mist, end': (10074, -678), 'stacks, roof': (10244, -652), 'chain, house': (10355, -684), 'chain, tower': (10550, -678),
            'rise, window': (10822, -645), 'train, bridge': (8900, 244)}
    print(f'{"":16}' + ''.join(f'{n:>16}' for n in LANDMARKS))
    for eye, at in EYES.items():
        print(f'{eye:16}' + ''.join('{:>9.0f}° {:4.1f}k'.format(*(lambda b: (b[0], b[1] / 1000))(bearing(at, n))) for n in LANDMARKS))
    for n in NAMES:
        s = NAMES[n]()
        print(f'{n}: {len(s.rows)} parts, {len(s.lamps)} lamps')
