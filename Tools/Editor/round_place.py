"""Where the pieces of build_kit_round.py go: rooms, shafts, ledges, stairs and curved ways for the map scripts. Plain Python, units are cm.

    import round_place as rp
    door, frame = rp.door(25, 90)                                       # a normal door in a round wall, at 90 degrees
    for row in rp.round_room(25, 2000, [door], floor=True) + frame:
        m.add('Hall/Walls', *row)
    for row in rp.ring_ledge(25, 800, 0, 180, gaps=[(80, 100)]):
        m.add('Hall/Ledge', *row)
    for row in rp.ring_ledge_clip(25, 800, 0, 180, gaps=[(80, 100)]):   # what the player leans on, the railings are only to look at
        m.add(map_lib.CLIP, *row)
    way = rp.way((0, 0, 0), 0, (3000, 30), (2500, -20), 4000)           # go 30 m, 30 degrees to the right, 25 m, 20 to the left, 40 m
    for row in rp.curve(way, 'bridge', 30):
        m.add('Bridge', *row)

Every function returns rows (mesh, x, y, z, yaw, pitch, scale, collide) for `m.add(group, *row)`. Radii are the numbers in the names of the
meshes, in meters: 6, 12, 25 or 60. Angles are world yaws in degrees seen from the middle: 0 is +X, 90 is +Y. `x, y, z` is the middle of the
circle on the floor. "In" is the inside of a round shaft, "Out" the outside of a cylinder.

Meshes. R = 6, 12, 25, 60. "Wall" as origin: on the wall surface in the middle of the arc, +X points out of the wall (In: to the middle of the
circle, Out: away from it). All pieces of one circle share the same x, y and yaw there. "Path" as origin: the piece starts at the origin, goes
along +X and turns to the right (+Y). For a turn to the left, place it at its other end with yaw = heading there + 180. curve() does that.
C = has collision.

    mesh                              origin and direction                          size                                                       C
    SM_Wall_In_6, _12, _25_A/B, _60_A/B   Wall, z 0 is the lower edge               15 deg, 1000 high, relief 20/30/45/45 cm deep, 100 thick    yes, out to the relief
    SM_Wall_Out_... (same names)      Wall                                          the same                                                    yes
    SM_Wall_In_R_Plain, _Out_R_Plain  Wall, scale in Z only                         5/2.5/1.25/0.625 deg, 100 high, no relief, 100 thick        yes
    SM_Ledge_In_R, SM_Ledge_Out_R     Wall, z 0 is the walking surface              15 deg, 300 wide from the wall, 40 thick, corbels to -125   yes
    SM_Rail_In_R, SM_Rail_Out_R       as the ledge                                  15 deg, 8 cm inside the free edge, 110 high, bars only      no
    SM_Rail_In_R_Short, _Out_R_Short  as the ledge                                  5/5/2.5/1.25 deg                                            no
    SM_Rail_Post                      its foot                                      110 high. The functions put one at least every 2 m          no
    SM_Ramp_In_25, SM_Rail_Ramp_In_25 Wall, z 0 is the low end                      as SM_Ledge_In_25, rises 50 per piece towards -Y            yes / no
    SM_Dome_6, _12, _25               Wall, z 0 is the top of the wall              15 deg of a dome, 0.4 R high, 60 thick                      yes, rough
    SM_Bend_10, _15, _30, _45         Path, z 0 is the floor                        corridor 240 x 260, turns around a circle of 360            yes
    SM_Bend_10_Wide ... _45_Wide      Path                                          corridor 400 x 360, circle of 600                           yes
    SM_Floor_Bend_10 ... [_Wide]      Path                                          only the floor, 40 thick, 240 / 400 wide                    yes
    SM_Rail_Bend_10 ... [_Wide]       Path                                          bars on both sides of it, 8 cm inside the edges             no
    SM_Vault_4                        Path, straight                                barrel vault, 300 wide, 320 high, 400 long                  yes
    SM_Vault_Bend_15                  Path                                          the same, 15 deg around a circle of 600                     yes
    SM_Walkway_Curve_30, _80 [_Open]  Path, as SM_Walkway                           10 deg around 30 / 80 m, 400 wide, _Open without railing    yes
    SM_Truss_Curve_30, _80            Path, as SM_Truss: 220 below the walkway      10 deg, 300 x 300                                           yes
    SM_Track, SM_Track_Curve_30, _80  Path, z 0 is the bed one walks on             1000 straight, 10 deg. 320 wide, rails 18 high              yes
    SM_Arch_6, _12, _30               middle of the floor, spans Y, seen from +-X   clear 600/1200/3000 wide, 450/850/1900 high, 60/110/240 deep   yes
    SM_Buttress                       foot of a wall, +X out of it                  reaches 1158 out and 1078 up, 236 wide, passage 860 x 900   yes
    SM_Portal                         middle of the sill, +X out of the wall        clear 238 x 289 for a door of 240 x 290, round, 490 wide, x -60 to 40   yes
    SM_Gate_Round                     middle of the floor, passage along X          round opening 1200 wide, 1080 high, floor 720 wide, 248 deep. The ring is 1528 wide, from z -284 to 1244   yes
    SM_Tank                           middle of the bottom                          radius 1000 (ribs to 1018), 2000 high, cone to 2070. Ladder at yaw 20 from 3.4 m up, pipe at yaw 160, both reach out to 1110   yes
    SM_BigPipe_Straight, _Bend_30, _Bend_90   Path, z 0 is the floor inside         inner radius 200, axis at z 150, outside -62 to 362. 1000 long, circle of 400   yes
    SM_BigPipe_End                    Path, the mouth is at +X                      150 long, open                                              yes
    SM_BigPipe_Saddle                 as the pipe that lies on it                   78 along X, 500 wide, stands at z -171                      yes
    SM_Spiral_Stair, _Stair_Quarter   middle of the column, starts at +X            360 / 90 deg, rises 400 / 100 with growing yaw, radius 70 to 300   yes, ramp
    SM_Spiral_Landing                 the same                                      60 deg, level                                               yes
    SM_Spiral_Rail, _Rail_Flat        the same                                      30 deg, rises 33.3 / 0                                      yes
    SM_Corner_In_1, _3                the inner corner, free space at +X +Y         fills it with a hollow of 100 / 300, 1000 high              yes
    SM_Corner_Out_1, _3               the tip of the outer corner, body at -X -Y    round corner of 100 / 300, 1000 high                        yes
    SM_Pilaster_Round                 foot at the wall, +X out of it                half column, radius 60, 1000 high                           yes
    SM_Slab_Edge_Round                upper edge of a slab, +X outwards             400 along Y, 40 thick, 20 out                               yes
    SM_Slab_Corner_Round              middle of the circle, top at z 0              quarter disc, radius 300, 40 thick, towards +X +Y           yes
    SM_Lamp_Bracket                   the wall, +X out of it                        arm of 100, scale it in X only                              no
    SM_Lamp_Cage + _Glow or _Dead     back plate, light towards +X                  32 wide, 17 deep. At the end of a bracket: pitch -90        no

    Things, build_kit_things.py. Origin on the floor in the middle, front at +X, all with one yaw. thing() adds the parts of other materials.
    SM_Stool 45 high, SM_Armchair, SM_Table_Folding 74 high, SM_Chair_Wood, SM_Chair_Wood_Tipped, SM_Chair_Wood_Broken, SM_Bucket_Tall,
    SM_Bucket_Dented, SM_Jerrycan, SM_Kettle, SM_Plate, SM_Thermos, SM_Blankets, SM_Boots, SM_Hose_Coil, SM_Toolbox, SM_Toolbox_Open, SM_Cart,
    SM_Crate_Wood, SM_Crate_Plastic, SM_Candle, SM_Stones, SM_Books, SM_Radio, SM_Paper_Boat: stand on z 0
    SM_Broom: leans against a wall at x = 0, stands on z 0 at x 36.      SM_Coat: origin at the wall 170 above the floor, +X out of it
    SM_Hammock: along X between the hooks, hangs down 75. SM_Hammock_Hook: the wall, +X out of it. The rope lies 6 in front of the wall, so the hooks go
    to x -156 with yaw 0 and x 156 with yaw 180, at the z of the hammock
    SM_Fishing_Pole: the edge of a floor, +X over the depth, line 40 m down.    SM_Notches: on a wall, +X out of it, 62 wide, 12 high
    Collision (C): stool, armchair, table, chairs, cart, crates, jerrycan, toolboxes, buckets, blankets, radio, stones. The rest has none.
"""
import math
import random

# --- Numbers that build_kit_round.py uses as well ------------------------------

ARC = 15.0                                      # degrees of one piece of a circle
RADII = (6, 12, 25, 60)
FACETS = {6: 3, 12: 4, 25: 6, 60: 12}           # flat faces per piece
PLAIN = {6: 3, 12: 6, 25: 12, 60: 24}           # plain wall pieces per 15 degrees, each 52 to 65 cm wide. Openings can only end between two of them
RAIL_PARTS = {6: 3, 12: 3, 25: 6, 60: 12}       # short railings per 15 degrees
RELIEF = {6: 20.0, 12: 30.0, 25: 45.0, 60: 45.0}
PANEL = 1000.0                                  # height of a wall piece
LEDGE, THICK, RAIL_INSET = 300.0, 40.0, 8.0
DOME = 0.4                                      # height of a dome, times its radius
RAMP_RADIUS, RAMP_RISE = 25, 50.0

BENDS = (10, 15, 30, 45)
CORRIDOR = {'': (240.0, 260.0, 360.0), '_Wide': (400.0, 360.0, 600.0)}      # width, height, radius of the middle line
VAULT_WIDTH, VAULT_HIGH, VAULT_RADIUS, VAULT_LONG, VAULT_BEND = 300.0, 320.0, 600.0, 400.0, 15
WAY_RADII, WAY_BEND = (30, 80), 10
TRUSS_DOWN = 220.0
PIPE_RADIUS, PIPE_SHELL, PIPE_AXIS, PIPE_TURN, PIPE_BENDS = 200.0, 12.0, 150.0, 400.0, (30, 90)

SPIRAL_IN, SPIRAL_OUT, SPIRAL_TURN, SPIRAL_STEPS = 70.0, 300.0, 400.0, 24
SPIRAL_RAIL, SPIRAL_LANDING = 30, 60

PORTAL_BACK, PORTAL_FRONT, PORTAL_RADIUS, PORTAL_HIGH = -60.0, 40.0, 235.0, 145.0

BLOCK = 'SM_Block'
CLIP_THICK, RAIL_HIGH = 10.0, 110.0


# --- Basics ----------------------------------------------------------------------

def direction(angle):
    return math.cos(math.radians(angle)), math.sin(math.radians(angle))


def wrapped(angle):
    """The same angle from -180 to 180."""
    angle = math.fmod(angle, 360.0)
    return angle - 360.0 if angle > 180.0 else angle + 360.0 if angle <= -180.0 else angle


def known_radius(radius):
    """6, 12, 25 or 60. Centimeters are fine too."""
    for r in RADII:
        if abs(radius - r) < 1e-6 or abs(radius - 100 * r) < 1e-4:
            return r
    raise ValueError(f'There are only pieces for the radii {RADII} (meters), not for {radius}')


def on_wall(name, radius, angle, x=0.0, y=0.0, z=0.0, side='In', scale=(1, 1, 1), collide=True, out=0.0):
    """One piece whose origin is at the round wall, for example a ledge, a lamp or SM_Portal. `out`: how far in front of the wall."""
    if side not in ('In', 'Out'):
        raise ValueError(f"side is 'In' or 'Out', not {side}")
    c, s = direction(angle)
    r = 100.0 * known_radius(radius) + (-out if side == 'In' else out)
    return name, x + r * c, y + r * s, z, wrapped(angle + 180.0 if side == 'In' else angle), 0.0, scale, collide


def box(x, y, z, length, width, height, yaw=0.0, pitch=0.0, collide=True):
    """SM_Block by the middle of its top."""
    c, s = direction(yaw)
    p, q = direction(pitch)
    return BLOCK, x + q * c * height / 2, y + q * s * height / 2, z - p * height / 2, wrapped(yaw), pitch, (length / 100, width / 100, height / 100), collide


# --- Round rooms ------------------------------------------------------------------

def snapped(radius, first, last):
    """The opening that round_room() really makes for angles from `first` to `last`. It gets a little wider, never narrower."""
    fine = ARC / PLAIN[known_radius(radius)]
    a, b = math.floor(first / fine + 1e-6), math.ceil(last / fine - 1e-6)
    return a * fine, max(b, a + 1) * fine


def door(radius, angle, z=0.0, x=0.0, y=0.0, base=0.0, side='In', width=240.0, height=290.0):
    """A door opening in a round wall as close to `angle` as the pieces allow, and its round frame.
    Returns ((from, to, z0, z1) for round_room(), rows with SM_Portal). `z` is counted from the floor of the room, which is at `base`.
    The middle of the door is at (from + to) / 2."""
    r = known_radius(radius)
    fine = ARC / PLAIN[r]
    n = math.ceil(math.degrees(2 * math.asin((width + 4) / 2 / (100.0 * r))) / fine - 1e-6)
    middle = (round(angle / fine) if n % 2 == 0 else math.floor(angle / fine) + 0.5) * fine
    # On a tight curve the wall comes forward beside the door and would swallow the frame
    deep = 100.0 * r - math.sqrt((100.0 * r) ** 2 - PORTAL_RADIUS ** 2)
    out = max(0.0, deep - 22.0) if side == 'In' else 0.0
    return (middle - n * fine / 2, middle + n * fine / 2, z, z + height), [on_wall('SM_Portal', r, middle, x, y, base + z, side, out=out)]


def free_parts(low, high, holes):
    """What is left of low to high without the holes."""
    parts, at = [], low
    for a, b in sorted(holes):
        if min(a, high) > at + 1.0:
            parts.append((at, min(a, high)))
        at = max(at, b)
    if high > at + 1.0:
        parts.append((at, high))
    return parts


def sand_wall(k, wide, tall, skin=1.0):
    """The panel for column `k` of a wall at the planet and its scale: (mesh, scale). `wide`, `tall`: its size in cm. `skin`: how deep it is, 1 is 45."""
    if wide < 640:                              # half a wide one would be two slabs that are far too slim
        return 'SM_Wall_Sand_Narrow_A', (1.4 * skin, wide / 500, tall / 1000)
    return wall_name('sand', k, 0), (skin, wide / 1000, tall / 1000)


def wall_name(style, k, i, low=None, radius=None, shift=0, solid=False, side='In'):
    """The panel for column `k` and row `i` (0 is the lowest) of a wall with an own look, see STYLES. `radius`: 25 and so on, None is a flat one of 10 x 10 m.
    `low`: with traces of water, by itself the lowest row. `solid`: there is something right behind it, so nothing that one looks into. Side by side or above each other there are never two of the same, except for the columns with pipes."""
    low = i == 0 if low is None else low
    k += shift
    size = '' if radius is None else f'In_{radius}_'
    if style == 'water':
        if radius == 6:
            return f'SM_Wall_In_6_Water_{"B" if k % 4 == 0 else "D" if (k + 3 * i) % 12 in (2, 7) else "AC"[(k + k // 4 + i) % 2]}'
        letter = 'D' if k % 8 == 0 and not solid else 'E' if k % 8 == 5 and low else 'ABC'[(2 * k + i) % 3]
        return f'SM_Wall_{size}Water_{"Low_" if low and radius != 60 else ""}{letter}'
    if style == 'iron':                         # every other column is braced
        kind = (k // 2 + 2 * i) % 5
        return f'SM_Wall_{size}Iron_{"B" if k % 2 == 0 else "C" if kind == 1 and not solid else "D" if kind == 3 and i else "A"}'
    if style == 'shaft':                        # every third column is fluted from top to bottom, and now and then a field was never closed
        return f'SM_Wall_{side}_{radius}_Shaft_{"B" if k % 3 == 0 else "C" if (5 * k + 3 * i) % 11 == 4 and not solid else "A"}'
    if style == 'sand':                         # the joints run through from top to bottom
        return f'SM_Wall_Sand_{"ABAC"[k % 4]}'
    raise ValueError(f'There is no style {style}')


# and the radii that have it. build_kit_walls_<style>.py
STYLES = {'water': (6, 25, 60), 'iron': (25,), 'sand': (), 'shaft': (12,)}


def round_room(radius, height, openings=(), x=0.0, y=0.0, z=0.0, side='In', floor=False, roof=None, seed=1, sectors=range(24), style=None):
    """The wall all around. `openings`: (angle from, angle to, z0, z1), heights from the floor. They end at the next border between two plain
    pieces, see snapped(). A panel of 15 degrees that an opening cuts is replaced by plain pieces around it.
    `height`: the panels are 10 m high and get scaled to fit, so 20 % more or less than whole tens is best.
    `floor`: a square block below, wider than the room. `roof`: 'flat' or 'dome' (not for 60 m). `sectors`: numbers from 0 to 23, for a part of the
    circle, sector k goes from 15 k to 15 k + 15 degrees. `style`: panels with an own look, see STYLES. Everything else stays where it is."""
    r = known_radius(radius)
    if style and ((side != 'In' and style != 'shaft') or r not in STYLES[style]):
        raise ValueError(f'There are no {style} walls for {side} {r}')
    rng = random.Random(seed)
    steps = PLAIN[r]
    fine, whole = ARC / steps, 24 * steps
    rows_up = max(1, round(height / PANEL))
    high = height / rows_up
    holes = []
    for first, last, z0, z1 in openings:
        a, b = snapped(r, first, last)
        holes.append((round(a / fine), min(round((b - a) / fine), whole), max(z0, 0.0), min(z1, height)))

    def over(index):
        """Heights of the openings in a column of plain pieces."""
        return [(z0, z1) for a, n, z0, z1 in holes if (index - a) % whole < n]

    # Columns with pipes from top to bottom belong where nothing cuts them
    busy = [any(over(i) for i in range(k * steps, (k + 1) * steps)) for k in range(24)]
    shift = min(range(8), key=lambda s: (sum(busy[k] for k in range(24) if (k + s) % 8 == 0), (s + round(7 * seed)) % 8))
    rows = []
    for k in sectors:
        columns = [over(i) for i in range(k * steps, (k + 1) * steps)]
        cut = [any(z0 < (i + 1) * high - 1 and z1 > i * high + 1 for column in columns for z0, z1 in column) for i in range(rows_up)]
        i = 0
        while i < rows_up:
            if not cut[i]:
                kind = f'_{rng.choice("AB")}' if r >= 25 else ''
                name = wall_name(style, k, i, radius=r, shift=shift, side=side) if style else f'SM_Wall_{side}_{r}{kind}'
                rows.append(on_wall(name, r, (k + 0.5) * ARC, x, y, z + i * high, side, (1, 1, high / PANEL)))
                i += 1
                continue
            end = i
            while end < rows_up and cut[end]:
                end += 1
            for n, column in enumerate(columns):
                for z0, z1 in free_parts(i * high, end * high, column):
                    rows.append(on_wall(f'SM_Wall_{side}_{r}_Plain', r, (k * steps + n + 0.5) * fine, x, y, z + z0, side, (1, 1, (z1 - z0) / 100)))
            i = end
    wide = 200.0 * r + 210
    if floor:
        rows.append(box(x, y, z, wide, wide, 100))
    if roof == 'flat':
        rows.append(box(x, y, z + height + 100, wide, wide, 100))
    elif roof == 'dome':
        rows += [on_wall(f'SM_Dome_{r}', r, (k + 0.5) * ARC, x, y, z + height) for k in sectors]
    return rows


def rail_radius(radius, side='In'):
    """Where the railing of a ledge stands, in cm from the middle."""
    r = 100.0 * known_radius(radius)
    return r - LEDGE + RAIL_INSET if side == 'In' else r + LEDGE - RAIL_INSET


def rail_runs(radius, first, last, gaps=()):
    """Parts of a ledge with a railing: (from, to) in degrees. The gaps end at the next border between two short railings."""
    fine = ARC / RAIL_PARTS[known_radius(radius)]
    total = round((last - first) / fine)
    whole = round(360 / fine)
    there = [True] * total
    for a, b in gaps:
        low, count = math.floor((a - first) / fine + 1e-6), math.ceil((b - first) / fine - 1e-6) - math.floor((a - first) / fine + 1e-6)
        for i in range(total):
            if (i - low) % whole < count:
                there[i] = False
    runs, i = [], 0
    while i < total:
        if there[i]:
            end = i
            while end < total and there[end]:
                end += 1
            runs.append((i, end))
            i = end
        i += 1
    if len(runs) > 1 and total == whole and runs[0][0] == 0 and runs[-1][1] == total:      # goes on over the start of the circle
        runs = [(runs[-1][0], total + runs[0][1])] + runs[1:-1]
    return [(first + a * fine, first + b * fine) for a, b in runs]


def posts(radius, first, last, x=0.0, y=0.0, z=0.0, rise=0.0, most=200.0):
    """Posts of a curved railing. `radius` in cm. `rise`: from the first to the last."""
    length = radius * math.radians(last - first)
    n = max(1, math.ceil(length / most))
    ring = abs(last - first - 360.0) < 1e-6
    inset = 0.0 if ring else math.degrees(3.0 / radius)          # the last one stands under the end of the bars, not behind it
    rows = []
    for i in range(n if ring else n + 1):
        angle = first + inset + (last - first - 2 * inset) * i / n
        c, s = direction(angle)
        rows.append(('SM_Rail_Post', x + radius * c, y + radius * s, z + rise * (angle - first) / (last - first), wrapped(angle), 0.0, (1, 1, 1), False))
    return rows


def ring_ledge(radius, z, first, last, gaps=(), x=0.0, y=0.0, side='In', rail=True):
    """A ledge along a round wall from angle `first` to `last`, a multiple of 15 degrees long. `gaps`: (from, to) without railing, for bridges and
    drops. The railing is only to look at, ring_ledge_clip() with the same arguments gives the invisible walls."""
    r = known_radius(radius)
    n = round((last - first) / ARC)
    if n < 1 or abs(first + n * ARC - last) > 1e-6:
        raise ValueError(f'A ledge is a multiple of {ARC:.0f} degrees long, not {last - first}')
    rows = [on_wall(f'SM_Ledge_{side}_{r}', r, first + (i + 0.5) * ARC, x, y, z, side) for i in range(n)]
    if rail:
        fine = ARC / RAIL_PARTS[r]
        for a, b in rail_runs(r, first, last, gaps):
            at = a
            while at < b - 1e-6:
                long = b - at > ARC - 1e-6
                step = ARC if long else fine
                rows.append(on_wall(f'SM_Rail_{side}_{r}{"" if long else "_Short"}', r, at + step / 2, x, y, z, side, collide=False))
                at += step
            rows += posts(rail_radius(r, side), a, b, x, y, z)
    return rows


def clip_arc(radius, z, first, last, x=0.0, y=0.0, height=RAIL_HIGH, rise=0.0, thick=CLIP_THICK, step=None):
    """Invisible walls along an arc, rows for the group map_lib.CLIP. `radius` in cm. `rise`: from `first` to `last`, for ramps."""
    span = last - first
    if step is None:                            # the middle of a flat box is at most 1.5 cm away from the arc
        step = min(15.0, math.degrees(2 * math.acos(1 - 1.5 / radius)))
    n = max(1, math.ceil(span / step - 1e-6))
    half = math.radians(span / n / 2)
    flat = 2 * (radius + thick / 2) * math.sin(half)            # as long as its outer side, so there is no gap
    rows = []
    for i in range(n):
        angle = first + span * (i + 0.5) / n
        c, s = direction(angle)
        r = radius * math.cos(half)
        pitch = math.degrees(math.atan2(rise / n, flat))
        rows.append(box(x + r * c, y + r * s, z + rise * (i + 0.5) / n + height, flat / math.cos(math.radians(pitch)), thick, height, angle + 90, pitch))
    return rows


def ring_ledge_clip(radius, z, first, last, gaps=(), x=0.0, y=0.0, side='In'):
    """The invisible walls that belong to ring_ledge()."""
    return [row for a, b in rail_runs(radius, first, last, gaps) for row in clip_arc(rail_radius(radius, side), z, a, b, x, y)]


def round_shaft(radius, height, openings=(), ledges=(), x=0.0, y=0.0, z=0.0, seed=1):
    """A round shaft without floor and roof. `ledges`: (z, from, to) or (z, from, to, gaps). Heights are counted from `z`."""
    rows = round_room(radius, height, openings, x, y, z, seed=seed)
    for ledge in ledges:
        up, first, last, gaps = (*ledge, ())[:4]
        rows += ring_ledge(radius, z + up, first, last, gaps, x, y)
    return rows


def round_shaft_clip(radius, ledges, x=0.0, y=0.0, z=0.0):
    rows = []
    for ledge in ledges:
        up, first, last, gaps = (*ledge, ())[:4]
        rows += ring_ledge_clip(radius, z + up, first, last, gaps, x, y)
    return rows


def ring_ramp(z, first, pieces, x=0.0, y=0.0, gaps=(), rail=True):
    """A ramp up along the inside of a shaft of 25 m, 15 degrees and 50 cm per piece, with growing angle. Ends at first + 15 * pieces."""
    rows = []
    for i in range(pieces):
        angle, up = first + (i + 0.5) * ARC, z + i * RAMP_RISE
        rows.append(on_wall('SM_Ramp_In_25', RAMP_RADIUS, angle, x, y, up))
        if rail and not any(a < angle < b for a, b in gaps):
            rows.append(on_wall('SM_Rail_Ramp_In_25', RAMP_RADIUS, angle, x, y, up, collide=False))
            rows += posts(rail_radius(RAMP_RADIUS), angle - ARC / 2, angle + ARC / 2, x, y, up, RAMP_RISE)[0 if i == 0 else 1:]
    return rows


def ring_ramp_clip(z, first, pieces, x=0.0, y=0.0, gaps=()):
    rows = []
    for i in range(pieces):
        a = first + i * ARC
        if not any(low < a + ARC / 2 < high for low, high in gaps):
            rows += clip_arc(rail_radius(RAMP_RADIUS), z + i * RAMP_RISE, a, a + ARC, x, y, rise=RAMP_RISE)
    return rows


def spiral(x, y, z, yaw, height, landings=(), rail=True):
    """A stair around a column, up with growing yaw. It starts at the line from the column towards `yaw`. `height`: whole meters.
    `landings`: (height, open): a level part of 60 degrees at that height, open means without railing, so a bridge can end there.
    Returns (rows, yaw at the end). The railings have their own collision."""
    if abs(height / 100 - round(height / 100)) > 1e-6:
        raise ValueError(f'A spiral stair rises by whole meters, not {height}')
    rows, angle, up = [], yaw, 0.0

    def piece(name, turn, collide=True):
        rows.append((name, x, y, z + turn[1], wrapped(turn[0]), 0.0, (1, 1, 1), collide))

    for stop, is_open in [*sorted(landings), (height, None)]:
        while up < stop - 1:
            whole = stop - up > SPIRAL_TURN - 1
            piece('SM_Spiral_Stair' if whole else 'SM_Spiral_Stair_Quarter', (angle, up))
            turn, rise = (360, SPIRAL_TURN) if whole else (90, SPIRAL_TURN / 4)
            if rail:
                for i in range(turn // SPIRAL_RAIL):
                    piece('SM_Spiral_Rail', (angle + i * SPIRAL_RAIL, up + SPIRAL_TURN * i * SPIRAL_RAIL / 360))
            angle, up = angle + turn, up + rise
        if is_open is not None:
            piece('SM_Spiral_Landing', (angle, up))
            if rail and not is_open:
                for i in range(SPIRAL_LANDING // SPIRAL_RAIL):
                    piece('SM_Spiral_Rail_Flat', (angle + i * SPIRAL_RAIL, up))
            angle += SPIRAL_LANDING
    return rows, wrapped(angle)


# --- Ways that follow a line of points ----------------------------------------------

# kind: (allowed radii in cm, angles of the pieces, may slope)
KINDS = {
    'corridor': ((CORRIDOR[''][2],), BENDS, False), 'corridor_wide': ((CORRIDOR['_Wide'][2],), BENDS, False),
    'floor': ((CORRIDOR[''][2],), BENDS, True), 'floor_wide': ((CORRIDOR['_Wide'][2],), BENDS, True),
    'vault': ((VAULT_RADIUS,), (VAULT_BEND,), False), 'pipe': ((PIPE_TURN,), PIPE_BENDS, False),
    'bridge': (tuple(100.0 * r for r in WAY_RADII), (WAY_BEND,), True), 'track': (tuple(100.0 * r for r in WAY_RADII), (WAY_BEND,), True),
}


def way(start, yaw, *legs):
    """Corner points for curve(). A leg is (length, turn at its end) or (length, turn, rise), the last one can be just a length.
    Lengths go from corner to corner. Turns are in degrees, positive to the right."""
    points, heading = [tuple(start) if len(start) == 3 else (*start, 0.0)], yaw
    for leg in legs:
        length, turn, rise = (*leg, 0.0, 0.0)[:3] if isinstance(leg, (tuple, list)) else (leg, 0.0, 0.0)
        c, s = direction(heading)
        x, y, z = points[-1]
        points.append((x + length * c, y + length * s, z + rise))
        heading += turn
    return points


def split_angle(angle, pieces):
    """The fewest pieces that make up an angle, or None."""
    whole = round(angle)
    if abs(angle - whole) > 0.02:
        return None
    best = {0: ()}
    for a in range(1, whole + 1):
        found = [(*best[a - p], p) for p in pieces if a - p in best]
        if found:
            best[a] = min(found, key=len)
    return sorted(best[whole], reverse=True) if whole in best else None


def layout(points, kind, radius=None):
    """The line of a way as a list of ('go', start, end, heading) and ('turn', start, heading, angle, end), with points (x, y, z)."""
    if kind not in KINDS:
        raise ValueError(f'{kind} is not one of {", ".join(KINDS)}')
    radii, pieces, slopes = KINDS[kind]
    r = radii[0] if radius is None else radius * 100.0 if radius < 100 else float(radius)
    if r not in radii:
        raise ValueError(f'{kind} turns around {", ".join(f"{v / 100:g}" for v in radii)} m, not {r / 100:g} m')
    p = [(*q, 0.0)[:3] for q in points]
    n = len(p) - 1
    heading = [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(p, p[1:])]
    turn = [0.0] + [wrapped(b - a) for a, b in zip(heading, heading[1:])] + [0.0]
    cut = [r * math.tan(math.radians(abs(t) / 2)) if abs(t) > 0.02 else 0.0 for t in turn]       # how much of a leg the bend at a corner takes
    result = []
    for i in range(n):
        c, s = direction(heading[i])
        length = math.dist(p[i][:2], p[i + 1][:2])
        left = length - cut[i] - cut[i + 1]
        if left < -0.05:
            raise ValueError(f'{kind}: leg {i + 1} is {length:.0f} cm long, but its bends need {cut[i] + cut[i + 1]:.0f} cm')
        if abs(p[i + 1][2] - p[i][2]) > 0.01 and not (slopes and left > 1):
            raise ValueError(f'{kind}: leg {i + 1} cannot rise by {p[i + 1][2] - p[i][2]:.0f} cm')
        a = (p[i][0] + c * cut[i], p[i][1] + s * cut[i], p[i][2])
        b = (p[i + 1][0] - c * cut[i + 1], p[i + 1][1] - s * cut[i + 1], p[i + 1][2])
        if left > 0.05:
            result.append(('go', a, b, heading[i]))
        t = turn[i + 1]
        if cut[i + 1]:
            parts = split_angle(abs(t), pieces)
            if not parts:
                near = min((k for k in range(5, 181, 5) if split_angle(k, pieces)), key=lambda k: abs(k - abs(t)))
                raise ValueError(f'{kind}: corner {i + 1} turns by {t:.2f} degrees. The pieces are {pieces}, the closest possible angle is {near}. way() gives exact corners')
            at, h = b, heading[i]
            for part in parts:
                part = math.copysign(part, t)
                end = turned_by(at, h, part, r)
                result.append(('turn', at, h, part, end))
                at, h = end, h + part
    return result, r


def turned_by(start, heading, angle, radius):
    """End of an arc. Positive angles go to the right."""
    side = math.copysign(1.0, angle)
    c, s = direction(heading)
    e, f = direction(heading + angle)
    x, y = start[0] - side * s * radius, start[1] + side * c * radius            # the middle of the circle
    return x + side * f * radius, y - side * e * radius, start[2]


def piece_on_turn(name, start, heading, angle, end, collide=True, dz=0.0):
    """All bends turn to the right. For a turn to the left the same piece starts at the other end."""
    if angle > 0:
        return name, start[0], start[1], start[2] + dz, wrapped(heading), 0.0, (1, 1, 1), collide
    return name, end[0], end[1], end[2] + dz, wrapped(heading + angle + 180.0), 0.0, (1, 1, 1), collide


def pieces_on_leg(name, unit, start, end, heading, collide=True, dz=0.0):
    """Straight pieces of `unit` cm, all a bit longer or shorter so that they fit."""
    flat, rise = math.dist(start[:2], end[:2]), end[2] - start[2]
    length, pitch = math.hypot(flat, rise), math.degrees(math.atan2(rise, flat))
    n = max(1, round(length / unit))
    return [(name, *(start[k] + (end[k] - start[k]) * i / n + (dz if k == 2 else 0.0) for k in range(3)), wrapped(heading), pitch, (length / n / unit, 1, 1), collide)
            for i in range(n)]


def beside(start, end, heading, y, z):
    """A line parallel to a leg: middle, length and pitch."""
    c, s = direction(heading)
    flat, rise = math.dist(start[:2], end[:2]), end[2] - start[2]
    middle = [(start[k] + end[k]) / 2 for k in range(3)]
    return (middle[0] - s * y, middle[1] + c * y, middle[2] + z), math.hypot(flat, rise), math.degrees(math.atan2(rise, flat))


def corridor_leg(start, end, heading, size, ribs):
    """A straight piece of corridor out of blocks. Ribs like those at the ends of SM_Bend_*, about every `ribs` cm."""
    width, high, _ = CORRIDOR[size]
    rows = []
    for y, z, wide, tall in ((0, 0, width + 80, 40), (0, high + 40, width + 80, 40), (-(width + 40) / 2, high, 40, high), ((width + 40) / 2, high, 40, high)):
        (x, w, top), length, _ = beside(start, end, heading, y, z)
        rows.append(box(x, w, top, length, wide, tall, heading))
    length = math.dist(start, end)
    n = round(length / ribs) if ribs else 0
    c, s = direction(heading)
    for i in range(1, n):
        x, y = start[0] + c * length * i / n, start[1] + s * length * i / n
        for side in (-1, 1):
            off = side * (width / 2 - 2.5)
            rows.append(box(x - s * off, y + c * off, start[2] + high - 7, 16, 7, high - 7, heading, collide=False))
        rows.append(box(x, y, start[2] + high + 1, 16, width + 1, 9, heading, collide=False))
    return rows


def rail_leg(start, end, heading, y):
    """A straight railing beside a leg."""
    rows = []
    for h in (38, 74, 110):
        (x, w, z), length, pitch = beside(start, end, heading, y, h)
        rows.append(box(x, w, z, length, 5, 5, heading, pitch, False))
    c, s = direction(heading)
    n = max(1, math.ceil(math.dist(start, end) / 200))
    for i in range(n + 1):
        t = i / n
        rows.append(('SM_Rail_Post', *(start[k] + (end[k] - start[k]) * t + (-s * y, c * y, 0.0)[k] for k in range(3)), wrapped(heading), 0.0, (1, 1, 1), False))
    return rows


def curve(points, kind='bridge', radius=None, rail=True, truss=True, ribs=400.0):
    """A way along corner points, see way(). Kinds:
    'bridge', 'track' (radius 30 or 80 m, turns of 10, 20, 30 ... degrees), 'corridor', 'corridor_wide', 'floor', 'floor_wide' (turns of 10, 15,
    20, 25 ... degrees), 'vault' (15, 30, 45 ...), 'pipe' (30, 60, 90 ...). Bridges, floors and tracks can rise between two corners, bends are level.
    `rail` counts for bridges and floors. A floor needs curve_clip() as well, bridges have their own collision."""
    parts, r = layout(points, kind, radius)
    size = '_Wide' if kind.endswith('_wide') else ''
    big = f'{r / 100:.0f}'
    rows = []
    for part in parts:
        if part[0] == 'go':
            _, a, b, heading = part
            if kind == 'bridge':
                rows += pieces_on_leg('SM_Walkway' if rail else 'SM_Walkway_Open', 1000, a, b, heading)
                if truss:
                    rows += pieces_on_leg('SM_Truss', 1000, a, b, heading, False, -TRUSS_DOWN)
            elif kind == 'track':
                rows += pieces_on_leg('SM_Track', 1000, a, b, heading)
            elif kind == 'vault':
                rows += pieces_on_leg('SM_Vault_4', VAULT_LONG, a, b, heading)
            elif kind == 'pipe':
                rows += pieces_on_leg('SM_BigPipe_Straight', 1000, a, b, heading)
            elif kind.startswith('corridor'):
                rows += corridor_leg(a, b, heading, size, ribs)
            else:
                width = CORRIDOR[size][0]
                (x, y, z), length, pitch = beside(a, b, heading, 0, 0)
                rows.append(box(x, y, z, length, width, THICK, heading, pitch))
                if rail:
                    for side in (-1, 1):
                        rows += rail_leg(a, b, heading, side * (width / 2 - RAIL_INSET))
        else:
            _, a, heading, angle, b = part
            turn = f'{abs(angle):.0f}'
            if kind == 'bridge':
                rows.append(piece_on_turn(f'SM_Walkway_Curve_{big}{"" if rail else "_Open"}', a, heading, angle, b))
                if truss:
                    rows.append(piece_on_turn(f'SM_Truss_Curve_{big}', a, heading, angle, b, False, -TRUSS_DOWN))
            elif kind == 'track':
                rows.append(piece_on_turn(f'SM_Track_Curve_{big}', a, heading, angle, b))
            elif kind == 'vault':
                rows.append(piece_on_turn(f'SM_Vault_Bend_{turn}', a, heading, angle, b))
            elif kind == 'pipe':
                rows.append(piece_on_turn(f'SM_BigPipe_Bend_{turn}', a, heading, angle, b))
            elif kind.startswith('corridor'):
                rows.append(piece_on_turn(f'SM_Bend_{turn}{size}', a, heading, angle, b))
            else:
                rows.append(piece_on_turn(f'SM_Floor_Bend_{turn}{size}', a, heading, angle, b))
                if rail:
                    rows.append(piece_on_turn(f'SM_Rail_Bend_{turn}{size}', a, heading, angle, b, False))
                    rows += bend_posts(a, heading, angle, r, CORRIDOR[size][0] / 2 - RAIL_INSET)
    return rows


def bend_middle(start, heading, angle, radius):
    """Middle of the circle of a turn, and the angle (seen from there) at which it starts."""
    side = math.copysign(1.0, angle)
    c, s = direction(heading)
    return start[0] - side * s * radius, start[1] + side * c * radius, heading - side * 90.0


def bend_posts(start, heading, angle, radius, off):
    x, y, at = bend_middle(start, heading, angle, radius)
    first, last = (at, at + angle) if angle > 0 else (at + angle, at)
    return [row for r in (radius - off, radius + off) for row in posts(r, first, last, x, y, start[2])]


def curve_clip(points, kind='floor', radius=None):
    """Invisible walls for the railings of curve(..., 'floor') and 'floor_wide'."""
    parts, r = layout(points, kind, radius)
    off = CORRIDOR['_Wide' if kind.endswith('_wide') else ''][0] / 2 - RAIL_INSET
    rows = []
    for part in parts:
        if part[0] == 'go':
            _, a, b, heading = part
            for side in (-1, 1):
                (x, y, z), length, pitch = beside(a, b, heading, side * off, RAIL_HIGH)
                rows.append(box(x, y, z, length, CLIP_THICK, RAIL_HIGH, heading, pitch))
        else:
            _, a, heading, angle, _ = part
            x, y, at = bend_middle(a, heading, angle, r)
            first, last = (at, at + angle) if angle > 0 else (at + angle, at)
            for q in (r - off, r + off):
                rows += clip_arc(q, a[2], first, last, x, y)
    return rows


# --- For the automatic walker ---------------------------------------------------------

def arc_points(radius, first, last, z=0.0, x=0.0, y=0.0, step=200.0, rise=0.0):
    """Points (x, y, z) on an arc, about `step` cm apart. `radius` in cm. `last` may be smaller than `first`."""
    n = max(1, math.ceil(max(radius * abs(math.radians(last - first)) / step, abs(last - first) / 20)))
    return [(x + radius * direction(first + (last - first) * i / n)[0], y + radius * direction(first + (last - first) * i / n)[1], z + rise * i / n) for i in range(n + 1)]


def ledge_points(radius, z, first, last, x=0.0, y=0.0, side='In', step=200.0):
    """The same for the middle of the free part of a ledge, between the relief of the wall and the railing."""
    r = known_radius(radius)
    middle = (RELIEF[r] + LEDGE - RAIL_INSET) / 2
    return arc_points(100.0 * r + (-middle if side == 'In' else middle), first, last, z, x, y, step)


def spiral_points(x, y, z, yaw, height, landings=(), radius=195.0, step=120.0):
    """Points for the walker on spiral(...) with the same arguments."""
    points, angle, up = [], yaw, 0.0
    for stop, is_open in [*sorted(landings), (height, None)]:
        turn = 360.0 * (stop - up) / SPIRAL_TURN
        if turn > 0:
            points += arc_points(radius, angle, angle + turn, z + up, x, y, step, stop - up)
        angle, up = angle + turn, stop
        if is_open is not None:
            points += arc_points(radius, angle, angle + SPIRAL_LANDING, z + up, x, y, step)[1:]
            angle += SPIRAL_LANDING
    return points


def curve_points(points, kind='bridge', radius=None, step=200.0):
    """Points along curve(...) with the same arguments. On straight parts only the ends."""
    parts, r = layout(points, kind, radius)
    result = []
    for part in parts:
        if part[0] == 'go':
            found = [part[1], part[2]]
        else:
            _, a, heading, angle, _ = part
            x, y, at = bend_middle(a, heading, angle, r)
            found = arc_points(r, at, at + angle, a[2], x, y, step)
        result += found[1:] if result and math.dist(result[-1], found[0]) < 0.5 else found
    return result


# --- Things ------------------------------------------------------------------------------

# A mesh has one material. These need more than one, all at the same place.
PARTS = {
    'SM_Armchair': ('SM_Armchair_Frame',), 'SM_Table_Folding': ('SM_Table_Folding_Legs',), 'SM_Kettle': ('SM_Kettle_Grip',), 'SM_Plate': ('SM_Plate_Spoon',),
    'SM_Thermos': ('SM_Thermos_Cup',), 'SM_Boots': ('SM_Boots_Soles',), 'SM_Coat': ('SM_Coat_Hook',), 'SM_Cart': ('SM_Cart_Wheels',),
    'SM_Broom': ('SM_Broom_Bristles',), 'SM_Candle': ('SM_Candle_Plate',), 'SM_Books': ('SM_Books_Pages',), 'SM_Radio': ('SM_Radio_Front',),
    'SM_Fishing_Pole': ('SM_Fishing_Line',), 'SM_Hose_Coil': ('SM_Hose_Coil_Ends',), 'SM_Crate_Wood': ('SM_Crate_Wood_Bands',),
    'SM_Bucket_Tall': ('SM_Bucket_Tall_Grip',), 'SM_Toolbox_Open': ('SM_Toolbox_Open_Tools',), 'SM_Lamp_Cage': ('SM_Lamp_Cage_Glow',),
}
SOLID = {'SM_Stool', 'SM_Armchair', 'SM_Table_Folding', 'SM_Chair_Wood', 'SM_Chair_Wood_Tipped', 'SM_Chair_Wood_Broken', 'SM_Cart', 'SM_Crate_Wood', 'SM_Crate_Plastic',
         'SM_Jerrycan', 'SM_Toolbox', 'SM_Toolbox_Open', 'SM_Bucket_Tall', 'SM_Bucket_Dented', 'SM_Blankets', 'SM_Radio', 'SM_Stones'}


def thing(name, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1)):
    """An object with all its parts."""
    return [(part, x, y, z, yaw, pitch, scale, part in SOLID) for part in (name, *PARTS.get(name, ()))]


def bracket_lamp(x, y, z, yaw, reach=60.0, alive=True):
    """A lamp under an arm. x, y, z: where the plate sits on the wall, `yaw` points out of it. Returns (rows, place for the light)."""
    c, s = direction(yaw)
    end = (x + c * reach, y + s * reach, z)
    rows = [('SM_Lamp_Bracket', x, y, z, yaw, 0.0, (reach / 100, 1, 1), False)]
    rows += [(name, end[0], end[1], z - 5, yaw, -90.0, (1, 1, 1), False) for name in ('SM_Lamp_Cage', 'SM_Lamp_Cage_Glow' if alive else 'SM_Lamp_Cage_Dead')]
    return rows, (end[0], end[1], z - 30)


# --- Self test -----------------------------------------------------------------------------

def ends_of(row):
    """Both ends of a piece of a way, for the test."""
    name, x, y, z, yaw, pitch, scale, _ = row
    c, s = direction(yaw)
    p, q = direction(pitch)

    def world(lx, ly, lz=0.0):
        return x + (lx * p - lz * q) * c - ly * s, y + (lx * p - lz * q) * s + ly * c, z + lx * q + lz * p

    last = name.replace('_Wide', '').replace('_Open', '').rsplit('_', 1)[-1]
    if name == BLOCK:
        return [world(-50 * scale[0], 0, 50 * scale[2]), world(50 * scale[0], 0, 50 * scale[2])]
    if name.startswith(('SM_Walkway_Curve', 'SM_Track_Curve')):
        r, angle = 100.0 * float(last), WAY_BEND
    elif name.startswith('SM_Vault_Bend'):
        r, angle = VAULT_RADIUS, float(last)
    elif name.startswith('SM_BigPipe_Bend'):
        r, angle = PIPE_TURN, float(last)
    elif name.startswith(('SM_Bend', 'SM_Floor_Bend')):
        r, angle = CORRIDOR['_Wide' if name.endswith('_Wide') else ''][2], float(last)
    else:
        return [world(0, 0), world({'SM_Vault_4': VAULT_LONG}.get(name, 1000.0) * scale[0], 0)]
    return [world(0, 0), world(r * math.sin(math.radians(angle)), r * (1 - math.cos(math.radians(angle))))]


def self_test():
    worst = 0.0

    def close(a, b, what, limit=0.5):
        nonlocal worst
        off = math.dist(a, b)
        worst = max(worst, off)
        if off > limit:
            raise AssertionError(f'{what}: {off:.2f} cm apart, {a} and {b}')

    # Ways: every end meets exactly one other end, except the first and the last
    turns = {'corridor': (10, -15, 30, -45, 90, 25, -60), 'corridor_wide': (45, -20, 35), 'floor': (15, -30, 40), 'floor_wide': (10, -90, 55), 'vault': (15, -45, 90),
             'pipe': (30, -90, 60), 'bridge': (10, -20, 40), 'track': (30, -10, 20)}
    count = 0
    for kind, angles in turns.items():
        for r in KINDS[kind][0]:
            for yaw in (0, 37.5, 200):
                legs = [(4000 + 700 * i + (6000 if r > 5000 else 0), t, 60 * i if KINDS[kind][2] else 0) for i, t in enumerate(angles)]
                points = way((1500, -700, 300), yaw, *legs, 5000)
                rows = [row for row in curve(points, kind, r / 100, truss=False, rail=kind == 'bridge', ribs=0)]
                if kind.startswith('corridor'):         # of the blocks only the floor
                    rows = [row for row in rows if row[0] != BLOCK or abs(row[6][2] - 0.4) < 1e-6 and row[3] < 300]
                ends = [e for row in rows for e in ends_of(row)]
                free = []
                for i, e in enumerate(ends):
                    near = [k for k in range(len(ends)) if k != i and math.dist(e, ends[k]) < 5]
                    if len(near) == 1:
                        close(e, ends[near[0]], f'{kind} {r}')
                    else:
                        free.append(e)
                if len(free) != 2:
                    raise AssertionError(f'{kind} {r}: {len(free)} free ends')
                for corner in (points[0], points[-1]):
                    close(min(free, key=lambda e: math.dist(e, corner)), corner, f'{kind} {r}, ends of the way')
                walk = curve_points(points, kind, r / 100)
                close(walk[0], points[0], 'first point')
                close(walk[-1], points[-1], 'last point')
                count += len(rows)

    # Round rooms: the pieces fill the wall exactly, apart from the openings
    for r in RADII:
        for side in ('In', 'Out'):
            hole, frame = door(r, 90, side=side)
            wide = 2 * 100 * r * math.sin(math.radians(hole[1] - hole[0]) / 2)
            if not 240 <= wide <= 2 * PORTAL_RADIUS * math.cos(math.asin((290 - PORTAL_HIGH) / PORTAL_RADIUS)):
                raise AssertionError(f'Door of {wide:.0f} cm in radius {r}')
            openings = [hole, (170, 200, 900, 1400), (355, 365, 0, 2400)]
            high, fine = 2400.0, ARC / PLAIN[r]
            rows = round_room(r, high, openings, 100, 200, 50, side)
            grid = {}
            for name, x, y, z, yaw, _, scale, _ in rows:
                angle = yaw - 180 if side == 'In' else yaw
                close((x, y), (100 + 100 * r * direction(angle)[0], 200 + 100 * r * direction(angle)[1]), f'{name} on its circle')
                plain = name.endswith('_Plain')
                n, tall = (1, 100 * scale[2]) if plain else (PLAIN[r], PANEL * scale[2])
                first = angle / fine - n / 2
                if abs(first - round(first)) > 1e-6:
                    raise AssertionError(f'{name} at {angle} is off the grid')
                for i in range(n):
                    grid.setdefault((round(first) + i) % (24 * PLAIN[r]), []).append((z - 50, z - 50 + tall))
            for i in range(24 * PLAIN[r]):
                angle = (i + 0.5) * fine
                cuts = [(z0, z1) for a, b, z0, z1 in openings if (angle - snapped(r, a, b)[0]) % 360 < snapped(r, a, b)[1] - snapped(r, a, b)[0]]
                want = free_parts(0, high, cuts)
                have = []
                for z0, z1 in sorted(grid.get(i, [])):
                    if have and abs(have[-1][1] - z0) < 0.5:
                        have[-1][1] = z1
                    else:
                        have.append([z0, z1])
                if len(want) != len(have) or any(abs(a - c) > 0.5 or abs(b - d) > 0.5 for (a, b), (c, d) in zip(want, have)):
                    raise AssertionError(f'radius {r} {side} at {angle}: {have} instead of {want}')
            for a, b, _, _ in openings:         # an opening is never narrower than asked for
                c, d = snapped(r, a, b)
                if c > a + 1e-6 or d < b - 1e-6 or d - c > b - a + 2 * fine:
                    raise AssertionError(f'opening {a} to {b} became {c} to {d}')
            count += len(rows)

    # Ledges: railings fill what the gaps leave, posts at most 2 m apart, invisible walls without holes
    for r in RADII:
        for side in ('In', 'Out'):
            for first, last, gaps in ((0, 180, [(80, 100)]), (0, 360, [(350, 370)]), (15, 105, []), (0, 360, [])):
                rows = ring_ledge(r, 500, first, last, gaps, side=side)
                runs = rail_runs(r, first, last, gaps)
                covered = sum(ARC if row[0] == f'SM_Rail_{side}_{r}' else ARC / RAIL_PARTS[r] if row[0].endswith('_Short') else 0 for row in rows)
                if abs(covered - sum(b - a for a, b in runs)) > 1e-6 or sum(row[0].startswith('SM_Ledge') for row in rows) * ARC != last - first:
                    raise AssertionError(f'ledge {r} {side}: {covered} degrees of railing for {runs}')
                q = rail_radius(r, side)
                for a, b in runs:
                    clips = clip_arc(q, 500, a, b)
                    along = [(row[4], 100 * row[6][0]) for row in clips]
                    for row in clips:
                        away = math.hypot(row[1], row[2])
                        if not q - 1.6 < away <= q or abs(row[3] - 555) > 0.01:
                            raise AssertionError(f'invisible wall {row}')
                    if len(along) * 2 * math.degrees(math.atan(along[0][1] / 2 / q)) < b - a - 1e-6:
                        raise AssertionError(f'invisible walls of radius {r} have gaps')
                    row = posts(q, a, b)
                    if any(math.dist(p[1:3], o[1:3]) > 201 for p, o in zip(row, row[1:])):
                        raise AssertionError('posts are too far apart')
                count += len(rows)

    # Stairs and ramps: each piece starts where the last one ended
    rows, last = spiral(100, 200, 0, 30, 1300, [(400, True), (700, False)])
    angle, up = 30.0, 0.0
    for name, x, y, z, yaw, *_ in (row for row in rows if 'Rail' not in row[0]):
        close((x, y, z, wrapped(yaw - angle)), (100, 200, up, 0), name)
        turn, rise = {'SM_Spiral_Stair': (360, 400), 'SM_Spiral_Stair_Quarter': (90, 100), 'SM_Spiral_Landing': (60, 0)}[name]
        angle, up = angle + turn, up + rise
    close((up, wrapped(angle - last)), (1300, 0), 'end of the stair')
    walk = spiral_points(100, 200, 0, 30, 1300, [(400, True), (700, False)])
    close(walk[-1], (100 + 195 * direction(last)[0], 200 + 195 * direction(last)[1], 1300), 'last point on the stair')
    ramp = [row for row in ring_ramp(0, 0, 6) if row[0] == 'SM_Ramp_In_25']
    for i, (a, b) in enumerate(zip(ramp, ramp[1:])):
        close((a[3] + RAMP_RISE, wrapped(a[4] + ARC)), (b[3], b[4]), f'ramp {i}')

    print(f'{count} pieces checked, largest gap {worst:.4f} cm')


if __name__ == '__main__':
    self_test()
