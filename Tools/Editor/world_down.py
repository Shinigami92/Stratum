"""Part of build_demo.py with -World: the way on. When the player comes back to the first ledge and opens the shortcut, power reaches a door
in the dead end beside the start. Behind it is a lift that goes 450 m down behind the wall of the shaft, past openings and old floors,
to a small hall. From there a corridor with a corner leads to the maglev line (build_world.py). Everything here is in groups `World/...`.
"""

R = 'World/Down'
DEEP = -45000                                   # floor at the bottom
DOWN_X, DOWN_Y = -10370, DOWN_U
DX0, DX1, DY0, DY1 = -10640, -10100, DOWN_Y - 260, DOWN_Y + 260      # inner size of the lift shaft
down_rng = random.Random(907)

# --- Shaft of the lift ---------------------------------------------------------

door_wall(R, -10100, -10000, DOWN_Y, 0, START)
block(R, DX0 - 100, DX1, DY0 - 100, DY1 + 100, 900, 1000)
NICHES = (-1900, -5200, -13600, -17000, -28800, -32500, -36100, -40300)       # floors of the old stops behind the lift
NICHE_TALL, NICHE_HALF, NICHE_DEEP = 320, 210, 420


def tall(x0, x1, y0, y1, z0, z1, collide=True):
    """A high wall in pieces of 25 m, because fog is worked out per vertex."""
    n = max(1, round((z1 - z0) / 2500))
    for i in range(n):
        block(R, x0, x1, y0, y1, z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, collide)


PIT = DEEP - 1500

# --- What the lift passes ---------------------------------------------------------
# 450 m of even wall look like a loop. So at uneven distances there is always something else, and never the same kind twice in a row.
# The platform has 25 cm of air towards -x and +x and 15 cm towards its railings, so nothing sticks out more than 12 and 10 cm.

deep_rng = random.Random(4509)                  # of its own, so nothing that was there before moves
HOLES = []                                      # side, from, to, bottom, top
WALL_YAW = {'-x': 0, '+x': 180, '-y': 90, '+y': -90}


def wall_at(side, u, d):
    """A point at a wall of the lift shaft. `u`: x or y along the wall. `d`: how deep behind its surface, below 0 it is in the shaft."""
    return {'-x': (DX0 - d, u), '+x': (DX1 + d, u), '-y': (u, DY0 - d), '+y': (u, DY1 + d)}[side]


def inner(side, u0, u1, d0, d1, z0, z1, collide=False, group=R):
    (xa, ya), (xb, yb) = wall_at(side, u0, d0), wall_at(side, u1, d1)
    block(group, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1, collide)


def strand(side, u0, z0, u1, z1, d, radius):
    """A straight piece of cable along a wall."""
    x, y = wall_at(side, u0, d)
    yaw = (0 if side[1] == 'y' else 90) + (180 if u1 < u0 else 0)
    add('World/Cables', 'SM_Cable', x, y, z0, yaw=yaw, pitch=math.degrees(math.atan2(z1 - z0, abs(u1 - u0))), scale=(math.hypot(u1 - u0, z1 - z0) / 1000, radius / 6, radius / 6))


def glowing(side, u, d, z, wide, high, kind=''):
    """A strip that is only seen. It lights nothing, so it costs nothing."""
    x, y = wall_at(side, u, d)
    add('World/Light', 'SM_LightStrip' + kind, x, y, z, yaw=WALL_YAW[side], scale=(0.5, wide / 400, high / 24))


def small_light(label, x, y, z, intensity, radius, warm=False):
    p = spawn(unreal.PointLight, label, 'Demo/World', x, y, z)
    c = p.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_editor_property('intensity', intensity)
    c.set_editor_property('attenuation_radius', float(radius))
    c.set_editor_property('light_color', unreal.Color(r=255, g=204, b=150, a=255) if warm else unreal.Color(r=205, g=225, b=255, a=255))
    c.set_editor_property('cast_shadows', False)


def hole(side, u0, u1, z0, z1):
    HOLES.append((side, u0, u1, z0, z1))
    if side[1] == 'y':                          # the walls at -x and +x already have a clip wall over the whole height
        inner(side, u0, u1, 0, 10, z0, z1, True, 'Route/Clip')


def box_behind(side, u0, u1, z0, z1, d, back=True):
    """Closes the space between the wall and what is `d` behind its surface, so nobody sees out of the map."""
    inner(side, u0 - 18, u1 + 18, 97, d + 4, z1, z1 + 17)
    inner(side, u0 - 18, u1 + 18, 97, d + 4, z0 - 17, z0)
    inner(side, u0 - 16, u0, 98, d + 3, z0 - 2, z1 + 2)
    inner(side, u1, u1 + 16, 98, d + 3, z0 - 2, z1 + 2)
    if back:
        inner(side, u0 - 14, u1 + 14, d, d + 20, z0 - 14, z1 + 14)


def older(side, u0, u1, z0, z1, kind, gap=70, wide=0.7, high=0.75, up=0, torn=1):
    """A piece of the wall is gone. Behind it is an older one, which goes on behind the edges."""
    r = deep_rng
    hole(side, u0, u1, z0, z1)
    middle = DOWN_Y if side[1] == 'x' else DX1 - 5 - 500 * wide          # must not reach into the big shaft
    low = (z0 + z1) / 2 - 500 * high + up
    add(R, f'SM_Wall_{kind}', *wall_at(side, middle, 100 + gap), low, yaw=WALL_YAW[side], scale=(1, wide, high))
    box_behind(side, middle - 500 * wide + 22, middle + 500 * wide - 22, low + 22, low + 1000 * high - 22, 100 + gap, back=False)
    for i in range(torn):                       # what still holds at the edges
        w, h, d = r.uniform(0.1, 0.32) * (u1 - u0), r.uniform(35, 120), r.uniform(6, 40)
        z = r.uniform(z0 + 10, z1 - h - 10)
        inner(side, *((u0 - 3, u0 + w) if i % 2 else (u1 - w, u1 + 3)), d, d + r.uniform(22, 48), z, z + h)
    u = r.uniform(u0 + 0.25 * (u1 - u0), u1 - 0.25 * (u1 - u0))
    strand(side, u, z1 + 4, u + r.uniform(-22, 22), z1 - r.uniform(0.4, 0.9) * (z1 - z0), 52, 1.2)         # bars that were in the concrete
    z = r.uniform(z0 + 30, z1 - 30)
    strand(side, u0 - 4, z, u0 + r.uniform(0.25, 0.6) * (u1 - u0), z - r.uniform(-6, 30), 46, 1.2)


def ribs(side, u0, u1, z0, z1, pipe):
    """The wall steps back for a while. The ribs pass close by, the wall behind them slowly."""
    r = deep_rng
    hole(side, u0, u1, z0, z1)
    inner(side, u0 - 1, u1 + 1, 86, 100, z0 - 1, z1 + 1)
    z = z0 + r.uniform(60, 160)
    while z < z1 - 60:
        inner(side, u0 - 4, u1 + 4, r.uniform(4, 16), 88, z, z + r.uniform(14, 32))
        z += r.uniform(160, 380)
    add(R, 'SM_Pipe', *wall_at(side, pipe, 58), z0 - 2, yaw=WALL_YAW[side], scale=(0.2, 0.2, (z1 - z0 + 4) / 1000))
    strand(side, pipe + 44, z1 + 2, pipe + 44, z0 - 2, 72, 3.4)


def groove(side, u, z0, z1, broken):
    """A pipe in a groove. `broken`: here a piece of it is missing."""
    r = deep_rng
    hole(side, u - 56, u + 56, z0, z1)
    inner(side, u - 57, u + 57, 78, 100, z0 - 1, z1 + 1)
    low, high = broken - r.uniform(70, 100), broken + r.uniform(80, 120)
    for a, b in ((z0 - 2, low), (high, z1 + 2)):
        add(R, 'SM_Pipe', *wall_at(side, u, 42), a, yaw=WALL_YAW[side], scale=(0.32, 0.32, (b - a) / 1000))
    add(R, 'SM_Pipe', *wall_at(side, u - 14, 44), low - 6, yaw=WALL_YAW[side], roll=13 if side in ('-x', '-y') else -13, scale=(0.3, 0.3, 0.1))        # the piece leans in the gap
    add(R, 'SM_Drape_B', *wall_at(side, u, 42), high + 1, yaw=WALL_YAW[side], scale=(0.05, 0.05, 0.05))
    strand(side, u + 41, z1 + 2, u + 41, z0 - 2, 70, 3.0)


def walled_door(side, u, z):
    """An old stop that somebody closed for good. One stone fell out."""
    r = deep_rng
    hole(side, u - 130, u + 130, z, z + 290)
    inner(side, u - 131, u + 131, 88, 100, z - 1, z + 291)
    for a, b in ((u - 158, u - 127), (u + 127, u + 158)):
        inner(side, a, b, -8, 34, z, z + 288)
    inner(side, u - 176, u + 176, -9.5, 36, z + 286, z + 326)
    inner(side, u - 168, u + 168, -9, 38, z - 26, z + 3)
    low, row = z + 3, 0
    while low < z + 280:
        top = low + r.uniform(68, 100)
        top = z + 288 if top > z + 250 else top
        at = u - 126
        while at < u + 120:
            end = at + r.uniform(74, 138)
            end = u + 126 if end > u + 86 else end
            if row != 2 or end < u + 126:
                inner(side, at, end - 1.6, r.uniform(11, 32), 90, low, top - 1.6)
            at = end
        low, row = top, row + 1


def passage(side, u0, u1, z, p0, p1, far, kind):
    """A narrow way behind the wall, for whoever worked here. It goes on into the dark, with a light at its end."""
    hole(side, u0, u1, z, z + 212)
    box_behind(side, p0, p1, z - 1, z + 236, 196)
    for h in (52, 106):
        inner(side, u0 - 3, u1 + 3 if h == 106 else (u0 + u1) / 2, 60, 64, z + h, z + h + 4)
    inner(side, (u0 + u1) / 2 - 2, (u0 + u1) / 2 + 2, 60.6, 63.4, z, z + 106.6)
    glowing(side, far, 191, z + 188, 70, 9, kind)


def bundle_in_a_hole(side, u0, u1, z0, z1, kind):
    """Cables that somebody pulled out and left."""
    hole(side, u0, u1, z0, z1)
    box_behind(side, u0, u1, z0, z1, 184)
    middle = (u0 + u1) / 2
    inner(side, u0 - 5, u1 + 5, 92, 124, z1 - 36, z1 - 14)
    add(R, f'SM_Drape_{kind}', *wall_at(side, middle - 28, 108), z1 - 36, yaw=WALL_YAW[side], scale=(0.1, 0.1, 0.085))
    add(R, 'SM_Drape_B', *wall_at(side, middle + 52, 112), z1 - 34, yaw=WALL_YAW[side] + 130, scale=(0.09, 0.09, 0.09))


def bundle_on_the_wall(side, u0, z0, u1, z1, bend, n=4):
    """Cables come out of the wall, change their place and go back in."""
    a, b = z0 - bend, z1 + bend * 0.7
    for i in range(n):
        o, radius = 10 * i, 3.6 if i % 3 else 2.8
        for start, end in (((u0 + o, z0 + 20), (u0 + o, a)), ((u0 + o, a), (u1 + o, b)), ((u1 + o, b), (u1 + o, z1 - 20))):
            strand(side, *start, *end, -radius - 0.9, radius)
    for u, z, w, h in ((u0, z0, 26, 46), (u0, a, 9, 9), (u1, b, 9, 9), (u1, z1, 26, 46)):       # where it comes out, two clamps, where it goes in
        inner(side, u - w, u + 10 * (n - 1) + w, -9.6, 4, z - h / 2, z + h / 2)


older('+y', -10575, -10290, -1120, -690, 'B')                       # the first one is where the player looks after pressing the button
glowing('+y', -10306, 78, -900, 7, 150)
bundle_on_the_wall('-y', -10240, -2330, -10480, -3480, 260)
ribs('-x', -1700, -1256, -4150, -2560, -1420)
older('-x', -1700, -1440, -4740, -4400, 'A', high=0.6, up=100, torn=2)
older('-x', -1560, -1300, -6480, -6050, 'C')
bundle_in_a_hole('-y', -10560, -10320, -7380, -6790, 'A')
for u, low, size in ((-1625, -7710, 0.2), (-1572, -7560, 0.15)):       # this wall belongs to the big shaft, so nothing can go deep into it
    add(R, 'SM_Pipe', *wall_at('+x', u, 78 * size - 11), low, yaw=180, scale=(size, size, (-5800 - low) / 1000))
for z in (-7720, -7130, -6410, -5830):
    inner('+x', -1708, -1292, deep_rng.uniform(-11.8, -11.2), 30, z, z + deep_rng.uniform(24, 60))
older('-y', -10530, -10240, -11960, -11560, 'C', torn=2)
walled_door('-x', DOWN_Y + 40, -12640)
passage('+y', -10590, -10170, -12420, -11300, -10106, -10625, '')
groove('-x', -1620, -16330, -14380, -15460)
bundle_on_the_wall('+x', -1660, -14250, -1430, -15700, 330, 5)
older('-y', -10590, -10260, -15500, -15080, 'A')
older('+y', -10590, -10250, -18480, -17860, 'C', gap=84, wide=0.8, high=0.95, torn=3)
passage('-x', -1712, -1300, -19560, -2330, -1200, -1755, '_Warm')
bundle_in_a_hole('-y', -10520, -10260, -26890, -26230, 'B')
ribs('-x', -1744, -1300, -28340, -27020, -1610)
groove('+y', -10470, -31060, -29340, -30150)
older('+x', -1690, -1400, -30990, -30530, 'B')
bundle_on_the_wall('-y', -10250, -31200, -10440, -31980, 240)
walled_door('-x', DOWN_Y - 30, -33560)
ribs('+x', -1744, -1290, -35330, -34010, -1450)
older('-y', -10590, -10230, -34960, -34310, 'C', gap=88, wide=0.8, high=0.95, torn=3)
older('+y', -10480, -10240, -37260, -36860, 'A')
groove('+x', -1400, -39480, -37930, -38620)
passage('-x', -1650, -1262, -38790, -1800, -900, -1215, '_Warm')
bundle_on_the_wall('-y', -10420, -38260, -10530, -39850, 420)
older('+y', -10560, -10300, -41050, -40690, 'B')
ribs('-x', -1700, -1256, -42900, -41380, -1560)
bundle_in_a_hole('-y', -10570, -10310, -43620, -42980, 'A')
older('+x', -1700, -1330, -44760, -44340, 'A', torn=2)

# Real lights only where it is worth it, everything else just glows
small_light('World_Down_Recess_0', *wall_at('-x', -1470, 74), -4440, 4.5, 560)
small_light('World_Down_Recess_1', *wall_at('+y', -10300, 78), -17920, 8.0, 800)
small_light('World_Down_Recess_2', *wall_at('-y', -10300, 80), -34370, 8.0, 800)
small_light('World_Down_Recess_3', *wall_at('-x', -1235, 125), -38625, 3.0, 620, True)
small_light('World_Down_Recess_4', *wall_at('+x', -1380, 76), -44380, 5.0, 620)
for side, u, d, z, wide, high, kind in (
        ('-x', -1462, 66, -4470, 6, 120, ''), ('-x', -1322, 70, -6270, 6, 190, ''), ('-x', -1660, 80, -3340, 90, 7, ''), ('+x', -1350, -4, -6920, 6, 210, ''),
        ('-y', -10256, 66, -11740, 6, 160, ''), ('+x', -1690, -4, -13050, 6, 150, '_Warm'), ('-x', -1582, 70, -14720, 5, 260, ''), ('+x', -1310, -4, -16640, 6, 230, ''),
        ('+y', -10276, 70, -18060, 7, 240, ''), ('+x', -1330, -4, -19170, 40, 8, ''), ('-x', -1360, 80, -27460, 110, 7, ''), ('+x', -1680, -4, -29570, 6, 170, ''),
        ('-y', -10262, -4, -31690, 6, 140, '_Warm'), ('+x', -1690, 80, -34610, 90, 7, ''), ('-y', -10254, 74, -34520, 7, 260, ''), ('+x', -1300, -4, -36480, 6, 130, '_Warm'),
        ('+y', -10258, 70, -37080, 6, 180, ''), ('+x', -1362, 72, -38220, 5, 220, ''), ('-x', -1340, 80, -42210, 120, 7, ''), ('+x', -1354, 70, -44500, 7, 150, '')):
    glowing(side, u, d, z, wide, high, kind)

# Guide rails and cables close to the cabin all the way down. They pass faster than what is behind the walls.
for i in range(16):
    low = PIT + 20 + 2960 * i
    for side, yaw in (('-x', 180), ('+x', 0)):
        for u in (DOWN_Y - 220, DOWN_Y + 220):
            add('World/Down', 'SM_Beam', *wall_at(side, u, -11), low, yaw=yaw, pitch=90, scale=(2.96, 0.2, 0.25))
    for side, u, radius in (('-y', -10590, 4.3), ('-y', -10578, 3.0), ('-y', -10196, 3.6), ('+y', -10213, 4.3)):
        strand(side, u, low + 2960, u, low, -radius - 0.9, radius)
z = 520.0
while z > DEEP + 400:
    u = deep_rng.choice((-1, 1)) * 226
    if not any(h[0] == '-x' and h[1] < DOWN_Y + u < h[2] and h[3] - 20 < z < h[4] for h in HOLES):
        inner('-x', DOWN_Y + u - 15, DOWN_Y + u + 15, -5, 3, z, z + 20)
    if deep_rng.random() < 0.5:
        inner('-y', -10600, -10568, -9.7, 3, z - 260, z - 253)
    z -= deep_rng.uniform(450, 1500)

# --- Its walls ----------------------------------------------------------------------


def lift_wall(side, z0, z1):
    """One wall, 1 m thick, around its holes."""
    a, b = {'-x': (DY0, DY1), '+x': (DY0 - 100, DY1 + 100)}.get(side, (DX0 - 100, DX1))

    def piece(u0, u1, low, high):
        (xa, ya), (xb, yb) = wall_at(side, u0, 0), wall_at(side, u1, 100)
        tall(min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), low, high)

    above = z1
    for _, u0, u1, low, high in sorted((h for h in HOLES if h[0] == side and z0 < h[3] and h[4] < z1), key=lambda h: -h[4]):
        piece(a, b, high, above)
        piece(a, u0, low, high)
        piece(u1, b, low, high)
        above = low
    piece(a, b, z0, above)


lift_wall('-y', PIT, 900)
lift_wall('+y', PIT, 900)
lift_wall('+x', PIT, Z_MIN)                                                 # above that, the panels of the big shaft close it
top = 900
for z in NICHES:                                                            # wall behind the lift, with the old stops
    lift_wall('-x', z + NICHE_TALL, top)
    block(R, DX0 - 100, DX0, DY0, DOWN_Y - NICHE_HALF, z, z + NICHE_TALL)
    block(R, DX0 - 100, DX0, DOWN_Y + NICHE_HALF, DY1, z, z + NICHE_TALL)
    top = z
lift_wall('-x', DEEP + 300, top)
block(R, DX0 - 100, DX0, DY0, DOWN_Y - 150, DEEP, DEEP + 300)
block(R, DX0 - 100, DX0, DOWN_Y + 150, DY1, DEEP, DEEP + 300)
tall(DX0 - 100, DX0, DY0, DY1, PIT, DEEP)
block(R, DX0 - 100, DX1 + 100, DY0 - 100, DY1 + 100, PIT - 100, PIT)
for low, high in DOWN_VIEWS:                                                # the openings are 10 m wide, the lift shaft is not
    for y0, y1 in ((DOWN_Y - 520, DY0 - 100), (DY1 + 100, DOWN_Y + 520)):
        tall(DX1 - 100, DX1, y0, y1, low - 20, high + 20)
    for z in (low, high):
        block(R, DX1, DX1 + 150, DOWN_Y - 560, DOWN_Y + 560, z - 30, z + 30, collide=False)
# Nobody can step out of the moving lift, neither into an opening nor into an old stop
turned('Route/Clip', DX1 + 5, DOWN_Y, START - 20, 520, 10, START - 20 - DEEP, 90)
turned('Route/Clip', DX0 - 5, DOWN_Y, START, 520, 10, START - DEEP - 320, 90)
turned('Route/Clip', DX0 - 5, DOWN_Y, START + 700, 520, 10, 700, 90)

for z in range(DEEP + 900, 600, 1500):                                      # a small light every 15 m, one every two seconds of the ride
    dead = down_rng.random() < 0.22
    for y, side in ((DY0 + 5.2, 1), (DY1 - 5.2, -1)):
        if side > 0 or down_rng.random() < 0.3:
            add('World/Light', 'SM_LightStrip_Dead' if dead else 'SM_LightStrip', DOWN_X + 60, y, z, yaw=90, scale=(0.8, 0.22, 0.8))

for i, z in enumerate(NICHES):                                              # what is left on the old floors
    x0, x1, y0, y1 = DX0 - 100 - NICHE_DEEP, DX0 - 100, DOWN_Y - NICHE_HALF, DOWN_Y + NICHE_HALF
    long = i in (2, 6)                                                      # two of them go on into the dark
    x0 -= 2600 if long else 0
    room(R, x0, x1, y0, y1, z, z + NICHE_TALL, sides='-x-y+y')
    if not long:
        add(R, 'SM_Door', x0 + 8, DOWN_Y, z, scale=(1, 0.8, 0.8))
    for x in range(int(x1) - 60, int(x0), -520):
        for y in (y0, y1 - 14):
            block(R, x - 12, x + 12, y, y + 14, z, z + NICHE_TALL, collide=False)
        block(R, x - 12, x + 12, y0 + 14, y1 - 14, z + NICHE_TALL - 16, z + NICHE_TALL, collide=False)
    warm = i in (1, 4, 6)
    lx, ly = (x0 + 300, DOWN_Y) if long else (x1 - 170, DOWN_Y + (90 if i % 2 else -90))
    p = spawn(unreal.PointLight, f'World_Down_Light_{i}', 'Demo/World', lx, ly, z + NICHE_TALL - 60)
    c = p.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_editor_property('intensity', 7.0 if warm else 10.0)
    c.set_editor_property('attenuation_radius', 900.0)
    c.set_editor_property('light_color', unreal.Color(r=255, g=204, b=150, a=255) if warm else unreal.Color(r=205, g=225, b=255, a=255))
    c.set_editor_property('cast_shadows', False)
    add('World/Light', 'SM_LightStrip_Warm' if warm else 'SM_LightStrip', lx, ly, z + NICHE_TALL - 8, scale=(1, 0.4, 0.7))
P = 'World/People'
z = NICHES[1]                                                               # somebody waited here for the lift
add(P, 'SM_Chair', DX0 - 330, DOWN_Y - 60, z, yaw=8)
add(P, 'SM_Cup', DX0 - 300, DOWN_Y - 5, z, yaw=70)
add(P, 'SM_Blanket', DX0 - 430, DOWN_Y + 130, z, yaw=80)
z = NICHES[3]
for k in range(9):
    turned(R, DX0 - 180 - 30 * k + down_rng.uniform(-12, 12), DOWN_Y + down_rng.uniform(-170, 170), z + down_rng.uniform(40, 120), down_rng.uniform(40, 110), down_rng.uniform(40, 90), 130, down_rng.uniform(-20, 20), collide=False)
z = NICHES[4]
add(P, 'SM_Bucket', DX0 - 260, DOWN_Y + 110, z, yaw=30)
add(P, 'SM_Rope', DX0 - 300, DOWN_Y - 20, z + NICHE_TALL - 10)
z = NICHES[6]
add(P, 'SM_Chair', DX0 - 2700, DOWN_Y + 40, z, yaw=-6)                       # far away, below the only lamp

# --- In the first opening ----------------------------------------------------------
# From the lift one looks down on the masses that demo_growth.py hangs there. As blank plates they look like a model, so they get things of a
# known size: railings, a hut with a door, ducts and three small lamps. Cold ones, because nobody can get there.

SHELF = 'Grown/Shelves'                         # not World/..., so it is hidden together with the shaft


def placed(name, x, y, z):
    """The row of a mass that demo_growth.py placed at this point, or None if it was left out."""
    return next((row for (group, kind, _), rows in batches.items() if group.startswith('Grown/') and kind == name
                 for row in rows if [round(v) for v in row[:3]] == [x, y, z]), None)


def far_rail(x0, y0, x1, y1, z, gone=()):
    """A railing that is only seen from 100 m away and more, so its bars are thick enough not to glitter. `gone`: fields of 2 m that are missing."""
    n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 200))
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    at = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    for i, (x, y) in enumerate(at):
        if i in gone:
            continue
        block(SHELF, x - 6, x + 6, y - 6, y + 6, z - 20, z + 112, collide=False)
        if i < n:
            for h in (60, 108):
                turned(SHELF, (x + at[i + 1][0]) / 2, (y + at[i + 1][1]) / 2, z + h, math.dist(*at[:2]), 8, 8, yaw, collide=False)


def hut(x, y, z):
    """The upper end of some stairs. Its door is as high as a person needs it and faces the lift."""
    block(SHELF, x - 160, x + 160, y - 130, y + 130, z - 30, z + 250, collide=False)
    block(SHELF, x - 182, x + 182, y - 152, y + 152, z + 244, z + 264, collide=False)
    add(SHELF, 'SM_LightStrip_Dead', x - 161, y - 40, z + 104, scale=(0.7, 0.25, 8.6))
    add(SHELF, 'SM_LightStrip', x - 165, y - 40, z + 228, scale=(1, 0.2, 0.6))


def boxes_on(z, *boxes):
    """Hatches and vents: middle, size, height"""
    for x, y, sx, sy, high in boxes:
        block(SHELF, x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z - 30, z + high, collide=False)


mass = placed('SM_Hanging_B', -3000, -7100, -12500)                         # the closest one
if mass:
    hx, hy = (k * mass[6][0] for k in ((774, 1170) if mass[3] % 180 == 0 else (1170, 774)))     # half of the plate on its top
    x0, x1, y0, y1, z = -3000 - hx, -3000 + hx, -7100 - hy, -7100 + hy, -12500
    far_rail(x1 - 16, y0 + 16, x1 - 16, y1 - 16, z, gone=(6, 7))
    far_rail(x1 - 1216, y0 + 16, x1 - 216, y0 + 16, z, gone=(2,))
    hut(x1 - 560, y0 + 760, z)
    block(SHELF, x1 - 600, x1 - 520, y0 + 880, y1 - 384, z + 22, z + 84, collide=False)       # a duct from the hut around a corner to a box
    block(SHELF, x0 + 260, x1 - 524, y1 - 460, y1 - 380, z + 26, z + 80, collide=False)
    for y in range(round(y0) + 1000, round(y1) - 500, 300):
        block(SHELF, x1 - 612, x1 - 508, y - 8, y + 8, z - 20, z + 36, collide=False)
    boxes_on(z, (x0 + 220, y1 - 420, 150, 170, 130), (x0 + 500, y0 + 380, 150, 110, 70), (x0 + 760, y0 + 1240, 110, 120, 95), (x0 + 330, y0 + 1500, 220, 90, 45),
             (x0 + 1100, y0 + 1900, 130, 170, 60), (x0 + 850, y0 + 420, 180, 190, 16))
    add(SHELF, 'SM_Cable', x0 + 120, y0 + 900, z + 12, yaw=22, scale=(1.15, 2.7, 2.7))
    add(SHELF, 'SM_Cable', x1 - 60, y0 + 1406, z + 8, yaw=-140, scale=(0.5, 1.6, 1.6))
    block(SHELF, x1 - 66, x1 - 54, y0 + 1400, y0 + 1412, z - 20, z + 272, collide=False)       # a lamp where the railing is missing
    add(SHELF, 'SM_LightStrip', x1 - 60, y0 + 1406, z + 278, scale=(1.5, 0.15, 0.6))
if placed('SM_Broken_Floor', 4800, -5200, -14500):                          # the torn floor behind it. The heights are those of single slabs of the mesh
    far_rail(3766, -9030, 3766, -6270, -13681, gone=(3, 6, 7))
    block(SHELF, 3694, 6300, -7760, -7650, -13655, -13560, collide=False)       # a wide duct that comes down a step
    block(SHELF, 3590, 3700, -7764, -7646, -13950, -13556, collide=False)
    block(SHELF, 1900, 3594, -7752, -7658, -13896, -13802, collide=False)
    boxes_on(-13681, (5200, -6900, 260, 180, 140), (4500, -8500, 200, 220, 110))
    boxes_on(-13920, (2600, -8400, 240, 160, 120), (2100, -6800, 160, 300, 90))
    boxes_on(-13744, (5300, -4900, 300, 200, 130), (6400, -5150, 180, 260, 80))
    add(SHELF, 'SM_Cable', 4480, -4420, -13722, scale=(2.7, 4, 4))
    hut(4300, -2150, -13518)
# A hose of demo_growth.py runs right through the pillar, close to its corner, and looked cut off there. So it gets what span() builds at the walls,
# where it goes in and where it comes out: a plate, here around the corner, and a sleeve
if placed('SM_Span_Hose', -7200, 9950, -5200):
    block('Grown/Sockets', -1105, -700, 610, 1105, -9210, -8740, collide=False)
    turned('Grown/Sockets', -1098, 1020, -8843, 600, 230, 230, -55.65, -5.2, collide=False)
    block('Grown/Sockets', 20, 560, -1100, -900, -9292, -8832, collide=False)
    turned('Grown/Sockets', 381, -1143, -8945, 600, 230, 230, -55.65, 0.7, collide=False)

# --- The lift -------------------------------------------------------------------

down_door = mover('Door_Down', 'SM_Door', -10050, DOWN_Y, START + 6, (0, 0, 339), 110, sounds=DOOR_SOUNDS)
down = mover('Lift_Down', 'SM_Lift', DOWN_X, DOWN_Y, START, (0, 0, DEEP - START), 1000, powered=False, sounds=LIFT_SOUNDS)
# It starts and stops softly, hurries past blank walls and takes its time at the openings, or nobody turns around fast enough to see them
slow_parts = []
for (low, high), speed in zip(DOWN_VIEWS, (320.0, 480.0)):
    part = unreal.StratumSlowPart()
    for key, value in (('from_', START - high - 400.0), ('to', START - low + 100.0), ('speed', speed)):
        part.set_editor_property(key, value)
    slow_parts.append(part)
put(down, acceleration=160.0, slow_parts=slow_parts)
inside = button('Button_Down_Inside', down, ACT.TOGGLE, DOWN_X, DOWN_Y + 222, START + 125, -90, attach=down)
effects(inside, [(down_door, ACT.MOVE_TO_END, 0.0)])       # nobody can be shut in at the top, whatever a save says
button('Button_Down_Top', down, ACT.MOVE_TO_START, -9998, DOWN_Y + 260, START + 125, 0)
button('Button_Down_Bottom', down, ACT.MOVE_TO_END, DX0 - 102, DOWN_Y + 260, DEEP + 125, 180)
# The buttons are flat glowing boxes. A dark plate behind each shows that they are mounted on something. It ends 3 cm behind the front of the button
for x, y, z, yaw, out in ((-9998, DOWN_Y + 260, START + 125, 0, 0.4), (DX0 - 102, DOWN_Y + 260, DEEP + 125, 180, -0.4)):
    add(R, 'SM_LightStrip_Dead', x + out, y, z, yaw=yaw, scale=(0.433, 0.1, 2.1))
plate = spawn(unreal.StaticMeshActor, 'World_Down_Plate', 'Demo/World', DOWN_X, DOWN_Y + 226.5, START + 122, yaw=90, scale=(1.25, 0.1, 2.4))      # on the railing of the lift
c = plate.static_mesh_component
c.set_mobility(unreal.ComponentMobility.MOVABLE)
c.set_static_mesh(mesh('SM_LightStrip_Dead'))
map_lib.quiet(c)
plate.root_component.attach_to(down.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)


def on_lift(label, name, x, y, z, yaw, scale):
    a = spawn(unreal.StaticMeshActor, label, 'Demo/World', x, y, z, yaw=yaw, scale=scale)
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.static_mesh_component.set_static_mesh(mesh(name))
    map_lib.quiet(a.static_mesh_component)
    a.root_component.attach_to(down.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)


# How far it still is, without a letter: a light sinks along a plate beside the button, on the side of the openings. The bright lines at the edge are
# the openings, the short ones the old floors
GAUGE_X, GAUGE_LOW, GAUGE_TALL = DOWN_X + 140, START + 92, 132.0


def on_gauge(z):
    return GAUGE_LOW + GAUGE_TALL * (z - DEEP) / (START - DEEP)


on_lift('World_Down_Gauge', 'SM_LightStrip_Dead', GAUGE_X, DOWN_Y + 229, GAUGE_LOW + GAUGE_TALL / 2, 90, (0.25, 0.075, (GAUGE_TALL + 16) / 24))
for i, (low, high) in enumerate(DOWN_VIEWS):
    on_lift(f'World_Down_Gauge_View_{i}', 'SM_LightStrip', GAUGE_X + 11, DOWN_Y + 227.6, (on_gauge(low) + on_gauge(high)) / 2, 90, (0.1, 0.006, (on_gauge(high) - on_gauge(low)) / 24))
for i, z in enumerate(NICHES):
    on_lift(f'World_Down_Gauge_Floor_{i}', 'SM_LightStrip_Warm' if i in (1, 4, 6) else 'SM_LightStrip', GAUGE_X - 11, DOWN_Y + 227.6, on_gauge(z), 90, (0.1, 0.008, 0.03))
gauge = spawn(unreal.StratumGauge, 'Gauge_Down', 'Demo/Mechanisms', GAUGE_X, DOWN_Y + 226.8, on_gauge(START), 90)
pointer = gauge.get_editor_property('pointer')
pointer.set_static_mesh(mesh('SM_LightStrip_Warm'))
pointer.set_relative_scale3d(unreal.Vector(0.12, 0.034, 0.09))
put(gauge, mover=down, travel=unreal.Vector(0, 0, -GAUGE_TALL))
gauge.root_component.attach_to(down.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
for label, y in (('World_Down_Lamp', DOWN_Y),):
    a = spawn(unreal.StaticMeshActor, label, 'Demo/World', DOWN_X, y, START + 284, scale=(0.9, 0.5, 0.6))
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(mesh('SM_LightStrip_Warm'))
    map_lib.quiet(c)
    a.root_component.attach_to(down.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)
    p = spawn(unreal.PointLight, label + '_Light', 'Demo/World', DOWN_X, y, START + 262)
    c = p.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_editor_property('intensity', 5.0)
    c.set_editor_property('attenuation_radius', 620.0)
    c.set_editor_property('light_color', unreal.Color(r=255, g=204, b=150, a=255))
    c.set_editor_property('cast_shadows', False)
    p.root_component.attach_to(down.get_editor_property('moving_mesh'), '', unreal.AttachLocation.KEEP_WORLD_POSITION)

# Power for the door comes with the shortcut: lamps above and beside it, then it opens. The other lamps of the ledge lie flat on the wall and pull the
# eye past the door. So these stand out from it on a frame, and the only real light hangs in front of the door, where it reaches the door and the floor
for y in (DOWN_Y - 215, DOWN_Y + 215):
    add(R, 'SM_Beam', -10010, y, START + 430, scale=(0.226, 0.3, 0.4))
add(R, 'SM_Beam', -9794, DOWN_Y - 232, START + 432.5, yaw=90, scale=(0.464, 0.3, 0.4))
row_down = light_row('Row_Down', [(-9985, DOWN_Y, START + 392, 0, (1, 0.7, 1)), (-9985, DOWN_Y - 190, START + 250, 0, (0.8, 0.12, 6)),
                                  (-9794, DOWN_Y, START + 402, 0, (1.3, 1.0, 1)), (-9985, DOWN_Y + 190, START + 250, 0, (0.8, 0.12, 6)),       # the third one gets the light
                                  (-9900, DOWN_Y - 215, START + 402, 90, (1.3, 0.44, 1)), (-9900, DOWN_Y + 215, START + 402, 90, (1.3, 0.44, 1))],
                     0.4, thud=True, max_lights=1, intensity=36, radius=1700)
effects(shortcut_button, [(row_down, ACT.POWER_ON, 3.0), (down, ACT.POWER_ON, 3.5), (down_door, ACT.MOVE_TO_END, 5.0)])

# --- Bottom: a small hall, the corridor to the line -----------------------------------

H = 'World/DeepHall'
hx0, hx1, hy0, hy1 = -11500, DX0 - 100, DOWN_Y - 420, DOWN_Y + 420
room(H, hx0, hx1, hy0, hy1, DEEP, DEEP + 380, [('-x', DOWN_Y - 150, DOWN_Y + 150, 290), ('+x', DY0 - 100, DY1 + 100, 0), ('-y', -11500, -11260, 260)])      # -y: the hall of counterweights, build_weights.py
block(H, hx1 - 40, hx1, hy0, DY0 - 100, DEEP, DEEP + 380)
# The doorway starts right in the corner, where room() leaves a gap out of the map. This closes it 14 cm deeper than the wall, so the opening has an edge
block(H, hx0 - 100, hx0 - 14, hy0 - 100, hy0, DEEP, DEEP + 380)
for x in range(hx0 + 90, hx1, 200):                                         # ribs
    for y0, y1 in ((hy0, hy0 + 22), (hy1 - 22, hy1)):
        low = DEEP + 262 if y0 == hy0 and x < -11260 else DEEP                  # not in the middle of the doorway
        block(H, x - 14, x + 14, y0, y1, low, DEEP + 380, collide=False)
    block(H, x - 14, x + 14, hy0 + 22, hy1 - 22, DEEP + 352, DEEP + 380, collide=False)
for i in range(5):
    add('World/Cables', 'SM_Cable', hx0 + 5, hy0 + 40 + 16 * i, DEEP + 346, scale=((hx1 - hx0 - 10) / 1000, 1, 1))
row_deep = light_row('Row_Deep', [(-10960, hy0 + 26, DEEP + 300, 90, (1, 0.4, 1)), (-11330, hy1 - 26, DEEP + 300, 90, (1, 0.4, 1))], 0.6, max_lights=2, intensity=9, radius=1300)
sphere('Sphere_Deep', -11180, hy0, DEEP, 90, [row_deep])
# The way to go first is the warm one: the doorway to the counterweights. Its brightest lamp hangs inside and a strip stands in the recess beside it,
# so the opening itself glows and not the wall next to it. The door to the train only gets a tiny cold lamp
add('World/Light', 'SM_LightStrip_Warm', -11375, hy0 + 32, DEEP + 284, yaw=90, scale=(1, 0.42, 0.8))
small_light('World_Deep_Light', -11345, hy0 + 125, DEEP + 255, 4.0, 1100, True)
add('World/Light', 'SM_LightStrip_Warm', -11380, hy0 - 50, DEEP + 255, yaw=90, scale=(1, 0.42, 0.6))
add('World/Light', 'SM_LightStrip_Warm', hx0 - 12, hy0 - 50, DEEP + 130, scale=(0.5, 0.03, 8))
small_light('World_Deep_Doorway', -11380, hy0 - 50, DEEP + 205, 9.0, 900, True)
add('World/Light', 'SM_LightStrip', hx0 + 4, DOWN_Y + 186, DEEP + 190, scale=(0.6, 0.02, 0.5))
add(P, 'SM_Bucket', -11420, hy1 - 60, DEEP, yaw=20)
if cls('StratumLampPickup'):                                                # only there for a player who missed the one in the shaft
    block(P, -11120, -11050, hy1 - 76, hy1 - 23, DEEP, DEEP + 94)
    spare = spawn(unreal.StratumLampPickup, 'Lamp_Spare_Deep', 'Demo/Mechanisms', -11086, hy1 - 48, DEEP + 103.2, -120)
    spare.get_editor_property('mesh').set_static_mesh(mesh('SM_Lamp'))
    spare.get_editor_property('glass').set_static_mesh(mesh('SM_Lamp_Glass'))
    put(spare, spare=True)
W = 'World/Way'
CX0, CX1 = -11920, -11680                                                   # the corridor fits the one of the station
room(W, CX1, hx0 - 100, DOWN_Y - 150, DOWN_Y + 150, DEEP, DEEP + 290, sides='-y+y')
room(W, CX0, CX1, DOWN_Y - 150, -300, DEEP, DEEP + 260, [('+x', DOWN_Y - 150, DOWN_Y + 150, 0)], sides='-x+x-y')
for y in (-1100, -540):
    for x0, x1 in ((CX0, CX0 + 12), (CX1 - 12, CX1)):
        block(W, x0, x1, y - 12, y + 12, DEEP, DEEP + 260, collide=False)
    block(W, CX0 + 12, CX1 - 12, y - 12, y + 12, DEEP + 246, DEEP + 260, collide=False)
for x, y, color in ((-11640, DOWN_Y, (205, 225, 255)), (-11800, -950, (255, 204, 150))):       # the first one is weak, or its empty wall is the brightest spot of the hall
    p = spawn(unreal.PointLight, f'World_Way_Light_{abs(y)}', 'Demo/World', x, y, DEEP + 205)
    c = p.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    c.set_editor_property('intensity', 1.0 if y == DOWN_Y else 3.5)
    c.set_editor_property('attenuation_radius', 750.0)
    c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    c.set_editor_property('cast_shadows', False)
    add('World/Light', 'SM_LightStrip' if color[2] == 255 else 'SM_LightStrip_Warm', x, y, DEEP + 236, yaw=0 if y == DOWN_Y else 90, scale=(1, 0.35, 0.7))
small_light('World_Way_Fill', -11790, -1190, DEEP + 190, 0.6, 520)          # the wall behind the corner turns away from both, without this it looks like another material

for i in range(3):          # thick cables from the station to the hall of counterweights, for whoever finds the train without power first
    add('World/Cables', 'SM_Cable', CX1 - 20 - 22 * i, -300, DEEP + 232, yaw=-90, scale=((-300 - DOWN_Y + 150) / 1000, 2.2, 2.2))
    add('World/Cables', 'SM_Cable', hx0 + 12, DOWN_Y + 160, DEEP + 304 + 20 * i, yaw=-90, scale=((DOWN_Y + 160 - hy0) / 1000, 2.2, 2.2))
# They go into the wall through collars, and in the corner the thin ones from the ceiling end in the same box
for y0, y1, out in ((DOWN_Y + 152, DOWN_Y + 182, 36), (hy0 - 4, hy0 + 122, 36), (hy0 + 118, hy0 + 130, 40)):
    block(H, hx0 - 4, hx0 + out, y0, y1, DEEP + 324 - out - 4, DEEP + 324 + out + 4, collide=False)

# Dark until the lever in the hall of counterweights (build_weights.py). Then a line of lamps leads from there along the cables to the train
light_row('Row_Power', [(hx0 + 7, hy0 + 90, DEEP + 268, 0, (1, 0.22, 1)), (hx0 + 7, DOWN_Y - 200, DEEP + 268, 0, (1, 0.22, 1)),
                        (hx0 + 7, DOWN_Y - 176, DEEP + 140, 0, (1, 0.03, 9)), (hx0 + 7, DOWN_Y + 176, DEEP + 140, 0, (1, 0.03, 9)),
                        (-11640, DOWN_Y + 143, DEEP + 236, 90, (1, 0.22, 1)), *((CX0 + 7, y, DEEP + 214, 0, (1, 0.22, 1)) for y in (-1500, -1310, -1000, -830)),
                        *((CX0 + 7, y, DEEP + 214, 0, (1, 0.22, 1)) for y in (-600, -430))], 0.4, thud=True, max_lights=4, intensity=1.5, radius=700)


def lock_door(label, x, y, yaw, width, height):
    d = mover(label, 'SM_Door', x, y, DEEP, (0, 0, height - 4), 170, yaw=yaw, sounds=('Door_Loop', 'None', 'Door_Stop'))
    d.get_editor_property('moving_mesh').set_relative_scale3d(unreal.Vector(1, (width + 8) / 300, (height + 6) / 350))
    put(d, sound_radius=1500.0)
    return d


def named_zone(name, x0, x1, y0, y1, z0, z1):
    z = spawn(unreal.StratumZone, 'Zone_' + name.replace(' ', '_'), 'Demo/Zones', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    put(z, zone_name=name, extent=unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
    return z


door_deep = lock_door('Door_Deep', hx0 - 50, DOWN_Y, 0, 300, 290)
door_line = lock_door('Door_Line', -11800, -720, 90, 240, 260)
area_shaft = spawn(unreal.StratumLoadArea, 'LoadArea_Shaft', 'Demo/World', 0, 0, 0)
put(area_shaft, radius=20000.0, far_tag='Far_Shaft')
# The fog gets thicker with the depth. Below the shaft it would fill the closed rooms, so it ends where the lift passes solid walls
area_fog = spawn(unreal.StratumLoadArea, 'LoadArea_Shaft_Fog', 'Demo/World', 0, 0, 0)
put(area_fog, radius=20000.0, far_tag='Far_Shaft_Fog', zone=named_zone('Fog of the shaft', -60000, 60000, -60000, 60000, -28200, 90000))
area_line = spawn(unreal.StratumLoadArea, 'LoadArea_Line', 'Demo/World', -11200, 1300, DEEP)
put(area_line, radius=20000.0)
ends = []
for door, area, approach, home in (
        (door_deep, area_shaft, named_zone('Deep hall', -12000, hx1 + 60, hy0, hy1, DEEP - 100, DEEP + 400), named_zone('Shaft', -14500, 60000, -30000, 30000, -40000, 80000)),
        (door_line, area_line, named_zone('Way to the line', CX0 - 50, CX1 + 50, DOWN_Y + 160, -100, DEEP - 100, DEEP + 400), named_zone('Lower station', -21000, -3000, -300, 5000, DEEP - 1600, DEEP + 2300))):
    end = unreal.StratumLoadLockEnd()
    for key, value in {'door': door, 'area': area, 'approach': approach, 'home': home}.items():
        end.set_editor_property(key, value)
    ends.append(end)
lock = spawn(unreal.StratumLoadLock, 'Lock_Shaft', 'Demo/World', -11800, DOWN_Y, DEEP)
put(lock, ends=ends, reach=100000.0, inside=named_zone('Lock of the line', CX0 - 50, hx0 - 60, DOWN_Y - 200, -730, DEEP - 100, DEEP + 400))
if cls('StratumFallZone'):       # the pit below the lift, while the lift is at the top
    pit = spawn(unreal.StratumFallZone, 'Fall_DownPit', 'Demo/World', DOWN_X, DOWN_Y, DEEP - 900)
    put(pit, extent=unreal.Vector(500, 600, 500), return_location=unreal.Vector(-11000, DOWN_Y, DEEP), return_yaw=180.0)
for label, name, x, y, z, volume, radius in (('Deep', 'Rumble_Loop', -11200, DOWN_Y, DEEP + 200, 0.4, 1800), ('DownShaft', 'Wind_Loop', DOWN_X, DOWN_Y, -23000, 0.7, 5000), ('DownShaft_2', 'Wind_Loop', DOWN_X, DOWN_Y, -9500, 0.6, 3500)):
    if cls('StratumAmbientSound'):
        s = spawn(unreal.StratumAmbientSound, f'Sound_World_{label}', 'Demo/World', x, y, z)
        put(s, sound_name=name, volume=volume, radius=float(radius), pitch=0.9)
for label, x, y, z, radius in (('DeepHall', -11150, DOWN_Y, DEEP + 180, 900), ('LineWay', -11800, -1000, DEEP + 150, 900)):
    reflection(label, x, y, z, radius)

# --- The way, for the test ------------------------------------------------------------

go('part', -10380, 4180, START)      # starts at the button of the shortcut
go('use', 'Button_Shortcut')
go('wait', 'Door_Shortcut', 1)
go('walk', -10300, 4500, START)
go('walk', -9700, 4500, START)
go('jump', -9700, 2650, -9700, 2240, START)
go('walk', -9750, 900, START)
go('shot', '50_DoorDown', -95, 0)
go('wait', 'Door_Down', 1)
go('walk', -9750, -1500, START)
go('shot', '51_LiftBehindTheDoor', 180, -5)
go('walk', DOWN_X, DOWN_Y + 60, START)
go('shot', '51b_Gauge', 60, 0)
go('use', 'Button_Down_Inside')
go('ride', 'Lift_Down', 0.04, '52_OldStop', 180, 0)
go('ride', 'Lift_Down', 0.113, '53_OldStop', 180, 0)
go('ride', 'Lift_Down', 0.2, '54_FirstOpening', 0, 0)
go('ride', 'Lift_Down', 0.235, '55_FirstOpeningUp', 0, 25)
go('ride', 'Lift_Down', 0.299, '56_OldStop', 180, 0)
go('shot', '56b_Gauge', 60, 0)
go('ride', 'Lift_Down', 0.475, '57_SecondOpening', 0, 0)
go('ride', 'Lift_Down', 0.52, '58_SecondOpeningDown', 25, -12)
go('ride', 'Lift_Down', 0.56, '59_SecondOpeningUp', -20, 30)
go('ride', 'Lift_Down', 0.797, '60_OldStop', 180, 0)
go('wait', 'Lift_Down', 1)
go('walk', DOWN_X - 100, DOWN_Y, DEEP)
go('walk', -11000, DOWN_Y, DEEP)
go('shot', '61_DeepHall', 180, 0)
go('walk', -11150, DOWN_Y - 200, DEEP)
go('expect', 'Sphere_Deep')
go('walk', -11200, DOWN_Y, DEEP)
go('wait', 'Door_Deep', 1)
go('walk', -11800, DOWN_Y, DEEP)
go('shot', '62_Way', 90, 0)
go('walk', -11800, -900, DEEP)
go('wait', 'Door_Line', 1)
go('walk', -11800, -100, DEEP)
