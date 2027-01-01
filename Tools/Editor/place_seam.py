"""Place 14, `seam`: here an old structure and a new one grew into each other until nobody could tell where one ends. No light but the own lamp.
Needs build_kit_builders.py and build_kit_seam.py. Own coordinates: the entrance is at (0, 0, 0), +X leads in. The table WAYS below is in meters, everything else in cm.

    entrance (spare lamp) - fork 1 - room with Sphere_Seam - hall with the plug - Sphere_Plug - stairwell - window - fork 3 - door to the builders
                                                             |            |
                          fork 2 - chasm - Lever_Seam_1  ----+            +---- fork of the ear - columns with Sphere_Hum - Lever_Seam_2

- Three forks have a mark that shines only in the light of the own lamp. At the fourth one there is no arrow: the way is where it hums.
- Every wrong way is less than 25 m long and ends at something to see.
- Both levers stand at a window above the hall, from which one sees the plug move. The way back is the drop into the hall.
- After the plug the place goes on without a question, but it is awake: in the stairwell stones from outside close a lit hole while one climbs past it. On the way to the last fork
  one hears chains and comes to a window, close behind which new stones are carried up. They are the ones with which the player builds in the next place.
- What belongs to the plug is red, as the steel of the builders in the next place: the plug, its rails, and the line from it to each lever.
- Without a lamp: behind every fork a faint light can be seen on the right way, never on the wrong one.
"""
import importlib
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
import build_kit_builders
importlib.reload(place_lib)
importlib.reload(rp)
importlib.reload(build_kit_builders)
from place_lib import ACT, CLIP, COLD, L

p = place_lib.Place('seam')
r = p.rng

# --- To tune ------------------------------------------------------------------------------------

M = 100.0
WALL = 40.0                 # of the rooms
SKIN = 60.0                 # of the passages
FLOOR_LOW, HALL_Z = 0.0, 200.0
WINDOW_1, WINDOW_2 = 440.0, 430.0       # floors of the two levers. Down to the hall it is 240 and 230 cm, 250 is allowed
HALL_HIGH = 940.0
PLUG_Y, PLUG_X = 500.0, 9810.0          # the middle of the plug, and its side to the hall
PLUG_HALF, PLUG_REST = 150.0, 175.0     # one lever lifts it by this much. Nobody fits below only one of them
PLUG_SPEED = 38.0
GAP = 190.0                 # to jump in the chasm
CHASM_LOW = -1850.0
EXIT = (19000.0, 6000.0, 2000.0)
SLIT = (7750.0, 95.0, 205.0)            # y, and from where to where above the floor. The hole goes on in place_builders.py
DIM = 2.6                   # of the faint lights
STONE = build_kit_builders.STONE                    # what the builders set, length, width and height. It hangs from the middle of its upper side
ROWS, ROW_SPEED, ROW_LAG = 5, 40.0, 2.4             # stones that close the hole in the stairwell, how fast, and how many seconds one after the other
WHITE = (255, 250, 240)     # work light, as in place_builders.py
SHUT = (-210.0, 350.0, ROWS * STONE[2] - 4, 590.0)  # that hole: middle, width, height, and how far above the floor. One stone per row fills it
PLATES = ('Rooms/Entry', 'Rooms/Last')     # painted plates only

# What the plain boxes are made of, see paint() in build_kit_builders.py. The first line that fits counts. SM_Bar: map_lib.py puts it where a box is thin
RED, PAINTED, GROWN = 'M_Builders_Primer_Box', 'M_Seam_Paint_Box', 'M_Seam_Grown'
STEEL = {RED: ('Rooms/Hall/Lines', 'Rooms/Hall/Rails'),
         PAINTED: ('Rooms/Window_1/Rail', 'Rooms/Window_2/Rail', 'Rooms/Stairs/Rail', 'Rooms/Dead_Ear/Rail', 'Rooms/Dead_1/Bunk', 'Rooms/Dead_3/Bars', 'Rooms/Entry/Hook', 'Rooms/Last/Frame',
                   'Light', 'Fixed/Light')}
PAINT = (('Rooms/Hall/Lines', 'M_Builders_Primer', 'SM_Cable'),
         # Outside, where the builders work, everything is pale without a lamp, and what stands in front of it is black
         *((f'Rooms/Outside/{part}', material, mesh) for part, material in (('Walls', 'M_Builders_Stock_Floor'), ('Back', 'M_Builders_Stock_Up'), ('Blocks', 'M_Builders_Stock'), ('Far', 'M_Builders_Stock_Dim'),
                                                                            ('Iron', 'M_Builders_Iron_Box'), ('Red', RED)) for mesh in ('SM_Block', 'SM_Bar', 'SM_Builders_Stone')),
         *(('Rooms/Dead_3/Frame', 'M_Seam_Dark_Box', mesh) for mesh in ('SM_Block', 'SM_Bar')),
         *((group, material, mesh) for material, groups in STEEL.items() for group in groups for mesh in ('SM_Block', 'SM_Bar')),
         *(('', GROWN, mesh) for mesh in ('SM_Block', 'SM_Overgrown_A', 'SM_Overgrown_B', 'SM_Hanging_B', 'SM_Hanging_C')))

# --- Helpers --------------------------------------------------------------------------------------


def aside(draws, build):
    """Builds with random numbers of its own and takes `draws` from the common row instead. So whatever is built after it looks as it did before this was changed."""
    common = r.getstate()
    r.seed(draws)
    done = build()
    r.setstate(common)
    for _ in range(draws):
        r.random()
    return done


def turn(a):
    """Between -180 and 180"""
    return (a + 180.0) % 360.0 - 180.0


def tide(look, x, y, high):
    """How high the new mass has risen on a wall at (x, y), in cm. It is laid from the floor up and flows on from wall to wall, so the old structure is what still looks out above it."""
    if look == 'n':
        return 1e6
    s = 0.6 * math.sin(x / 410.0 + 1.3) + 0.4 * math.sin(y / 330.0 - 0.7)
    return high * (0.10 + 0.14 * s if look == 'o' else 0.46 + 0.26 * s)


def dress_wall(group, a, b, za, zb, high, out, look, low=0.0):
    """Relief on a wall from a to b (points from above), whose floor is at za and zb. `look`: o old, n new, m the new one grows over the old one, - nothing."""
    if look == '-':
        return
    long = math.dist(a, b)
    n = max(1, round(long / 290))
    rows = max(1, round((high - low) / 270))
    tall = (high - low) / rows
    a0 = math.radians(out)
    lean = -slope_of(a, b, za, zb) * (1 if (b[0] - a[0]) * -math.sin(a0) + (b[1] - a[1]) * math.cos(a0) > 0 else -1)        # with the way, so that the skins run into each other
    single = 'SM_Seam_Old_A' if r.random() < 0.55 or group in PLATES else 'SM_Seam_Old_B'     # one kind per wall. High walls: plates, and one row of lines that runs through
    for i in range(n):
        t = (i + 0.5) / n
        x, y, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t
        size = long / n / 300 * 1.005, tall / 260
        up_to = tide(look, x, y, high)
        for k in range(rows):
            foot, top = low + k * tall, low + (k + 1) * tall
            new = look == 'n' or rows > 1 and foot + 0.75 * tall < up_to
            edge = not new and (look == 'm' if rows == 1 else foot < up_to and (not low or k > 0))       # here the new mass ends, in tongues
            if not new:
                old = single if rows == 1 else 'SM_Seam_Old_B' if k % 3 == 1 else 'SM_Seam_Old_A'
                deep = 0.75 if edge else r.uniform(0.8, 1.0) if k == 0 else r.uniform(1.0, 1.5)
                p.add(f'{group}/Old', old, x, y, z + foot, yaw=out, scale=(deep, size[0] * 1.02, size[1] * 1.02), roll=lean + r.uniform(-0.7, 0.7))
            if new or edge:
                # Up from the floor. Only where there is one row it also came down from the ceiling
                turned = r.random() < 0.5 if new else rows > 1 or low == 0 and r.random() < 0.4
                p.add(f'{group}/New', 'SM_Seam_New_A' if new else 'SM_Seam_New_B', x, y, z + (top if turned else foot), yaw=out, scale=(r.uniform(0.96, 1.02), *size), roll=lean + 180 * turned)


def slope_of(a, b, za, zb):
    return math.degrees(math.atan2(zb - za, math.dist(a, b)))


def dress_foot(group, a, b, za, zb, out):
    long = math.dist(a, b)
    n = max(1, round(long / 290))
    up = slope_of(a, b, za, zb)
    c, s = rp.direction(out)
    # The piece runs along its own +Y, which is 90 degrees to the left or right of the way from a to b
    along = 1 if (b[0] - a[0]) * -s + (b[1] - a[1]) * c > 0 else -1
    for i in range(n):
        t = (i + 0.5) / n
        p.add(f'{group}/New', 'SM_Seam_Foot', a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t - 1, yaw=out, roll=-up * along,
              scale=(r.uniform(0.95, 1.1), long / n / 300, r.uniform(0.85, 1.1)))


def dress_flat(group, mesh, a, b, za, zb, wide, native, high=1.0):
    """The floor (SM_Seam_Slabs) or the ceiling (SM_Seam_Roof) along the way from a to b."""
    long = math.dist(a, b)
    n = max(1, round(long / 290))
    yaw, up = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), slope_of(a, b, za, zb)
    for i in range(n):
        t = (i + 0.5) / n
        back = r.random() < 0.5                 # the other way round, so that not every piece looks alike
        p.add(f'{group}/{"Floor" if "Slabs" in mesh else "Roof"}', mesh, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, za + (zb - za) * t, yaw=yaw + (180 if back else 0),
              pitch=-up if back else up, scale=(long / n / 300 * 1.04, wide / native, 1.0 if 'Slabs' in mesh else high * (r.uniform(0.8, 1.0) if high < 1 else r.uniform(0.8, 1.5))))     # floors: no steps


class Cell:
    """A room turned by any angle. (x, y, z): the middle of its back side on the floor, `yaw` leads in. Inside, u goes forward and v to the right.
    doors: name -> (side, at, width, height, sill), sides b f l r, `at` is v at b and f, u at l and r."""

    def __init__(self, name, x, y, z, yaw, long, wide, high, doors, looks='nnnn', floor=True, roof=True, wall=WALL, open_side='', roofs=1.0, bare=None):
        self.name, self.x, self.y, self.z, self.yaw, self.long, self.wide, self.high, self.wall = name, x, y, z, yaw, long, wide, high, wall
        self.group, self.bare = f'Rooms/{name}', bare or {}      # side: (at, half the width) without relief
        self.doors = {k: (*d, 0.0)[:5] for k, d in doors.items()}
        half = wide / 2
        if floor:
            self.solid(-wall, long + wall, -half - wall, half + wall, -60, 0)
            dress_flat(self.group, 'SM_Seam_Slabs', self.at(0, -half / 2), self.at(long, -half / 2), z, z, half, 200)
            dress_flat(self.group, 'SM_Seam_Slabs', self.at(0, half / 2), self.at(long, half / 2), z, z, half, 200)
        if roof:
            self.solid(-wall, long + wall, -half - wall, half + wall, high, high + 60)
            n = max(1, round(wide / 260))
            for i in range(n):
                v = -half + wide * (i + 0.5) / n
                dress_flat(self.group, 'SM_Seam_Roof', self.at(0, v), self.at(long, v), z + high, z + high, wide / n, 260, roofs)
        for side, look in zip('bflr', looks):
            if side in open_side:
                continue
            flat = side in 'bf'
            u0, u1 = (-half - wall, half + wall) if flat else (0.0, long)
            holes = sorted((at - w / 2, at + w / 2, sill, sill + h) for s, at, w, h, sill in self.doors.values() if s == side)
            pos = u0
            for a, b, low, top in holes:
                self.piece(side, pos, a, 0, high)
                self.piece(side, a, b, 0, low)
                self.piece(side, a, b, top, high)
                self.skin(side, max(pos, -half if flat else 0), a, look, 0, high)
                self.skin(side, a, b, look, top, high)
                if low:
                    self.skin(side, a, b, look, 0, low - 6)
                pos = b
            self.piece(side, pos, u1, 0, high)
            self.skin(side, max(pos, -half if flat else 0), half if flat else long, look, 0, high)

        # Between two walls of the new mass there is no edge: it closes in round
        look = dict(zip('bflr', looks))
        for flat in 'bf':
            for side in 'lr':
                if flat in open_side or side in open_side or 'o' in look[flat] + look[side] or '-' in look[flat] + look[side]:
                    continue
                half_way = -half if side == 'l' else half
                if any(s in flat + side and (abs(at - half_way) - w / 2 < 90 if s == flat else min(at, long - at) - w / 2 < 90) for s, at, w, h, sill in self.doors.values()):
                    continue
                self.corner(flat, side, high)

    def corner(self, flat, side, high):
        x, y = self.at(0 if flat == 'b' else self.long, -self.wide / 2 if side == 'l' else self.wide / 2)
        first, second = self.out(flat), self.out(side)
        n = max(1, round(high / 290))
        for i in range(n):
            p.add(f'{self.group}/New', 'SM_Seam_Foot', x, y, self.z + high * (i + 0.5) / n, yaw=first, roll=90 if abs(turn(second - first - 90)) < 1 else -90,
                  scale=(2.6 * r.uniform(0.9, 1.15), high / n / 300 * 1.01, 1.9 * r.uniform(0.9, 1.15)))

    def at(self, u, v):
        c, s = rp.direction(self.yaw)
        return self.x + u * c - v * s, self.y + u * s + v * c

    def solid(self, u0, u1, v0, v1, z0, z1, group=None, collide=True):
        if u1 - u0 > 1 and v1 - v0 > 1 and z1 - z0 > 1:
            p.turned(group or f'{self.group}/Solid', *self.at((u0 + u1) / 2, (v0 + v1) / 2), self.z + z1, u1 - u0, v1 - v0, z1 - z0, self.yaw, collide=collide)

    def piece(self, side, a, b, z0, z1):
        t, h = self.wall, self.wide / 2
        box = {'b': (-t, 0, a, b), 'f': (self.long, self.long + t, a, b), 'l': (a, b, -h - t, -h), 'r': (a, b, h, h + t)}[side]
        self.solid(*box, z0, z1)

    def plane(self, side, a):
        """A point of the inner side of a wall."""
        h = self.wide / 2
        return self.at(*{'b': (0, a), 'f': (self.long, a), 'l': (a, -h), 'r': (a, h)}[side])

    def out(self, side):
        """The way a wall looks into the room"""
        return self.yaw + {'b': 0, 'f': 180, 'l': 90, 'r': -90}[side]

    def skin(self, side, a, b, look, z0, z1):
        if side in self.bare:
            at, half = self.bare[side]
            if a < at - half and b > at + half:
                self.skin(side, a, at - half, look, z0, z1)
                a = at + half
                if look in 'nm':
                    self.run_out(side, at - half, 1, z0, z1)
                    self.run_out(side, at + half, -1, z0, z1)
        if b - a < 25 or z1 - z0 < 60:
            return
        q0, q1 = self.plane(side, a), self.plane(side, b)
        if z0 == 0:
            dress_wall(self.group, q0, q1, self.z, self.z, z1, self.out(side), look)
            dress_foot(self.group, q0, q1, self.z, self.z, self.out(side))
        else:
            dress_wall(self.group, q0, q1, self.z, self.z, z1, self.out(side), look, z0)

    def run_out(self, side, a, toward, z0, z1):
        """Beside a bare piece of wall the skin runs out over it instead of ending with an edge. `toward`: the direction along the wall, 1 or -1."""
        x, y = self.plane(side, a)
        out = self.out(side)
        along = self.yaw + (90 if side in 'bf' else 0) + (0 if toward > 0 else 180)
        n = max(1, round((z1 - z0) / 290))
        for i in range(n):
            p.add(f'{self.group}/New', 'SM_Seam_Foot', x, y, self.z + z0 + (z1 - z0) * (i + 0.5) / n, yaw=along, roll=90 if abs(turn(out - along - 90)) < 1 else -90, scale=(1.0, (z1 - z0) / n / 300 * 1.01, 0.5))

    def door(self, name):
        """Middle of an opening at the outer side of the wall: x, y, z, the way out, width, height"""
        side, at, wide, high, sill = self.doors[name]
        t, h = self.wall, self.wide / 2
        x, y = self.at(*{'b': (-t, at), 'f': (self.long + t, at), 'l': (at, -h - t), 'r': (at, h + t)}[side])
        return x, y, self.z + sill, self.out(side) + 180, wide, high

    def mark(self, side, a, sign, up=150.0, left=False, scale=0.9):
        """Old paint that shines only in the light of the own lamp. It points to the right, or to the left."""
        c, s = rp.direction(self.out(side))
        x, y = self.plane(side, a)
        # On the wall itself, where it is bare: every plate behind it looked like a sign with a light of its own
        p.add('Marks', f'SM_Mark_{sign}', x + 0.8 * c, y + 0.8 * s, self.z + up, yaw=self.out(side), roll=180 if left else 0, scale=(scale, scale, scale))


ALL_WAYS = {}


def way(name, start, points, end, wide, high, looks='nn', ribs=True, zs=None, foot=True):
    """A crooked passage between two doors. points: (x, y) in meters. looks: for the wall on the left and the one on the right, or a list with one entry per part.
    `wide` and `high`: lists with one entry per point in between, or fewer. Returns its middle line."""
    group = f'Ways/{name}'
    (ax, ay, az, a_out, a_wide, a_high), (bx, by, bz, b_out, b_wide, b_high) = start, end
    c, s = rp.direction(a_out)
    e, f = rp.direction(b_out)
    line = [(ax, ay), (ax + 85 * c, ay + 85 * s), *((x * M, y * M) for x, y in points), (bx + 85 * e, by + 85 * f), (bx, by)]
    n = len(line)
    inner = n - 2
    wides = [a_wide, *(wide[i * len(wide) // inner] for i in range(inner)), b_wide]
    highs = [max(high[max(i - 1, 0) * len(high) // inner if i < n - 1 else -1], 230.0) for i in range(n)]
    far = [0.0]
    for q0, q1 in zip(line, line[1:]):
        far.append(far[-1] + math.dist(q0, q1))
    # Level for the first and the last meter, so that it fits to the rooms
    level = [az, az, *(az + (bz - az) * (far[i] - far[1]) / (far[-2] - far[1]) for i in range(2, n - 2)), bz, bz]
    if zs:
        level[2:n - 2] = [z * M for z in zs]
    heads = [math.degrees(math.atan2(q1[1] - q0[1], q1[0] - q0[0])) for q0, q1 in zip(line, line[1:])]
    sides = {-1: [], 1: []}
    for i, (x, y) in enumerate(line):
        h0, h1 = heads[max(i - 1, 0)], heads[min(i, n - 2)]
        bend = turn(h1 - h0)
        if abs(bend) > 62:
            p.problems.append(f'{name}: bend of {bend:.0f} degrees at point {i}')
        reach = wides[i] / 2 / math.cos(math.radians(bend / 2))
        c, s = rp.direction(h0 + bend / 2 + 90)
        for side in (-1, 1):
            sides[side].append((x + side * reach * c, y + side * reach * s))
    for i in range(n - 1):
        (x0, y0), (x1, y1) = line[i], line[i + 1]
        z0, z1, h0, h1 = level[i], level[i + 1], highs[i], highs[i + 1]
        long, yaw = math.dist(line[i], line[i + 1]), heads[i]
        c, s = rp.direction(yaw)
        # Floor and ceiling reach over both corners
        more = [12.0 if j in (0, n - 1) else wides[j] / 2 * math.tan(math.radians(abs(turn(heads[j] - heads[j - 1])) / 2)) + 14 for j in (i, i + 1)]
        up = math.degrees(math.atan2(z1 - z0, long))
        middle = (more[1] - more[0]) / 2
        mx, my = (x0 + x1) / 2 + middle * c, (y0 + y1) / 2 + middle * s
        span = max(wides[i], wides[i + 1]) + 2 * SKIN - 8
        rise = middle * (z1 - z0) / long
        p.turned(f'{group}/Solid', mx, my, (z0 + z1) / 2 + rise - 0.5 * (i % 2), (long + more[0] + more[1]) / math.cos(math.radians(up)), span, 50, yaw, up)
        rise_top = (z1 + h1 - z0 - h0) / long
        up_top = math.degrees(math.atan(rise_top))
        p.turned(f'{group}/Solid', mx, my, (z0 + z1 + h0 + h1) / 2 + rise_top * middle + 50 / math.cos(math.radians(up_top)) + 0.5 * (i % 2), (long + more[0] + more[1]) / math.cos(math.radians(up_top)), span, 50,
                 yaw, up_top)
        dress_flat(group, 'SM_Seam_Slabs', line[i], line[i + 1], z0, z1, max(wides[i], wides[i + 1]) + 6, 200)
        room = min(h0, h1) - 222
        dress_flat(group, 'SM_Seam_Roof', line[i], line[i + 1], z0 + h0, z1 + h1, max(wides[i], wides[i + 1]) + 16, 260, min(max(room / 30, 0.2), 0.95))
        look = looks if isinstance(looks, str) else looks[i % len(looks)]
        for side, kind in ((-1, look[0]), (1, look[1])):
            q0, q1 = sides[side][i], sides[side][i + 1]
            flat = math.dist(q0, q1)
            if flat < 8:
                continue
            heading = math.degrees(math.atan2(q1[1] - q0[1], q1[0] - q0[0]))
            c, s = rp.direction(heading + 90 * side)
            low, top = min(z0, z1) - 45, max(z0 + h0, z1 + h1) + 45
            p.turned(f'{group}/Solid', (q0[0] + q1[0]) / 2 + c * SKIN / 2, (q0[1] + q1[1]) / 2 + s * SKIN / 2, top, flat + 4, SKIN, top - low, heading)
            dress_wall(group, q0, q1, z0, z1, (h0 + h1) / 2, heading - 90 * side, kind)
            if foot:
                dress_foot(group, q0, q1, z0, z1, heading - 90 * side)
    for i, door in ((0, start), (n - 1, end)):              # over a door that is lower than the passage
        yaw = heads[0] if i == 0 else heads[-1]
        c, s = rp.direction(yaw)
        inward = 7 if i == 0 else -7
        x, y = line[i]
        top = door[2] + highs[i] + 45
        if top - door[2] - door[5] > 5:
            p.turned(f'{group}/Solid', x + inward * c, y + inward * s, top, 14, wides[i] + 2 * SKIN, top - door[2] - door[5], yaw)
    if ribs:
        for i in range(2, n - 2):
            if abs(turn(heads[i] - heads[i - 1])) < 9 or r.random() < 0.25:
                continue
            x, y = line[i]
            p.add(f'{group}/Ribs', 'SM_Seam_Rib', x, y, level[i], yaw=heads[i - 1] + turn(heads[i] - heads[i - 1]) / 2, scale=(r.uniform(0.7, 1.2), (wides[i] - 6) / 180, 1.0))
    ALL_WAYS[name] = [(x, y, z) for (x, y), z in zip(line, level)]
    return ALL_WAYS[name]


def dim(label, room, side, a, up=190.0, color=COLD, intensity=DIM, length=40, radius=750, light=True, dead=False, **more):
    """A faint light in a room, that has gone on for longer than anybody could remember."""
    c, s = rp.direction(room.out(side))
    x, y = room.plane(side, a)
    p.wall_lamp(label, x + 30 * c, y + 30 * s, room.z + up, room.out(side), intensity, radius, length, gap=5, color=color, light=light, dead=dead, high=0.45, **more)


def dim_way(label, name, part, t=0.5, side=1, up=196.0, color=COLD, intensity=DIM, light=True, dead=False, length=40, **more):
    """The same in a passage: `part` counts its straight pieces, `t` is where on it."""
    line = ALL_WAYS[name]
    (x0, y0, z0), (x1, y1, z1) = line[part], line[part + 1]
    out = math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90 * side
    c, s = rp.direction(out)
    p.wall_lamp(label, x0 + (x1 - x0) * t - 40 * c, y0 + (y1 - y0) * t - 40 * s, z0 + (z1 - z0) * t + up, out, intensity, 750, length, gap=5, color=color, light=light, dead=dead, high=0.45, **more)


def veins(points, out, piece=290.0, boxes=True):
    """Cables on a wall through these points. `boxes`: where they begin and end, otherwise they would stop in the air."""
    for x, y, z in (points[0], points[-1]) if boxes else ():
        p.add('Veins', 'SM_Seam_Veins_Box', x, y, z, yaw=out)
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        long = math.dist((x0, y0), (x1, y1))
        n = max(1, round(long / piece))
        a = math.radians(out)
        along = 1 if (x1 - x0) * -math.sin(a) + (y1 - y0) * math.cos(a) > 0 else -1
        up = math.degrees(math.atan2(z1 - z0, long)) * along
        for i in range(n):
            t = (i + 0.5) / n
            p.add('Veins', 'SM_Seam_Veins', x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t, yaw=out, roll=-up, scale=(1, long / n / 300 * 1.01, 1))


def veins_along(name, side, up=212.0, first=0, last=None):
    """On the wall of a passage, just below its ceiling. `side`: -1 left, 1 right."""
    line = ALL_WAYS[name]
    last = len(line) - 1 if last is None else last
    ways = [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(line[first:last], line[first + 1:last + 1])]
    points, d = [], 82.0
    for i in range(first, last + 1):
        before, after = ways[max(i - first - 1, 0)], ways[min(i - first, len(ways) - 1)]
        turn = (after - before + 180) % 360 - 180               # in a corner both walls meet further away from the middle of the passage
        c, s = rp.direction(before + turn / 2 + 90 * side)
        reach = d / math.cos(math.radians(turn / 2))
        points.append((line[i][0] + reach * c, line[i][1] + reach * s, line[i][2] + up))
        p.add('Veins', 'SM_Seam_Veins_Box', *points[-1], yaw=before + turn / 2 - 90 * side)
    for a, b, way in zip(points, points[1:], ways):
        veins([a, b], way - 90 * side, boxes=False)


def lump(group, x, y, z, size, yaw=None, collide=False, flat=1.0):
    """A block of the new mass at any angle."""
    p.turned(group, x, y, z + size * flat / 2, size * r.uniform(0.7, 1.5), size * r.uniform(0.6, 1.2), size * flat, r.uniform(0, 90) if yaw is None else yaw, r.uniform(-14, 14), collide)


def grown(group, cell, side, a, size, up=0.0, deep=1.0, kind=None):
    """The new mass where it broke through a wall: a volume of many blocks, about 30 x 52 x 15 times `size` (width, height, depth)."""
    x, y = cell.plane(side, a)
    c, s = rp.direction(cell.out(side))
    p.add(group, kind or r.choice(('SM_Overgrown_A', 'SM_Overgrown_B')), x - 12 * c, y - 12 * s, cell.z + up, yaw=cell.out(side) + r.uniform(-7, 7), scale=(size * deep, size, size))


def mass(group, cell, side, a, wide, deep):
    """The same in a room where one comes close to it. Its blocks stand on the floor or hang from the ceiling."""
    x, y = cell.plane(side, a)
    c, s = rp.direction(cell.out(side))
    p.add(group, r.choice(('SM_Seam_Mass_A', 'SM_Seam_Mass_B')), x - 12 * c, y - 12 * s, cell.z, yaw=cell.out(side) + r.uniform(-7, 7), scale=(deep, wide, cell.high / 420))


def closed(cell, groups, u0, u1, high=300, step=45.0):
    """Invisible walls along the right side of a room that follow what stands there: `groups` were placed before and have no collision of their own. One straight wall for all of it
    stops the player in the middle of nowhere wherever the mass goes further back."""
    import unreal
    spatial, assets = unreal.GeometryScript_MeshSpatial, unreal.GeometryScript_AssetUtils
    solids = []
    for (group, name, _), items in p.batches.items():
        if group in groups:
            for x, y, z, yaw, pitch, roll, scale in items:
                mesh = unreal.new_object(unreal.DynamicMesh)
                assets.copy_mesh_from_static_mesh(p.mesh(name), mesh, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
                unreal.GeometryScript_MeshTransforms.transform_mesh(mesh, unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), unreal.Vector(*scale)))
                found = spatial.build_bvh_for_mesh(mesh)
                solids.append((mesh, next(v for v in (found if isinstance(found, tuple) else (found,)) if isinstance(v, unreal.GeometryScriptDynamicMeshBVH))))
    side = cell.wide / 2
    c, s = rp.direction(cell.yaw + 90)

    def front(u, z):
        """How far to the right one can go"""
        x, y = cell.at(u, 0)
        best = side
        for mesh, tree in solids:
            for hit in spatial.find_nearest_ray_intersection_with_mesh(mesh, tree, unreal.Vector(x, y, cell.z + z), unreal.Vector(c, s, 0), unreal.GeometryScriptSpatialQueryOptions()):
                if isinstance(hit, unreal.GeometryScriptRayHitResult) and hit.get_editor_property('hit'):
                    best = min(best, hit.get_editor_property('ray_parameter'))
        return best

    n = round((u1 - u0) / step)
    walls = []
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        v = min(front(a + (b - a) * t, z) for t in (0.1, 0.5, 0.9) for z in (14, 45, 85, 125, 165))
        walls.append(round(v))
        if v < side - 12:
            cell.solid(a, b, v, side + 10, 0, high, CLIP)
    print(f'Stratum {cell.name}: closed from {walls}')


def pipe(group, a, b, scale=0.6, mesh='SM_Pipe'):
    """An old pipe from a to b, which are points in walls. The mass has closed around both ends."""
    long, flat = math.dist(a, b), math.dist(a[:2], b[:2])
    yaw, up = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.degrees(math.atan2(b[2] - a[2], flat))
    n = max(1, round(long / 1000))
    for i in range(n):
        q = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
        p.add(group, mesh, *q, yaw=yaw + 180, pitch=90 - up, scale=(scale, scale, long / n / 1000))
    for q, turned in ((a, yaw), (b, yaw + 180)):
        size = scale / 0.6 * r.uniform(0.95, 1.2)
        p.add(f'{group}/Collars', 'SM_Seam_Collar', *q, yaw=turned, roll=r.uniform(0, 360), scale=(size, size, size))


def machine(name, x, y, z, out, far, speed=16.0, phase=0.0, lamp=0.0, radius=900.0):
    """Lays the wall at (x, y), whose front looks to `out`: it crawls along it and back, `far` cm to its left. Its own small lamp shows the beads. `lamp`: a real light with it."""
    c, s = rp.direction(out)
    m = p.drifter(f'Seam_Layer_{name}', 'SM_Seam_Layer', x, y, z, yaw=out, travel=(0, far, 0), speed=speed, phase=phase)
    p.attach(p.single(f'Seam_Layer_{name}_Lamp', 'SM_LightStrip_Warm', x + 58 * c, y + 58 * s, z + 80, out, 0, (0.9, 0.14, 0.35), folder='Far'), m, part='mesh')
    if lamp:
        p.attach(p.lamp(f'Seam_Layer_{name}_Light', x + 120 * c, y + 120 * s, z + 60, lamp, radius, strip=0), m, part='mesh')
    return m


def outside(name, x0, x1, y0, y1, z0, z1, eye, girders):
    """A hall of the builders behind a hole in the wall at x0: rows of new stones that go back into bright dust, and black girders in front of it. One never gets in there.
    `eye`: height of the hole. `girders`: (x, z) of those that run across."""
    own = random.Random(name)
    p.block('Rooms/Outside/Back', x1, x1 + 40, y0 - 40, y1 + 40, z0, z1, False)
    for box in ((x0, x1, y0 - 40, y0, z0, z1), (x0, x1, y1, y1 + 40, z0, z1), (x0, x1 + 40, y0 - 40, y1 + 40, z0 - 40, z0), (x0, x1 + 40, y0 - 40, y1 + 40, z1, z1 + 40)):
        p.block('Rooms/Outside/Walls', *box, False)
    lanes, rows = max(2, round((y1 - y0 - 80) / 400)), int((x1 - x0 - 560) // 330)
    for i in range(rows):
        for j in range(lanes):
            x, y = x0 + 640 + 330 * i, y0 + 40 + (y1 - y0 - 80) * (j + 0.5) / lanes
            top = eye - 400 + 95 * i + own.uniform(-170, 130)               # higher and higher towards the back, so that one sees all of them
            for k in range(int((top - z0) // 114)):         # the real stones in front, plain boxes only where the dust hides them
                row = [x + own.uniform(-6, 6), y + own.uniform(-8, 8), z0 + 57 + 114 * k]
                group, near = 'Rooms/Outside/Far' if own.random() < 0.55 else 'Rooms/Outside/Blocks', i < 3
                p.add(group, 'SM_Builders_Stone' if near else 'SM_Block', row[0], row[1], row[2] + (55 if near else 0), yaw=own.uniform(-1.5, 1.5), scale=(1, 1, 110 / STONE[2]) if near else (2, 3, 1.1), collide=False)
    for side in (-1, 1):                                # more of them on shelves along both sides
        wall = y0 if side < 0 else y1
        for level in (-120, 170, 460):
            p.block('Rooms/Outside/Iron', x0 + 40, x1 - 20, *sorted((wall, wall - side * 170)), eye + level - 16, eye + level, False)
            for k in range(int((x1 - x0 - 80) // 340)):
                if own.random() < 0.75:
                    p.add('Rooms/Outside/Far' if own.random() < 0.55 else 'Rooms/Outside/Blocks', 'SM_Builders_Stone', x0 + 221 + 340 * k, wall - side * 84, eye + level + 111, yaw=90 + own.uniform(-2, 2), scale=(0.75, 1, 110 / STONE[2]), collide=False)
        for k in range(int((x1 - x0 - 60) // 340) + 1):
            p.block('Rooms/Outside/Iron', x0 + 42 + 340 * k, x0 + 60 + 340 * k, *sorted((wall - side * 172, wall - side * 190)), z0, z1, False)
    for x, z in girders:
        p.add('Rooms/Outside/Girders', 'SM_Truss', x, y0 + 5, z, yaw=90, scale=((y1 - y0 - 10) / 1000, 1, 1))
    for i, (part, back) in enumerate(((0.17, 330), (0.46, 520), (0.80, 420))):     # far back columns in the dust with lamps on them, so that it does not end in an even grey
        x, y, wide = x1 - back, y0 + part * (y1 - y0), 58 - 9 * i
        p.block('Rooms/Outside/Iron', x - wide, x + wide, y - wide, y + wide, z0, z1, False)
        for z in range(int(eye) - 250 + 130 * i, int(z1) - 120, 430):
            p.block('Rooms/Outside/Iron', x - wide - 22, x + wide, y - wide - 60, y + wide + 60, z, z + 34, False)
            p.add('Rooms/Outside/Lamps', 'SM_LightStrip', x - wide - 30, y + 34 * (-1) ** i, z - 22, yaw=180, scale=(1, 0.18, 0.5))
    p.haze(f'Seam_{name}_Back', x1 - 500, (y0 + y1) / 2, eye - 150, 800, (y1 - y0) / 2 - 30, (z1 - z0) / 2, (0.108, 0.105, 0.097), top=-0.8, noise=0.5, size=6.0)
    p.haze(f'Seam_{name}_Low', (x0 + x1) / 2 + 150, (y0 + y1) / 2, z0 + 150, (x1 - x0) / 2 - 160, (y1 - y0) / 2 - 40, eye - z0 - 400, (0.086, 0.084, 0.078), top=-0.8, noise=0.5, size=6.0)


def walk_along(name, back=False, skip=1):
    line = ALL_WAYS[name]
    for x, y, z in (line[::-1] if back else line)[skip:-1]:
        p.go('walk', x, y, z)


# --- 1. Rooms ------------------------------------------------------------------------------------------------

LOW_DOOR = (170.0, 232.0)
entry = Cell('Entry', 40, 0, 0, 0, 700, 540, 310, {'in': ('b', 0, 240, 260), 'on': ('f', 120, 190, 235)}, 'momn', roofs=0.9)
fork_1 = Cell('Fork_1', 3300, 2400, 90, 15, 440, 460, 300, {'in': ('b', 0, 190, 235), 'left': ('l', 290, *LOW_DOOR), 'right': ('r', 290, *LOW_DOOR)}, 'nonm', bare={'f': (0, 62)})
room = Cell('Room', 5150, -200, 120, -25, 860, 700, 420, {'in': ('b', 0, 180, 232), 'on': ('f', 0, 180, 232)}, 'oomo', roofs=1.0, bare={'l': (470, 95)})
hall = Cell('Hall', 8200, 500, HALL_Z, 0, 1600, 1600, HALL_HIGH, {
    'in': ('b', 0, 220, 260), 'arm_1': ('l', 1150, 200, 240), 'arm_2': ('r', 1150, 200, 240),
    'window_1': ('l', 450, 500, 290, WINDOW_1 - HALL_Z), 'window_2': ('r', 450, 500, 290, WINDOW_2 - HALL_Z)}, 'nnmm', open_side='f', roofs=1.0)
fork_2 = Cell('Fork_2', 10600, -1660, 100, -35, 440, 460, 290, {'in': ('b', 0, 180, 232), 'left': ('l', 290, *LOW_DOOR), 'right': ('r', 290, *LOW_DOOR)}, 'nnmn', bare={'f': (0, 62)})
window_1 = Cell('Window_1', 8650, -800, WINDOW_1, 90, 460, 500, 285, {'in': ('r', 160, 180, 232)}, 'monn', open_side='f', roofs=0.7)
ear = Cell('Ear', 9880, 3050, 140, 85, 440, 460, 300, {'in': ('b', 0, 180, 232), 'left': ('l', 290, *LOW_DOOR), 'right': ('r', 290, *LOW_DOOR)}, 'nmon', bare={'f': (0, 62)})
columns = Cell('Columns', 6250, 5750, 60, 150, 1200, 1100, 640, {'in': ('b', 0, 180, 232), 'on': ('r', 900, 180, 232)}, 'nnmn', roofs=1.2)
window_2 = Cell('Window_2', 8650, 1800, WINDOW_2, -90, 460, 500, 285, {'in': ('l', 160, 180, 232)}, 'nmnn', open_side='f', roofs=0.7)
behind = Cell('Behind', 10070, 500, HALL_Z, 0, 650, 650, 360, {'in': ('b', 0, 260, 270), 'on': ('f', 100, 190, 235)}, 'nonm', wall=50, roofs=1.0)
stairs = aside(273, lambda: Cell('Stairs', 13400, 2650, 450, 0, 1300, 840, 1500, {'in': ('b', -210, 190, 235), 'on': ('r', 125, 180, 232, 1000), 'shut': ('f', *SHUT)}, 'omon', roofs=1.2))
fork_3 = Cell('Fork_3', 16400, 6000, 1800, 25, 440, 460, 300, {'in': ('b', 0, 190, 235), 'left': ('l', 290, *LOW_DOOR), 'right': ('r', 290, *LOW_DOOR)}, 'nonm', bare={'f': (0, 62)})
last = Cell('Last', 18350, 6000, EXIT[2], 0, 590, 470, 340, {'in': ('b', 0, 180, 232), 'on': ('f', 0, 240, 260)}, 'nnoo', wall=60, bare={'f': (0, 62)})

dead_1 = Cell('Dead_1', 3650, 3750, 140, 80, 650, 500, 270, {'in': ('b', 0, 170, 232)}, 'onoo', roofs=0.9)
dead_2 = Cell('Dead_2', 11950, -1000, 160, 10, 900, 440, 520, {'in': ('b', 0, 170, 232)}, 'onoo', roofs=1.2)
dead_ear = Cell('Dead_Ear', 11150, 3750, 100, 20, 700, 600, 420, {'in': ('b', 0, 170, 232)}, 'nmnn', floor=False, roofs=1.3)
dead_3 = Cell('Dead_3', 18300, 7750, 1950, 0, 620, 500, 300, {'in': ('b', 0, 170, 232), 'slit': ('f', 0, 300, SLIT[2] - SLIT[1], SLIT[1])}, 'nnnn', roofs=0.9, wall=80)

outlook = aside(0, lambda: Cell('Shaft', 15050, 4620, 1655, 90, 640, 420, 320, {'in': ('b', 0, 180, 232), 'on': ('f', 0, 180, 232), 'hole': ('l', 240, 420, 150, 85)}, 'nonm', roofs=0.9))

# The chasm has walls that go down much deeper than its floor would be
CX0, CX1, CY0, CY1, CZ = 8400.0, 9400.0, -3900.0, -2300.0, 160.0
CROSS, CHASM_HIGH = -3100.0, 790.0
chasm = Cell('Chasm', CX1, CROSS, CZ, 180, CX1 - CX0, CY1 - CY0, CHASM_HIGH, {'in': ('b', 0, 180, 232), 'on': ('f', 0, 180, 232)}, 'nnmn', floor=False, roofs=1.4)

# --- 2. Ways between them -----------------------------------------------------------------------------------------

way('In', entry.door('on'), [(12, 1.4), (16.5, 3.6), (20, 8.5), (21, 14.5), (25, 19.5), (29.5, 22.4)], fork_1.door('in'), wide=[200, 185, 170, 190, 210, 190], high=[250, 300, 236, 240, 330, 250],
    looks=['oo', 'mo', 'no', 'nm', 'no', 'nn', 'mn'])
way('To_Room', fork_1.door('left'), [(38.4, 17.6), (41, 11), (45.5, 6), (48.8, 1.4)], room.door('in'), high=[240, 420, 460, 260], wide=[180, 160, 150, 190], looks=['nn', 'on', 'on', 'nn', 'oo'])
way('To_Hall', room.door('on'), [(62.8, -7), (67, -6.5), (71.5, -3), (75.5, 1.5), (78.6, 4.4)], hall.door('in'), high=[236, 232, 520, 560, 270], wide=[210, 220, 150, 150, 190], looks=['oo', 'mm', 'no', 'no', 'nn'])
way('Arm_1a', hall.door('arm_1'), [(94, -7), (98, -11.5), (103, -15)], fork_2.door('in'), looks=['nm', 'no', 'mo', 'nn'], wide=[198, 190, 194, 192, 180], high=[250, 236, 290])
way('Arm_1b', fork_2.door('left'), [(105, -24), (100.5, -28.5), (97, -30.8)], chasm.door('in'), looks=['nn', 'on', 'om', 'nn'], high=[260, 380, 250], wide=[180, 160, 190])
way('Arm_1c', chasm.door('on'), [(80, -31.3), (75, -29), (71.5, -24), (71.8, -17.5), (75.3, -12), (79.8, -8.2)], window_1.door('in'), looks=['nn', 'no', 'mo', 'oo', 'om', 'nn', 'nn'],
    high=[250, 236, 250, 420, 300, 240], wide=[190, 200, 180, 160, 180, 190])
way('Arm_2a', hall.door('arm_2'), [(93, 17.5), (96.3, 22), (98.4, 26.8)], ear.door('in'), looks=['nn', 'mn', 'on'], wide=[201, 194, 207, 209, 187], high=[250, 240, 340])
way('Hum_1', ear.door('right'), [(92.3, 34.8), (86, 38.5), (79.5, 43.5), (73, 49.3), (67, 54.6)], columns.door('in'), looks=['nn', 'nm', 'no', 'no', 'mn', 'nn'], high=[240, 260, 236, 480, 300], wide=[180, 190, 210, 160, 190])
way('Hum_2', columns.door('on'), [(50.2, 53), (49.4, 46.5), (52, 39.5), (57.5, 33.5), (63.5, 28), (70, 23.5), (77, 20)], window_2.door('in'), looks=['nn', 'on', 'om', 'nm', 'no', 'mo', 'nn'],
    high=[250, 300, 236, 236, 520, 400, 250], wide=[190, 180, 220, 200, 150, 160, 190])
way('Out_1', behind.door('on'), [(110.5, 6.4), (116, 9.5), (121.8, 14), (127, 19), (130.8, 23.6)], stairs.door('in'), looks=['oo', 'mo', 'nm', 'no', 'no', 'oo'], high=[250, 236, 420, 300, 250], wide=[200, 210, 160, 180, 190])
aside(205, lambda: way('Out_2a', stairs.door('on'), [(135.6, 34.3), (140.2, 37.8), (146, 40.6), (149.7, 43.4)], outlook.door('in'), looks=['oo', 'mm', 'nn', 'on', 'nn', 'no'],
                       high=[250, 240, 330, 236, 250], wide=[190, 200, 170, 200, 185]))
aside(0, lambda: way('Out_2b', outlook.door('on'), [(152.5, 56.3), (157.2, 58.2)], fork_3.door('in'), looks=['nn', 'on', 'no', 'nm', 'nn'], high=[250, 236, 300], wide=[190, 205, 180, 190]))
way('Out_3', fork_3.door('left'), [(169.4, 55.8), (173.6, 53.8), (178, 55.2), (181, 58.6)], last.door('in'), looks=['nn', 'no', 'mo', 'oo'], wide=[185, 201, 185, 197, 189, 184], high=[250, 236, 280, 250])

way('Wrong_1', fork_1.door('right'), [(34.4, 30.4), (35.7, 34.5)], dead_1.door('in'), looks=['nm', 'no', 'oo'], wide=[207, 194, 183, 208], high=[262, 263, 257, 241])
way('Wrong_2', fork_2.door('right'), [(112.8, -12.8), (116.6, -10.8)], dead_2.door('in'), looks=['nn', 'on', 'oo'], wide=[208, 185, 190, 197], high=[260, 252, 236, 245])
way('Wrong_Ear', ear.door('left'), [(104.8, 33.4), (108.4, 35.6)], dead_ear.door('in'), looks=['nn', 'nm', 'nn'], wide=[201, 192, 196, 199], high=[240, 238, 241, 236])
way('Wrong_3', fork_3.door('right'), [(164.6, 67.3), (168.5, 72.3), (174.5, 76), (179.5, 77.3)], dead_3.door('in'), looks=['nn', 'nm', 'on', 'nn'], wide=[203, 202, 180, 187, 203, 185], high=[250, 236, 250, 280])

# --- 3. Entrance: a lamp for whoever has none, and the first marks -------------------------------------------------------

HOOK = entry.at(330, -270)
p.lamp_to_take('Lamp_Seam', HOOK[0], HOOK[1] + 46, 128, yaw=0, spare=True)
p.turned('Rooms/Entry/Hook', HOOK[0] - 1.8, HOOK[1] + 26, 137, 2.4, 60, 2.4, 0, collide=False)       # goes through below its handle
p.turned('Rooms/Entry/Hook', HOOK[0] - 1.8, HOOK[1] + 55, 141, 2.4, 2.4, 6, 0, collide=False)
p.turned('Rooms/Entry/Hook', HOOK[0] - 1.8, HOOK[1] + 17, 146, 16, 5, 30, 0, collide=False)
dim('Lamp_Hook', entry, 'l', 345, up=226, color=place_lib.WARM, trail=True, reach=600, intensity=4, length=50)
entry.mark('f', -130, 'Arrow', scale=1.0)
for u, v, size in ((610, -190, 120), (560, -240, 90), (650, -120, 70)):       # the mass came through the corner
    x, y = entry.at(u, v)
    lump('Rooms/Entry/Mass', x, y, r.uniform(-20, 30), size, collide=v < -150)

# --- 4. Forks ----------------------------------------------------------------------------------------------------------------

fork_1.mark('f', 0, 'Arrow', left=True)
fork_2.mark('f', 0, 'Arrow', left=True)
fork_3.mark('f', 0, 'Arrow', left=True)
ear.mark('f', 0, 'Rays')                    # no arrow here: the same sign stands beside everything that hums
for name, part, side in (('To_Room', 2, 1), ('Arm_1b', 2, -1), ('Out_3', 3, 1), ('Hum_1', 2, 1)):       # one more behind the fork says that it was right
    line = ALL_WAYS[name]
    (x0, y0, z0), (x1, y1, z1) = line[part], line[part + 1]
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    c, s = rp.direction(a + 90 * side)
    p.turned(f'Ways/{name}/Plate', (x0 + x1) / 2 + 82 * c, (y0 + y1) / 2 + 82 * s, (z0 + z1) / 2 + 205, 130, 26, 120, a, collide=False)       # a flat place for it
    p.add('Marks', 'SM_Mark_Rays' if name == 'Hum_1' else 'SM_Mark_Dots', (x0 + x1) / 2 + 68 * c, (y0 + y1) / 2 + 68 * s, (z0 + z1) / 2 + 145, yaw=a - 90 * side, scale=(0.75, 0.75, 0.75))

# --- 5. The room with the sphere: somebody lived here until the wall came -------------------------------------------------------

p.sphere('Sphere_Seam', *room.plane('l', 470), room.z, room.out('l'), view=room.yaw, touch=340)
for a, wide, deep in ((170, 0.85, 0.75), (400, 1.2, 1.2), (640, 1.0, 1.1), (300, 0.7, 0.95), (540, 0.75, 1.2)):       # the mass came in at the right and took half of the room
    mass('Rooms/Room/Mass', room, 'r', a, wide, deep)
for u, bend in ((180, 5), (430, -7), (690, 9)):         # its old beams gave way
    x, y = room.at(u, 40)
    p.turned('Rooms/Room/Beams', x, y, room.z + 388, 24, 720, 26, room.yaw + bend, collide=False)
p.add('Rooms/Room/Columns', 'SM_Seam_Columns', *room.at(560, 250), room.z, yaw=20, scale=(0.9, 0.9, 420 / 520))
closed(room, ('Rooms/Room/Mass', 'Rooms/Room/Columns'), 0, 860)
dim('Room', room, 'l', 760, up=250, intensity=3.2, length=60)

# --- 6. The hall and the plug ------------------------------------------------------------------------------------------------------

HX = hall.x + hall.long                     # its wall at +X
CHANNEL = 360.0
TOP = HALL_Z + HALL_HIGH
for y0, y1 in ((hall.y - 800 - WALL, PLUG_Y - CHANNEL / 2), (PLUG_Y + CHANNEL / 2, hall.y + 800 + WALL)):
    p.block('Rooms/Hall/Front', HX, HX + 220, y0, y1, HALL_Z - 60, TOP + 60)
p.block('Rooms/Hall/Front', HX - 20, HX + 270, PLUG_Y - CHANNEL / 2, PLUG_Y + CHANNEL / 2, HALL_Z - 60, HALL_Z)
p.block('Rooms/Hall/Front', HX + 220, HX + 270, PLUG_Y - 420, PLUG_Y + 420, HALL_Z + 400, TOP + 60)
p.block('Rooms/Hall/Front', HX - 40, HX + 270, PLUG_Y - 420, PLUG_Y + 420, TOP, TOP + 61)
for i, y in enumerate((PLUG_Y - CHANNEL / 2 - 26, PLUG_Y + CHANNEL / 2 + 26)):                  # the rails it goes up on, on both sides of its shaft
    p.block('Rooms/Hall/Rails', HX - 22, HX + 4, y - 24, y + 24, HALL_Z, TOP - 60 * i, collide=False)
    for k in range(17):
        p.block('Rooms/Hall/Rails', HX - 29, HX - 20, y - 16, y + 16, HALL_Z + 26 + 52 * k, HALL_Z + 46 + 52 * k, collide=False)
for y0, y1 in ((hall.y - 800, PLUG_Y - 460), (PLUG_Y + 460, hall.y + 800)):
    dress_wall('Rooms/Hall', (HX, y0), (HX, y1), HALL_Z, HALL_Z, HALL_HIGH, 180, 'n')
    dress_foot('Rooms/Hall', (HX, y0), (HX, y1), HALL_Z, HALL_Z, 180)

# Two movers, one carried by the other. Each lever moves one, so the order doesn't matter. The first one is a small block inside the plug
carriage = p.mover('Seam_Plug_Carriage', 'SM_Block', PLUG_X + 100, PLUG_Y, HALL_Z + 160, (0, 0, PLUG_HALF), PLUG_SPEED, sounds='weight', scale=(0.4, 0.4, 0.4), acceleration=22.0,
                   loop_sound='Scrape_Loop', start_sound='Structure_Groan_3', stop_sound='Block_Set', sound_radius=5000.0)
plug = p.mover('Door_Plug', 'SM_Seam_Plug', PLUG_X, PLUG_Y, HALL_Z + 2, (0, 0, PLUG_REST), PLUG_SPEED, sounds='weight', acceleration=22.0,
               loop_sound='Scrape_Loop', start_sound='Structure_Groan_5', stop_sound='Block_Set', sound_radius=5000.0)
p.attach(plug, carriage)

for i, side in ((1, -1), (2, 1)):           # three lamps beside the plug for every lever
    p.light_row(f'Seam_Row_{i}', [(HX - 30, PLUG_Y + side * (330 + 40 * (k % 2)), HALL_Z + 150 + 170 * k, 180) for k in range(4)], length=130, high=0.55, interval=0.55,
                thud=True, max_lights=1, light_intensity=9.0, light_radius=1500.0)
p.wall_lamp('Plug', HX - 30, PLUG_Y - 420, HALL_Z + 580, 180, 6, 1200, 90, gap=6, high=0.6)          # one that never went out
# What lifts it: two ropes out of its head, and from the beam above it a red line along the walls to each lever
for i, y in enumerate((PLUG_Y - 95, PLUG_Y + 95)):
    p.attach(p.single(f'Seam_Plug_Rope_{i}', 'SM_Cable', PLUG_X + 100, y, HALL_Z + 330, 0, 90, scale=((TOP - HALL_Z - 300) / 1000, 1.0, 1.0), material='M_Builders_Primer'), plug)
LINE = HALL_Z + 705
p.block('Rooms/Hall/Lines', HX - 48, HX - 6, PLUG_Y - 236, PLUG_Y + 236, LINE - 20, LINE + 22, False)
for y in (PLUG_Y - 95, PLUG_Y + 95):
    p.block('Rooms/Hall/Lines', HX - 62, HX - 2, y - 26, y + 26, LINE - 34, LINE + 36, False)
for sign, window in ((-1, WINDOW_1), (1, WINDOW_2)):
    side = hall.y + sign * 762                          # the walls with the windows, y of the line on them
    line = [(HX - 34, PLUG_Y + sign * 230, LINE), (HX - 34, side, LINE), (8916, side, LINE), (8916, side, window + 199), (8886, side + sign * 40, window + 199), (8886, side + sign * 195, window + 199)]
    for a, b in zip(line, line[1:]):
        long, flat = math.dist(a, b), math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(long / 900))
        for i in range(n):
            q = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
            for d in (0, 13):
                p.add('Rooms/Hall/Lines', 'SM_Cable', q[0], q[1], q[2] + d, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(long / n / 1000, 0.62, 0.62))
        for i in range(1, int(long // 230)):            # what holds it
            q = [a[k] + (b[k] - a[k]) * i * 230 / long for k in range(3)]
            on_side = abs(b[0] - a[0]) > 1 or abs(b[2] - a[2]) > 1
            x0, x1, y0, y1 = (q[0] - 6, q[0] + 6, *sorted((q[1] - sign * 8, q[1] + sign * 38))) if on_side else (q[0] - 8, q[0] + 34, q[1] - 6, q[1] + 6)
            p.block('Rooms/Hall/Lines', x0, x1, y0, y1, q[2] - 10, q[2] + 23, False)

for a, side, size in ((250, 'l', 0.1), (900, 'l', 0.12), (300, 'r', 0.11), (960, 'r', 0.1), (-500, 'b', 0.12)):         # above the doors and windows
    grown('Rooms/Hall/Mass', hall, side, a, size, HALL_HIGH + 20 - 5200 * size, 0.9)
for x, y, s in ((8330, 1180, 1.0), (8360, -170, 0.85), (9660, 1160, 0.9)):
    p.add('Rooms/Hall/Columns', 'SM_Seam_Columns', x, y, HALL_Z, yaw=r.uniform(0, 360), scale=(s, s, HALL_HIGH / 520), collide=True)
for x, y, s in ((8600, 300, 0.24), (9250, 900, 0.3), (9100, 60, 0.2)):
    p.add('Rooms/Hall/Grown', 'SM_Hanging_C', x, y, TOP + 10, yaw=r.uniform(0, 360), scale=(s, s, s * 0.32))
for x0, y0, x1, y1, z in ((8210, 250, 9790, 1000, TOP - 90), (8210, 900, 9790, 120, TOP - 160), (8900, -290, 8650, 1290, TOP - 40)):       # beams that nobody planned
    p.turned('Rooms/Hall/Beams', (x0 + x1) / 2, (y0 + y1) / 2, z, math.dist((x0, y0), (x1, y1)), r.uniform(50, 90), r.uniform(50, 90), math.degrees(math.atan2(y1 - y0, x1 - x0)), r.uniform(-1.5, 1.5),
             collide=False)

pipe('Rooms/Hall/Pipes', (hall.x + 2, 1010, TOP - 330), (HX + 2, 1130, TOP - 260), 0.85)          # what came through here before
pipe('Rooms/Hall/Pipes', (hall.x + 2, 1170, TOP - 420), (9700, hall.y + 798, TOP - 380), 0.5)
p.thread('Seam')                                                                                    # the line everything hangs on, docs/spoilers/REASON.md: the new mass has grown over it
for x, y, s, k in ((9310, 262, 0.15, 0.105), (8590, 706, 0.11, 0.088), (9640, 34, 0.12, 0.10)):
    p.add('Rooms/Hall/Grown', 'SM_Hanging_C', x, y, TOP + 10, yaw=37 * s * 10, scale=(s, s, k))
machine('Hall', HX - 1, PLUG_Y - 560, HALL_Z + 330, 180, 200, phase=0.4)                         # lays the wall beside the plug, as if there was all the time in the world

# The windows of both levers, with a sill that says where to go down
LEVER_1, LEVER_2 = window_1.plane('l', 330), window_2.plane('r', 330)
p.lever('Lever_Seam_1', *LEVER_1, WINDOW_1 + 125, window_1.out('l'), [(L('Seam_Row_1'), ACT.POWER_ON, 0.2), (L('Seam_Plug_Carriage'), ACT.MOVE_TO_END, 1.4)])
p.lever('Lever_Seam_2', *LEVER_2, WINDOW_2 + 125, window_2.out('r'), [(L('Seam_Row_2'), ACT.POWER_ON, 0.2), (L('Door_Plug'), ACT.MOVE_TO_END, 1.4)])
for cell, side, at in ((window_1, 'l', 330), (window_2, 'r', 330)):                             # a flat plate behind each lever, bare of growth
    x, y = cell.plane(side, at)
    c, s = rp.direction(cell.out(side))
    p.turned(f'{cell.group}/Plate', x - 12 * c, y - 12 * s, cell.z + 200, 22, 110, 150, cell.out(side), collide=False)
dim('Window_1', window_1, 'l', 330, up=236, color=place_lib.WARM, trail=True, reach=600, intensity=5, length=70)
dim('Window_2', window_2, 'r', 330, up=236, color=place_lib.WARM, trail=True, reach=600, intensity=5, length=70)
dim('Below_2', hall, 'r', 450, up=175, intensity=3.5, length=60, radius=1100)                    # under the second window: the floor in front of it looked like a drop
for cell in (window_1, window_2):                                                               # half of a railing. Where it is missing one gets down
    edge = 459
    a, b = cell.at(edge - 8, -250), cell.at(edge - 8, -70)
    p.rail(f'{cell.group}/Rail', *a, *b, cell.z)
    lintel = cell.at(edge + 2, 0)
    p.turned(f'{cell.group}/Lintel', *lintel, cell.z + 300, 60, 560, 44, cell.yaw, collide=False)

# --- 7. The chasm --------------------------------------------------------------------------------------------------------------------

for x0, x1, y0, y1 in ((CX0 - WALL, CX0, CY0 - WALL, CY1 + WALL), (CX1, CX1 + WALL, CY0 - WALL, CY1 + WALL), (CX0, CX1, CY0 - WALL, CY0), (CX0, CX1, CY1, CY1 + WALL)):
    p.block('Rooms/Chasm/Deep', x0, x1, y0, y1, CHASM_LOW, CZ + 1)
p.block('Rooms/Chasm/Deep', CX0 - WALL, CX1 + WALL, CY0 - WALL, CY1 + WALL, CHASM_LOW - 60, CHASM_LOW)
EDGE_IN, EDGE_OUT = 9010.0, 9010.0 - GAP                # the bridge: what is left on both sides
for x0, x1, name in ((EDGE_IN, CX1 + 30, 'In'), (CX0 - 30, EDGE_OUT, 'Out')):
    p.block('Rooms/Chasm/Bridge', x0, x1, CROSS - 85, CROSS + 85, CZ - 60, CZ)
    dress_flat('Rooms/Chasm', 'SM_Seam_Slabs', (x0, CROSS), (x1, CROSS), CZ, CZ, 166, 200)
    wall, tip = (CX1, x0 + 60) if name == 'In' else (CX0, x1 - 60)
    p.turned('Rooms/Chasm/Struts', (wall + tip) / 2, CROSS, CZ - 170, math.dist((wall, 0), (tip, 240)), 60, 46, 0 if name == 'In' else 180, 180 / math.pi * math.atan2(-240, abs(wall - tip)), collide=False)
    p.block('Rooms/Chasm/Bridge', min(tip, tip), max(tip, tip) + 1.5, CROSS - 60, CROSS + 60, CZ - 74, CZ - 59, collide=False)
for x, y, w, z0, z1 in ((9150, CROSS + 95, 60, -48, -8), (8700, CROSS - 100, 70, -56, -12)):       # broken edges
    p.turned('Rooms/Chasm/Bridge', x, y, CZ + z1, w, w * 0.8, z1 - z0, r.uniform(-25, 25), collide=False)
for x, y, size in ((8490, -3790, 1.5), (9290, -3560, 1.7), (8560, -2440, 1.2), (9240, -2560, 1.4)):         # what stands down there, up to the ceiling
    p.add('Rooms/Chasm/Columns', 'SM_Seam_Columns', x, y, CZ + CHASM_HIGH - 520 * 3.0, yaw=r.uniform(0, 360), scale=(size * 0.8, size * 0.8, 3.0))
# One looks down past the bridge at things in four depths, each a little paler: old pipes, the machine that still lays the wall, a bridge nobody crosses any more, and a lamp at the bottom
LAYS = -520.0                               # height of the machine. Its stretch of the wall has to stay even
for i in range(44):                         # the walls below
    side, z = i % 4, r.uniform(CHASM_LOW + 100, CZ - 260)
    x, y = {0: (CX0, r.uniform(CY0, CY1)), 1: (CX1, r.uniform(CY0, CY1)), 2: (r.uniform(CX0, CX1), CY0), 3: (r.uniform(CX0, CX1), CY1)}[side]
    wide, high = r.uniform(80, 240), r.uniform(120, 420)
    if side != 2 or not LAYS - 60 < z and z - high < LAYS + 460:
        p.turned('Rooms/Chasm/Deep', x, y, z, wide, r.uniform(60, 200), high, r.uniform(-12, 12), r.uniform(-5, 5), collide=False)
pipe('Rooms/Chasm/Pipes', (CX0 + 2, -3390, -170), (CX1 - 2, -3640, -240), 0.62)
pipe('Rooms/Chasm/Pipes', (CX0 + 2, -3560, -1130), (CX1 - 2, -3300, -1190), 0.8)
pipe('Rooms/Chasm/Pipes', (8900, CROSS + 230, -420), (9060, CY1 - 2, -380), 0.5)
p.add('Rooms/Chasm/Old', 'SM_Walkway', CX0, -3660, -905, roll=9, pitch=-2)
for (x0, y0), (x1, y1), z, thick in (((CX0, -2700), (CX1, -2500), -560, 80), ((CX0, -3200), (9100, CY0), -760, 60), ((8700, CY0), (CX1, -3250), -1240, 90), ((8600, CY1), (CX1, -3000), -1380, 100),
                                     ((CX0, -3300), (9000, CY0), -1520, 80)):
    p.turned('Rooms/Chasm/Deep', (x0 + x1) / 2, (y0 + y1) / 2, z, math.dist((x0, y0), (x1, y1)) + 60, thick, thick * 0.8, math.degrees(math.atan2(y1 - y0, x1 - x0)), r.uniform(-4, 4), collide=False)
machine('Chasm', 9120, CY0 + 1, LAYS, 90, 520, phase=0.5, lamp=26, radius=1100)
p.wall_lamp('Chasm_Low', CX0 + 40, -3700, -1560, 0, 60, 1700, 130, color=COLD, high=0.8)
p.haze('Seam_Chasm', 8900, -3400, -1450, 520, 700, 620, (0.020, 0.029, 0.041), top=-0.5)
p.fall_zone('Fall_Seam_Chasm', CX0 - 20, CX1 + 20, CY0 - 20, CY1 + 20, CHASM_LOW - 60, CZ - 40, (CX1 + 120, CROSS, CZ), 180)

# --- 8. The columns, and what hums -------------------------------------------------------------------------------------------------------

p.sphere('Sphere_Hum', *columns.plane('f', 100), columns.z, columns.out('f'), view=columns.yaw + 90)
for u, v, s in ((260, -330, 1.0), (520, -420, 1.25), (330, 375, 1.1), (700, 215, 0.9), (760, -260, 0.8), (1090, -430, 1.2), (1060, 420, 0.9), (150, 480, 0.9), (120, -480, 1.1)):
    p.add('Rooms/Columns/Columns', 'SM_Seam_Columns', *columns.at(u, v), columns.z, yaw=r.uniform(0, 360), scale=(s, s, 640 / 520), collide=True)
for u, v, size in ((420, -470, 150), (980, -480, 140), (200, 400, 120)):       # none in front of the way on
    lump('Rooms/Columns/Mass', *columns.at(u, v), columns.z - 30, size, collide=True)
HUM = columns.at(560, 550)
p.single('Seam_Hummer_1', 'SM_Seam_Hummer', *HUM, columns.z, columns.out('r'), only_seen=False)
p.single('Seam_Hummer_2', 'SM_Seam_Hummer', *window_2.plane('r', 120), WINDOW_2, window_2.out('r'), only_seen=False)
veins_along('Hum_1', 1, first=0)
# What hums begins at the sign in the fork, so one can also see where it leads: along the wall above the sign and out through the door on the right
back = lambda side, a, off, up: (*(q + off * w for q, w in zip(ear.plane(side, a), rp.direction(ear.out(side)))), ear.z + up)
veins([back('f', -30, 14, 226), back('f', 206, 24, 262)], ear.out('f'))
veins([back('r', 420, 24, 262), back('r', 270, 24, 246)], ear.out('r'))
veins_along('Hum_2', 1)
for cell, side, a, b, up in ((ear, 'r', 60, 200, 214), (columns, 'r', 20, 540, 262), (columns, 'r', 580, 800, 262), (window_2, 'r', 60, 250, 262)):
    (x0, y0), (x1, y1) = cell.plane(side, a), cell.plane(side, b)
    veins([(x0, y0, cell.z + up), (x1, y1, cell.z + up)], cell.out(side))
dim('Columns_1', columns, 'l', 430, up=300, intensity=4.5, length=60, radius=1000)
(x0, y0), (x1, y1) = columns.at(945, 652), columns.at(880, 60)           # out of the way on falls light, across the floor and onto the columns on the other side
p.wall_lamp('Columns_2', x0, y0, columns.z + 178, columns.yaw + 180, 10.8, 620, 90, gap=3, high=0.6, color=place_lib.COLD)          # one sees it through the door
p.spot('Seam_Columns_Way', *columns.at(900, 700), columns.z + 215, (x1, y1, columns.z), 110, 1700, 34, 8, shadows=False, color=place_lib.COLD)
machine('Columns', *columns.plane('f', -120), columns.z + 330, columns.out('f'), -330, phase=0.3)          # still at work above the sphere
pipe('Rooms/Columns/Pipes', (*columns.plane('l', 640), columns.z + 430), (*columns.plane('f', 330), columns.z + 520), 0.62)
pipe('Rooms/Columns/Pipes', (*columns.plane('l', 330), columns.z + 560), (*columns.plane('r', 700), columns.z + 520), 0.5)

# --- 9. Behind the plug, and up ---------------------------------------------------------------------------------------------------------------

p.sphere('Sphere_Plug', *behind.plane('r', 330), HALL_Z, behind.out('r'), view=0, touch=340)
SX, SY = stairs.at(250, -210)
p.add('Rooms/Stairs/Steps', 'SM_Stair', SX, SY, stairs.z, yaw=0, collide=True)
p.add('Rooms/Stairs/Steps', 'SM_Stair', SX + 800, stairs.at(0, 180)[1], stairs.z + 500, yaw=180, collide=True)
stairs.solid(1050, 1300 + 10, -420 - 10, 420 + 10, 460, 500)
stairs.solid(-10, 250, -10, 430, 960, 1000)
for u0, u1, v0, v1, z in ((1062, 1090, -400, 400, 462), (222, 240, 10, 410, 962)):               # beams below the landings
    stairs.solid(u0, u1, v0, v1, z - 40, z, collide=False)
p.rail('Rooms/Stairs/Rail', *stairs.at(1056, -60), *stairs.at(1056, 30), stairs.z + 500)
p.rail('Rooms/Stairs/Rail', *stairs.at(6, -4), *stairs.at(245, -4), stairs.z + 1000)
p.rail('Rooms/Stairs/Rail', *stairs.at(244, 0), *stairs.at(244, 32), stairs.z + 1000)
p.rail('Rooms/Stairs/Rail', *stairs.at(244, 328), *stairs.at(244, 416), stairs.z + 1000)
p.rail('Rooms/Stairs/Rail', *stairs.at(1056, 328), *stairs.at(1056, 416), stairs.z + 500)
p.rail('Rooms/Stairs/Rail', *stairs.at(1056, -416), *stairs.at(1056, -358), stairs.z + 500)
for u, v, size in ((690, -10, 0.105), (610, 30, 0.07), (800, -30, 0.075)):                       # the mass comes down between the flights
    p.add('Rooms/Stairs/Mass', 'SM_Hanging_B', *stairs.at(u, v), stairs.z + stairs.high + 10, yaw=90 + r.uniform(-6, 6), scale=(size, size, size * 0.62))           # and ends above the line from the top of the stairs to the hole
dim('', stairs, 'f', 230, up=750, length=60)
dim('Stairs_2', stairs, 'b', 330, up=1240, intensity=3.5)
dim('Stairs_3', stairs, 'r', 820, up=330, intensity=6, length=60, radius=1100)          # under the second flight: from below its steps stand in front of a lit wall

# 9b. A hole in the wall over the first flight, and behind it the light of the builders. It begins to close when one comes to the stairs: stone after stone slides in from the side, and with
# the last one it is dark. Then the machine takes its lamp and drives on. Nothing depends on it
HOLE_X, HOLE_Y, HOLE_Z = stairs.x + stairs.long, stairs.at(0, SHUT[0])[1], stairs.z + SHUT[3]
OUT = 'Rooms/Outside'
outside('Shut', HOLE_X + WALL, 17400, 1300, 3560, HOLE_Z - 900, HOLE_Z + 1500, HOLE_Z + 300, ((15900, HOLE_Z + 820), (16700, HOLE_Z + 420), (16300, HOLE_Z + 1180)))
z0 = HOLE_Z - 700
SHELF = (HOLE_X + WALL + 4, HOLE_X + WALL + 4 + 0.6 * STONE[0])         # the stones run on it, close behind the wall
wait = HOLE_Y + 400                                     # where they stand before
p.block(f'{OUT}/Iron', SHELF[0], SHELF[1] + 40, HOLE_Y - 200, wait + 200, HOLE_Z - 24, HOLE_Z - 2, False)
for y in (HOLE_Y - 196, HOLE_Y + 197, wait + 192):
    p.block(f'{OUT}/Red', SHELF[1] + 18, SHELF[1] + 34, y - 8, y + 8, z0, HOLE_Z + ROWS * STONE[2] + 90, False)
for k in range(ROWS + 1):
    p.block(f'{OUT}/Red', SHELF[1] + 8, SHELF[1] + 16, HOLE_Y - 204, wait + 200, HOLE_Z + k * STONE[2] + 1, HOLE_Z + k * STONE[2] + 9, False)
p.block(CLIP, HOLE_X - 14, HOLE_X + WALL, HOLE_Y - SHUT[1] / 2, HOLE_Y + SHUT[1] / 2, HOLE_Z, HOLE_Z + SHUT[2])       # nobody gets between the stones
SHUTS = []
for k in range(ROWS):
    label = f'Seam_Shut_{k + 1}'
    p.mover(label, 'SM_Builders_Stone', sum(SHELF) / 2, wait, HOLE_Z - 2 + STONE[2] * (k + 1), (0, HOLE_Y - wait, 0), ROW_SPEED, sounds=None, scale=(0.6, 1.24, 1.0), acceleration=40.0,
            loop_sound='Scrape_Loop' if k % 2 == 0 else 'None', loop_volume=0.6, start_sound='None', stop_sound='Stone_Set' if k < ROWS - 1 else 'Block_Set', sound_radius=9000.0)      # heard at the foot of the stairs, 20 m away
    SHUTS.append((L(label), 1.0 + ROW_LAG * k))
SHUT_TIME = SHUTS[-1][1] + abs(HOLE_Y - wait) / ROW_SPEED + ROW_SPEED / 40
lamp_at = (15250.0, HOLE_Y + 70, HOLE_Z + 560)
lamp = p.mover('Seam_Shut_Lamp', 'SM_Builders_Lamp', *lamp_at, (0, 700, 0), 90, yaw=180, sounds=None, acceleration=30.0, hide_at_end=True, loop_sound='Weight_Loop', loop_volume=0.6,
               start_sound='Chain_Tighten', stop_sound='None', sound_radius=6000.0)
p.attach(p.single('Seam_Shut_Beam', 'SM_Builders_Dust', *lamp_at, 180, -26, scale=(0.27, 0.34, 0.34), folder='Effects'), lamp)
p.block(f'{OUT}/Iron', lamp_at[0] - 9, lamp_at[0] + 9, 1310, 3550, lamp_at[2] + 86, lamp_at[2] + 104, False)              # what it runs on
p.attach(p.spot('Seam_Shut_Light', lamp_at[0] - 12, lamp_at[1], lamp_at[2], (HOLE_X, HOLE_Y, HOLE_Z + 270), 260, 2600, 42, 16, True, WHITE), lamp)
rows = [(label, ACT.MOVE_TO_END, delay) for label, delay in SHUTS] + [(L('Seam_Shut_Lamp'), ACT.MOVE_TO_END, SHUT_TIME + 0.5)]
p.trigger('Seam_Shut_Start', 12700, 13060, 1880, 2380, 250, 760, rows)
# Effects that still wait are not saved. So whoever quits on the stairs and comes back finds the rest of the stones coming on the way out
p.trigger('Seam_Shut_Rest', 13440, 13700, 3300, 3560, 1400, 1760, [(label, action, 0) for label, action, _ in rows])

# The wall with the exit, thick enough to take the door
door = p.door('Seam_Door', EXIT[0] - 30, EXIT[1], EXIT[2], 0, areas=['seam', 'builders'], stays=True)
door.get_editor_property('moving_mesh').set_material(0, place_lib.lib.load_asset(f'{place_lib.KIT}/M_Metal'))         # bare steel, not one more ochre panel
p.block('Rooms/Last/Solid', EXIT[0] - 60, EXIT[0], 5700, 6300, EXIT[2] + 340, EXIT[2] + 560)
for i, y in enumerate((-137, 137)):          # its frame is still straight, the only thing here that is
    p.block('Rooms/Last/Frame', EXIT[0] - 84, EXIT[0] - 50, EXIT[1] + y - 21, EXIT[1] + y + 21, EXIT[2], EXIT[2] + 262 + 42 * i, collide=False)
p.block('Rooms/Last/Frame', EXIT[0] - 90, EXIT[0] - 50, EXIT[1] - 166, EXIT[1] + 116, EXIT[2] + 258, EXIT[2] + 298, collide=False)
dim('Exit', last, 'f', 0, up=312, color=place_lib.WARM, trail=True, reach=900, intensity=7, length=110)

# 9c. The window on the way: a shaft in which new stones are carried up, close behind the wall. One hears the chains from the top of the stairs
VX, VY, VZ = outlook.x + 210, outlook.y + 240, outlook.z   # its plane, its middle, and the floor in front of it
z0, z1 = VZ + 85, VZ + 235
for side in (-1, 1):                                    # the same dark frame as around the other one
    p.block('Rooms/Dead_3/Frame', VX + 6, VX + 59, *sorted((VY + side * 212, VY + side * 206)), z0 - 2, z1 + 2, collide=False)
    p.block('Rooms/Dead_3/Frame', VX - 14, VX + 8, *sorted((VY + side * 206.5, VY + side * 232)), z0 - 24, z1 + 24, collide=False)
for low, high in ((z0 - 3, z0 + 3), (z1 - 3, z1 + 3)):
    p.block('Rooms/Dead_3/Frame', VX + 6, VX + 59, VY - 210, VY + 210, low, high, collide=False)
for low, high in ((z0 - 23, z0 + 2.5), (z1 - 2.5, z1 + 23)):
    p.block('Rooms/Dead_3/Frame', VX - 13.5, VX + 7.5, VY - 231, VY + 231, low, high, collide=False)
p.block(CLIP, VX + 4, VX + 44, VY - 210, VY + 210, z0, z1)
x0, y0, y1, deep, up = VX + WALL, 3760.0, 5160.0, VZ - 1150, VZ + 1150
outside('Window', x0, 18050, y0, y1, deep, up, VZ + 160, ((16500, VZ + 560), (17300, VZ + 330), (16900, VZ - 260)))
LIFT_X, LIFT_Y, LIFT_BACK = x0 + 235, VY - 70, y0 + 370                     # up in front of the window, and down at the far side, free of the shelves
for y in (LIFT_Y - 176, LIFT_Y + 176):
    p.block(f'{OUT}/Red', LIFT_X - 8, LIFT_X + 8, y - 6, y + 6, deep, up, False)
for x, y in ((15990, 4130), (16110, 5060)):
    p.block(f'{OUT}/Iron', x, x + 40, y, y + 40, deep, up, False)
p.add(f'{OUT}/Chain', 'SM_Cable', LIFT_X, LIFT_Y, deep, pitch=90, scale=((up - deep) / 1000, 1.4, 1.4))
p.carriers('Seam_Stones', 'SM_Builders_Stone', [(LIFT_X, LIFT_Y, deep + 60), (LIFT_X, LIFT_Y, up - 60), (LIFT_X, LIFT_BACK, up - 60), (LIFT_X, LIFT_BACK, deep + 60)], 10, 55.0, corner_radius=60.0, start_time=6.0,
           lamp_mesh=p.mesh('SM_Builders_Grab'))
p.single('Seam_Shaft_Lamp', 'SM_Builders_Lamp', 16500, 4300, VZ + 480, 215, -70)
p.single('Seam_Shaft_Beam', 'SM_Builders_Dust', 16500, 4300, VZ + 480, 215, -70, scale=(0.6, 0.45, 0.45), folder='Effects')
p.spot('Seam_Shaft_Light', x0 + 330, VY, VZ + 330, (outlook.x - 60, VY, VZ + 40), 46, 1300, 30, 12, False)

# --- 10. What there is to see at the end of the wrong ways ------------------------------------------------------------------------------------------

# 1: a place to sleep, half of it is wall now
for u in (330, 560):
    for v in (-236, -160):
        x, y = dead_1.at(u, v)
        p.turned('Rooms/Dead_1/Bunk', x, y, dead_1.z + 168, 5, 5, 168, dead_1.yaw, collide=False)
for z in (42, 132):
    dead_1.solid(326, 640, -240, -157, z - 5, z, 'Rooms/Dead_1/Bunk', z < 50)
    dead_1.solid(326, 640, -243, -238, z, z + 14, 'Rooms/Dead_1/Bunk', False)
for a, wide, deep in ((-150, 0.75, 0.8), (30, 0.85, 0.82), (170, 0.7, 0.82)):
    mass('Rooms/Dead_1/Mass', dead_1, 'f', a, wide, deep)
dead_1.solid(520, 660, -250, 250, 0, 268, CLIP)
p.rows('Things', rp.thing('SM_Chair_Wood_Broken', *dead_1.at(480, 60), dead_1.z, dead_1.yaw + 150))
dim('Dead_1', dead_1, 'r', 380, up=196, color=place_lib.WARM, trail=True, reach=600, intensity=3.5, length=50)

# 2: a stair into the ceiling
p.add('Rooms/Dead_2/Steps', 'SM_Stair', *dead_2.at(260, 0), dead_2.z, yaw=dead_2.yaw, collide=True)
for a, size, deep in ((-120, 0.095, 1.5), (60, 0.1, 1.9), (170, 0.085, 1.4)):
    grown('Rooms/Dead_2/Mass', dead_2, 'f', a, size, 560 - 5200 * size, deep)
for u, v in ((640, -90), (700, 80), (790, 0)):
    p.add('Rooms/Dead_2/Mass', 'SM_Hanging_C', *dead_2.at(u, v), dead_2.z + 530, yaw=dead_2.yaw + 90, scale=(0.13, 0.13, 0.05))
dead_2.solid(610, 640, -220, 220, 0, 520, CLIP)
dim('Dead_2', dead_2, 'l', 420, up=430, intensity=5, length=60, radius=1000)

# Of the ear: a hole into which it drips
HX0, HX1, HY = 330.0, 640.0, 190.0          # of the hole, in its own directions
for u0, u1, v0, v1 in ((-WALL, HX0, -340, 340), (HX1, 740, -340, 340), (HX0, HX1, -340, -HY), (HX0, HX1, HY, 340)):
    dead_ear.solid(u0, u1, v0, v1, -60, 0)
    dead_ear.solid(u0 if u0 > 0 else HX0 - 30, u1 if u1 < 700 else HX1 + 30, v0 if v0 > -300 else -HY - 30, v1 if v1 < 300 else HY + 30, -760, -58)
dead_ear.solid(HX0 - 30, HX1 + 30, -HY - 30, HY + 30, -800, -760)
dress_flat('Rooms/Dead_Ear', 'SM_Seam_Slabs', dead_ear.at(0, 0), dead_ear.at(HX0 - 8, 0), dead_ear.z, dead_ear.z, 600, 200)
for a, b in (((HX0 - 12, -HY - 10), (HX0 - 12, HY + 10)), ((HX0 - 12, -HY - 10), (HX1 + 12, -HY - 10)), ((HX0 - 12, HY + 10), (HX1 + 12, HY + 10)), ((HX1 + 12, -HY - 10), (HX1 + 12, HY + 10))):
    p.rail('Rooms/Dead_Ear/Rail', *dead_ear.at(*a), *dead_ear.at(*b), dead_ear.z)
p.single('Seam_Drops', 'SM_Drops', *dead_ear.at(485, 0), dead_ear.z + 400, scale=(0.7, 0.7, 0.19))
x, y = dead_ear.at(HX1 - 20, 0)
p.wall_lamp('Dead_Ear', x, y, dead_ear.z - 330, dead_ear.yaw + 180, 5, 1000, 70, color=COLD, high=0.5)

# 3: the slit. Behind it lies the rift in which blocks go by
c0, c1 = 0, SLIT[0]
for y in (-126, 128):
    p.block('Rooms/Dead_3/Bars', 18935, 18941, c1 + y - 3, c1 + y + 3, dead_3.z + SLIT[1] - 6, dead_3.z + SLIT[2] + 6, collide=False)
p.block(CLIP, 18920, 18960, c1 - 150, c1 + 150, dead_3.z + SLIT[1] - 6, dead_3.z + SLIT[2] + 6)
z0, z1 = dead_3.z + SLIT[1], dead_3.z + SLIT[2]
for side in (-1, 1):                                    # a frame of nearly black steel. One's own lamp leaves it dark, and what lies behind is the bright thing
    p.block('Rooms/Dead_3/Frame', 18908, 18999, *sorted((c1 + side * 152, c1 + side * 146)), z0 - 2, z1 + 2, collide=False)
    p.block('Rooms/Dead_3/Frame', 18890, 18912, *sorted((c1 + side * 146.5, c1 + side * 172)), z0 - 24, z1 + 24, collide=False)
for low, high in ((z0 - 3, z0 + 3), (z1 - 3, z1 + 3)):
    p.block('Rooms/Dead_3/Frame', 18908, 18999, c1 - 150, c1 + 150, low, high, collide=False)
for low, high in ((z0 - 23, z0 + 2.5), (z1 - 2.5, z1 + 23)):
    p.block('Rooms/Dead_3/Frame', 18890.5, 18911.5, c1 - 171, c1 + 171, low, high, collide=False)

# --- 11. Faint lights, for whoever comes without a lamp ----------------------------------------------------------------------------------------------------

dim_way('In', 'In', 3, 0.5, 1)
dim_way('Fork_1', 'To_Room', 1, 0.75, 1)
dim_way('', 'To_Room', 3, 0.5, -1)
dim_way('To_Hall', 'To_Hall', 1, 0.35, -1, intensity=5, length=80)      # the goal in the room before it
dim_way('', 'To_Hall', 3, 0.5, 1)
dim_way('Fork_2', 'Arm_1b', 1, 0.75, 1)
dim_way('Arm_1', 'Arm_1c', 3, 0.5, -1)
dim_way('', 'Arm_1c', 5, 0.5, -1)
dim_way('Ear', 'Hum_1', 1, 0.45, -1, intensity=7, length=80)           # brighter and longer than the others: whoever plays without sound has only this and the cables
dim_way('', 'Hum_1', 3, 0.5, -1)
dim_way('Hum', 'Hum_2', 3, 0.5, -1)
dim_way('', 'Hum_2', 5, 0.5, -1)
dim_way('', 'Out_1', 2, 0.5, 1)
dim_way('', 'Out_2a', 2, 0.5, 1)
dim_way('Fork_3', 'Out_3', 1, 0.75, -1)
dim_way('', 'In', 1, 0.5, 1, dead=True)
dim_way('', 'Out_2b', 1, 0.5, 1, dead=True)

# --- 12. Sound, zones --------------------------------------------------------------------------------------------------------------------------------------

p.sound('Seam_Layer_1', 'Layer_Loop', 2500, 1200, 200, 0.45, 6000, 0.9)
p.sound('Seam_Layer_2', 'Layer_Loop', 13500, 3000, 900, 0.45, 7000, 0.85)
p.sound('Seam_Hall', 'Cavern_Loop', 9000, 500, HALL_Z + 400, 0.4, 2200, 0.7)
p.sound('Seam_Pound', 'Pound_Loop', 18600, 7000, 2100, 0.5, 6500, 0.7)          # what builds behind the wall, louder the closer one gets
p.sound('Seam_Chasm', 'Wind_Loop', 8900, CROSS, -300, 0.4, 1500, 0.7)
hum = [(ALL_WAYS['Hum_1'][2], 0.5, 1100), ((*HUM, columns.z + 100), 0.9, 2300), (ALL_WAYS['Hum_2'][5], 0.45, 1000), ((*window_2.plane('r', 120), WINDOW_2 + 100), 0.9, 1700)]
for i, ((x, y, z), volume, radius) in enumerate(hum):
    p.sound(f'Seam_Hum_{i}', 'Hum_Loop', x, y, z + 100, volume, radius, 0.8 + 0.04 * i)
p.link(p.sound('Seam_Shut', 'Works_Loop', HOLE_X + 500, HOLE_Y, HOLE_Z + 200, 0.8, 6000, 0.9, open_at_start=True, closed_volume=0.2), door=SHUTS[-1][0])        # heard before one sees the hole, and dull behind the wall afterwards
p.sound('Seam_Shaft', 'Chains_Loop', VX + 250, VY, VZ + 150, 0.8, 2400, 0.9)                    # from the top of the stairs on, louder with every step
p.sound('Seam_Drips', 'Drips_Loop', *dead_ear.at(485, 0), dead_ear.z, 0.8, 1200)

p.here(-200, 8200, -1500, 4700, -300, 1000, 'seam in')
p.here(8160, 10080, -400, 1400, 0, 1300, 'seam hall')
p.here(6900, 12950, -3960, -399, -2000, 1200, 'seam arm 1')
p.here(4700, 12000, 1399, 7000, -900, 1200, 'seam arm 2')
p.here(10080, 19400, -390, 8400, 0, 2700, 'seam out')
p.mood('Seam', -50, 19000, -4000, 10000, -2000, 5000, blend=4.0)
p.reflection('Seam_Room', *room.at(400, 0), room.z + 200, 650)
p.reflection('Seam_Hall', 9000, 500, HALL_Z + 350, 1300)
p.reflection('Seam_Columns', *columns.at(600, 0), columns.z + 250, 900)
p.reflection('Seam_Stairs', *stairs.at(650, 0), stairs.z + 700, 1000)

# --- 13. Route ------------------------------------------------------------------------------------------------------------------------------------------------


def inside(cell, u, v):
    p.go('walk', *cell.at(u, v), cell.z)


def look(name, yaw, pitch=0.0):
    p.go('shot', name, yaw, pitch)


p.go('walk', 200, 0, 0)
p.go('lamp', 1)
inside(entry, 330, -60)
look('01_SpareLamp', -90, -12)
inside(entry, 560, 60)
walk_along('In')
inside(fork_1, 60, 0)
look('02_Fork', 15)
inside(fork_1, 290, 0)
walk_along('To_Room')
inside(room, 60, 0)
look('03_RoomWithoutHalf', -14, 4)
inside(room, 440, -90)
p.go('expect', 'Sphere_Seam')
inside(room, 780, 0)
walk_along('To_Hall')
inside(hall, 120, 0)
look('04_Plug', 0, 10)
inside(hall, 1150, -550)
walk_along('Arm_1a')
inside(fork_2, 60, 0)
inside(fork_2, 290, 0)
walk_along('Arm_1b')
p.go('walk', 9080, CROSS - 20, CZ)
look('05_Chasm', 222, -36)
p.go('jump', EDGE_IN + 28, CROSS, EDGE_OUT - 90, CROSS, CZ)
p.go('walk', 8480, CROSS, CZ)
walk_along('Arm_1c')
inside(window_1, 160, 60)
inside(window_1, 330, -150)
p.go('use', 'Lever_Seam_1')
inside(window_1, 360, 60)
p.go('sleep', 2.5)
look('06_HalfWay', 48, -6)
p.go('wait', 'Seam_Plug_Carriage', 1)
p.go('jump', *window_1.at(435, 100), *window_1.at(590, 100), HALL_Z)
p.go('walk', 9100, 200, HALL_Z)
inside(hall, 1150, 0)
inside(hall, 1150, 560)
walk_along('Arm_2a')
inside(ear, 60, 0)
look('07_NoArrow', 85)
look('07b_RightWay', 175)
look('07c_WrongWay', -5)
inside(ear, 290, 0)
walk_along('Hum_1')
inside(columns, 60, 0)
look('08_Columns', 158, 3)
inside(columns, 480, 40)
inside(columns, 900, 80)
p.go('expect', 'Sphere_Hum')
inside(columns, 900, 400)
walk_along('Hum_2')
inside(window_2, 160, -60)
inside(window_2, 330, 150)
p.go('use', 'Lever_Seam_2')
inside(window_2, 360, -60)
p.go('sleep', 2.5)
look('09_PlugOpens', -46, -4)
p.go('wait', 'Door_Plug', 1)
p.go('jump', *window_2.at(435, 60), *window_2.at(590, 60), HALL_Z)
p.go('walk', 9200, 700, HALL_Z)
inside(hall, 1450, 0)
p.go('walk', 9950, 500, HALL_Z)
inside(behind, 330, 60)
p.go('expect', 'Sphere_Plug')
look('10_BackToTheHall', 180, 8)
inside(behind, 560, 100)
walk_along('Out_1')
inside(stairs, 130, -210)
look('11_Stairwell', 12, 32)
p.go('walk', SX + 900, SY, stairs.z + 500)
look('11a_ItCloses', 0, 20)
p.go('walk', SX + 900, stairs.at(0, 180)[1], stairs.z + 500)
inside_top = stairs.at(125, 180)
p.go('walk', SX - 100, inside_top[1], stairs.z + 1000)
for k in range(ROWS):
    p.go('wait', f'Seam_Shut_{k + 1}', 1)
look('11b_Closed', -17, -11)
p.go('walk', *stairs.at(125, 340), stairs.z + 1000)
walk_along('Out_2a')
inside(outlook, 60, 0)
inside(outlook, 240, 60)
look('11c_StonesGoUp', 0, 1)
inside(outlook, 560, 0)
walk_along('Out_2b')
inside(fork_3, 60, 0)
inside(fork_3, 290, 0)
walk_along('Wrong_3')                       # one of the wrong ways, for its picture
inside(dead_3, 60, 0)
inside(dead_3, 500, 0)
look('12_Slit', 0, 2)
inside(dead_3, 60, 0)
walk_along('Wrong_3', back=True)
inside(fork_3, 290, 0)
walk_along('Out_3')
inside(last, 100, 0)
look('13_Door', 0, 3)
inside(last, 480, 0)
p.go('wait', 'Seam_Door', 1)
p.go('walk', EXIT[0] - 20, EXIT[1], EXIT[2])

p.bench('490_SeamPassage', *ALL_WAYS['In'][4][:2], ALL_WAYS['In'][4][2] + 165, 70, 0)
p.bench('491_SeamRoom', *room.at(60, 0), room.z + 165, -14, 4)
p.bench('492_SeamHall', *hall.at(120, 0), HALL_Z + 165, 0, 10)
p.bench('493_SeamColumns', *columns.at(60, 0), columns.z + 165, 150, 6)
p.bench('494_SeamStairs', *stairs.at(130, -210), stairs.z + 165, 12, 32)
p.bench('495_SeamWindow', *outlook.at(240, 60), outlook.z + 165, 0, 1)
RESULT = p.finish()
build_kit_builders.paint(p, PAINT)
