"""What grew in the shaft of L_Demo without a plan: layers over older layers, hanging masses, doors and stairs without a goal, cables and hoses.
Runs inside build_demo.py and uses its helpers and names. Units are cm.

Nothing here can be reached. `keep` (keep_out.py) holds everything away from the player's way and out of the important views.
The meshes come from build_kit_growth.py. Warm light stays on the route, whatever glows here is cold.
"""

grown = random.Random(4711)     # not `rng`, or every existing wall would change
growth_left_out = []            # did not fit, for RESULT

# Walls and the four sides of the pillar: position along the wall and yaw that faces away from it
FACES = {**SIDES,
         'Pillar_S': (lambda u: (-1002, u), 180), 'Pillar_N': (lambda u: (1002, u), 0),
         'Pillar_W': (lambda u: (u, -1002), -90), 'Pillar_E': (lambda u: (u, 1002), 90)}
# Rows of lamps that the lever wakes, see power_rows in build_demo.py. They have to stay visible.
LAMP_ROWS = {'East': (-900, 3600), 'West': (-3200, 6400)}


def grown_box(name, x, y, z, yaw, s, pitch=0.0, roll=0.0):
    b = mesh(name).get_bounding_box()
    return keep_out.turned_box(x, y, z, yaw, [v * s for v in (b.min.x, b.min.y, b.min.z)], [v * s for v in (b.max.x, b.max.y, b.max.z)], pitch, roll)


def grow(name, x, y, z, yaw=0.0, s=1.0, pitch=0.0, roll=0.0, space=900.0, views=True, group=None):
    """One mesh, if it keeps away from the player. Returns whether it was placed."""
    if not mesh(name):
        return False
    low, high = grown_box(name, x, y, z, yaw, s, pitch, roll)
    why = 'route' if keep.distance(low, high) < space else views and keep.hides(low, high)
    if why:
        growth_left_out.append(f'{name} at {x:.0f} {y:.0f} {z:.0f}: {why}')
        return False
    add(group or f'Grown/{int((z - Z_MIN) // 10000)}_{"N" if x > 0 else "S"}{"E" if y > 0 else "W"}', name, x, y, z, yaw=yaw, pitch=pitch, roll=roll, scale=(s, s, s))
    return True


def on_face(face, u, out=0.0):
    at, yaw = FACES[face]
    n = unreal.Rotator(yaw=yaw).get_forward_vector()
    x, y = at(u)
    return x + n.x * out, y + n.y * out, yaw


def grow_on(face, name, u, z, s=1.0, out=0.0, **more):
    x, y, yaw = on_face(face, u, out)
    return grow(name, x, y, z, yaw, s, **more)


# --- Layers over older walls ---------------------------------------------------

LAYERS = ['SM_Layer_A', 'SM_Layer_B', 'SM_Layer_C', 'SM_Layer_D']
LAYER_HALF = 2200       # half the size of a layer, its origin is at the bottom


def grow_layer(face, name, u, z, s, roll, space=900.0, dice=None):
    """`u`, `z`: the middle. Turned by quarters, so four shapes look like sixteen."""
    if any(abs(z - row) < LAYER_HALF * s * 1.15 for row in LAMP_ROWS.get(face, ())):
        return False
    x, y, yaw = on_face(face, u, -(dice or grown).uniform(5, 60))
    up = unreal.Rotator(roll=roll, pitch=0, yaw=yaw).get_up_vector() * (LAYER_HALF * s)
    return grow(name, x - up.x, y - up.y, z - up.z, yaw, s, roll=roll, space=space)


# Each group is one stretch of newer wall: face, middle, reach along the wall and up, number of layers, sizes
for face, u0, z0, du, dz, n, s0, s1 in [
        ('North', -4300, 3800, 500, 2800, 5, 0.5, 0.72), ('North', 7600, 5600, 1300, 3000, 8, 0.6, 1.0), ('North', -1500, 16500, 6500, 1500, 8, 0.8, 1.3),
        ('North', 1500, -9500, 7500, 2600, 9, 0.8, 1.3), ('North', 3000, 24000, 6500, 5000, 8, 1.0, 1.7),
        ('West', -5200, 1500, 3200, 1600, 7, 0.7, 1.0), ('West', 3500, 10800, 4800, 2300, 9, 0.8, 1.35), ('West', -2000, -8000, 7000, 2400, 8, 0.8, 1.3),
        ('West', 5600, 1600, 2600, 1300, 5, 0.6, 0.95), ('West', -1000, 20500, 6500, 4500, 8, 1.0, 1.7),
        ('East', 5400, 1350, 3000, 300, 5, 0.62, 0.8), ('East', -5200, 8200, 3400, 2200, 8, 0.8, 1.3), ('East', 3800, 9800, 3600, 3300, 7, 0.8, 1.2),
        ('East', -1000, -6500, 7500, 2800, 9, 0.8, 1.3), ('East', 1000, 21500, 6500, 5000, 8, 1.0, 1.7),
        ('South', -5600, 3600, 2600, 2300, 8, 0.6, 1.1), ('South', 2600, 4300, 2300, 1900, 6, 0.6, 1.0), ('South', -500, 11500, 6500, 2600, 10, 0.8, 1.3),
        ('South', 1000, -4800, 6500, 2400, 9, 0.8, 1.2), ('South', 500, 21000, 6500, 5000, 8, 1.0, 1.7)]:
    placed = 0
    for _ in range(n * 6):
        s = grown.uniform(s0, s1)
        edge = HALF - LAYER_HALF * s * 0.8
        u = max(min(u0 + grown.uniform(-du, du), edge), -edge)
        placed += grow_layer(face, grown.choice(LAYERS), u, z0 + grown.uniform(-dz, dz), s, grown.choice((0, 90, 180, 270)))
        if placed == n:
            break
# Smaller ones where the route runs along a wall. Close, but never within reach.
near = random.Random(77)      # of its own, so that nothing else moves
for face, u0, z0, du, dz, n, s0, s1 in [('North', 1800, -4600, 2600, 900, 5, 0.4, 0.65), ('North', 2600, 700, 2200, 700, 4, 0.4, 0.6), ('North', -4300, -1500, 1500, 700, 4, 0.35, 0.55),
                                        ('North', -8900, -2400, 500, 900, 3, 0.28, 0.4), ('North', -5900, -2300, 500, 700, 2, 0.28, 0.36),
                                        ('North', 1500, 3300, 2600, 1500, 5, 0.55, 0.9), ('North', -3800, 1000, 1900, 900, 4, 0.45, 0.7), ('South', 7600, 2700, 1500, 1000, 5, 0.4, 0.65),
                                        ('South', 3000, 1800, 1500, 500, 3, 0.3, 0.45), ('West', 8300, -3300, 1100, 1300, 4, 0.36, 0.55)]:
    placed = 0
    for _ in range(n * 8):
        placed += grow_layer(face, near.choice(LAYERS), u0 + near.uniform(-du, du), z0 + near.uniform(-dz, dz), near.uniform(s0, s1), near.choice((0, 90, 180, 270)), 420, near)
        if placed == n:
            break
# On the pillar, clear of the great hose (at 350 on the side to the south) and of the stairs around it
for face, u, z, s in [('Pillar_S', -430, 5400, 0.3), ('Pillar_S', -460, 9900, 0.28), ('Pillar_E', 100, 16200, 0.45), ('Pillar_W', 0, 1500, 0.4), ('Pillar_N', 100, 15600, 0.45),
                      ('Pillar_S', -440, 14800, 0.3), ('Pillar_N', -300, 700, 0.35), ('Pillar_W', -100, 17500, 0.45)]:
    grow_layer(face, grown.choice(LAYERS), u, z, s, grown.choice((0, 180)))

# --- Masses that step out of the walls or hang down -----------------------------

for face, u, z, s, kind in [('West', 3600, 7600, 1.25, 'A'), ('West', -7300, 8200, 0.9, 'B'), ('East', -4200, 4500, 1.1, 'B'), ('East', 7600, 5200, 0.85, 'A'), ('South', -6900, 5200, 1.0, 'A'),
                            ('North', 7900, 9200, 0.8, 'B'), ('South', 1500, 12500, 1.2, 'B'), ('West', 0, 14500, 1.5, 'A'), ('East', 2500, 13500, 1.4, 'B'), ('North', -2500, 17500, 1.4, 'A'),
                            ('West', 6800, -13200, 1.2, 'B'), ('East', -5500, -11500, 1.3, 'A'), ('North', 6000, -13500, 1.2, 'A'), ('South', 3500, -10500, 1.2, 'B')]:
    grow_on(face, f'SM_Overgrown_{kind}', u, z, s, -20)

# Floors that once started to close the shaft. The light falls past their torn edges.
for x, y, z, yaw, s in [(5700, 5600, 15200, 0, 0.96), (-5200, -5400, 21500, 90, 1.05), (4800, -5200, -14500, 180, 1.0), (-5400, 4800, -21000, 270, 1.0)]:
    if grow('SM_Broken_Floor', x, y, z, yaw, s, group='Grown/Floors'):
        for _ in range(14):
            kind = grown.choice('ABCCC')
            hx, hy = x + grown.uniform(-3600, 3600) * s, y + grown.uniform(-3600, 3600) * s
            grow(f'SM_Hanging_{kind}', hx, hy, z - 60 + grown.uniform(0, 120), grown.choice((0, 90, 180, 270)), grown.uniform(0.45, 0.95), group='Grown/Hanging')
        for _ in range(6):
            grow(f'SM_Drape_{grown.choice("AB")}', x + grown.uniform(-3800, 3800) * s, y + grown.uniform(-3800, 3800) * s, z - 40, grown.uniform(0, 360), grown.uniform(0.8, 1.3), group='Grown/Hanging')
# Single masses below the older volumes and close enough to the route to be seen in detail
for x, y, z, yaw, s, kind in [(-6800, -9200, 1500, 90, 0.8, 'A'), (9100, 8700, 3200, 180, 0.6, 'B'), (4200, 9200, 2600, -90, 0.5, 'C'), (-3200, 9300, 5200, -90, 0.7, 'A'),
                              (-9300, -6500, 5400, 0, 0.8, 'B'), (7600, -9300, 5600, 90, 0.7, 'C'), (2600, -9200, 7800, 90, 0.9, 'B')]:
    grow(f'SM_Hanging_{kind}', x, y, z, yaw, s, group='Grown/Hanging')

# --- Doors, balconies and stairs without a goal ----------------------------------


def lost_door(face, u, z, kind='closed', turn=0):
    """`kind`: closed, open (cold light behind it), half. `turn` 90 lies on its side."""
    x, y, yaw = on_face(face, u, 62)
    if not grow('SM_Door_Blind', x, y, z, yaw, roll=turn, space=700, group='Lost/Doors'):
        return
    n = unreal.Rotator(yaw=yaw).get_forward_vector()
    if kind != 'closed':
        add('Lost/Doors', 'SM_Door_Glow', x + n.x * -12, y + n.y * -12, z, yaw=yaw, roll=turn)
    if kind != 'open':
        up = unreal.Rotator(roll=turn, pitch=0, yaw=yaw).get_up_vector() * (205 if kind == 'half' else 0)
        add('Lost/Doors', 'SM_Door', x + n.x * 14 + up.x, y + n.y * 14 + up.y, z + up.z, yaw=yaw, roll=turn, scale=(1, 0.985, 0.985 if kind == 'closed' else 0.4))


def lost_stairs(face, u, z, way, flights, missing=()):
    """Flights of 16 m along a face, each 10 m high and turning back at a landing. They start and end at nothing."""
    x, y, yaw = on_face(face, u, 250)
    d = unreal.Rotator(yaw=yaw).get_right_vector() * way
    for i in range(flights):
        back = i % 2                                    # every second flight comes back above the one before
        sign = -1 if back else 1
        fx, fy = x + d.x * 1600 * back, y + d.y * 1600 * back
        if i not in missing:
            grow('SM_Stair_Concrete', fx, fy, z + i * 1000, math.degrees(math.atan2(d.y * sign, d.x * sign)), group='Lost/Stairs')
        ex, ey, top = fx + d.x * sign * 1795, fy + d.y * sign * 1795, z + (i + 1) * 1000 - 3
        low, high = (ex - 200, ey - 200, top - 45), (ex + 200, ey + 200, top)
        if keep.free(low, high, 900):
            block('Lost/Stairs', low[0], high[0], low[1], high[1], low[2], high[2], collide=False)


for face, u, z, kind, turn in [
        ('Pillar_S', -420, 2300, 'open', 0), ('Pillar_E', -300, 4500, 'half', 0), ('Pillar_W', 300, 6600, 'open', 0), ('Pillar_N', -350, 5700, 'closed', 0),
        ('West', -8000, -1000, 'open', 0), ('West', -2100, 900, 'half', 0), ('West', 1200, 3400, 'closed', 0), ('West', 7900, -800, 'open', 0), ('West', 500, -1700, 'open', 90),
        ('West', 2300, 5200, 'open', 0), ('West', -300, 5000, 'closed', 0), ('East', 7300, 2300, 'open', 0), ('East', 2600, 2700, 'half', 0), ('East', -1500, 700, 'open', 0),
        ('East', -7400, 2000, 'closed', 0), ('East', -2600, 5300, 'open', 90), ('East', 600, 6200, 'half', 0), ('East', 4300, -2600, 'open', 0), ('East', -6000, -2300, 'half', 0),
        ('North', -3300, 700, 'open', 0), ('North', -4900, 8600, 'half', 0), ('North', 900, 5600, 'closed', 0), ('North', 8800, 1900, 'open', 0), ('North', 1700, -7200, 'open', 0),
        ('South', -3600, 1500, 'half', 0), ('South', -8200, 1300, 'open', 0), ('South', 9000, 3600, 'open', 0), ('South', 1200, 7400, 'half', 0), ('South', -1500, 6400, 'open', 0),
        ('South', 3300, -2600, 'open', 0), ('South', -5200, -1900, 'half', 0)]:
    lost_door(face, u, z, kind, turn)
for face, u, z in [('West', -2100, 1700), ('West', 5200, -1500), ('West', -6200, 4100), ('West', 2300, 4600), ('East', -600, 1500), ('East', 5900, 5300), ('East', -5200, 1100), ('East', 1500, 4700),
                   ('North', -4400, 1900), ('North', 6200, 2700), ('North', 800, 7400), ('South', -4700, 2300), ('South', 7800, 5100), ('South', 100, 5400), ('Pillar_N', 350, 1900),
                   ('Pillar_S', -480, 7600), ('West', 8200, 1500), ('East', 8600, -3200)]:
    grow_on(face, 'SM_Balcony', u, z, 1.0, 40, space=700, group='Lost/Balconies')
lost_stairs('West', -6800, -2300, 1, 3)
lost_stairs('West', 600, 2300, -1, 4, missing=(2,))
lost_stairs('East', 1800, 300, 1, 3)
lost_stairs('East', -8000, 4400, -1, 5, missing=(1,))
lost_stairs('North', -4700, 5600, 1, 2)
lost_stairs('South', -1800, 2200, 1, 4, missing=(3,))
lost_stairs('South', 8500, 6200, -1, 3)
# One that winds around the pillar. The great hose was led straight through it, so the side to the start is gone.
for i in range(11):
    turn = i % 4
    if turn == 3 or i in (0, 1):            # the lowest flights are gone too, nobody can get up there
        continue
    z = 2700 + i * 1000
    cx, cy, yaw = [(-800, 1250, 0), (1250, 800, -90), (800, -1250, 180)][turn]
    if i != 6:
        add('Lost/Stairs', 'SM_Stair_Concrete', cx, cy, z, yaw=yaw)
    ex, ey = [(1230, 1230), (1230, -1230), (-1230, -1230)][turn]
    block('Lost/Stairs', min(ex * 1450 / 1230, ex * 810 / 1230), max(ex * 1450 / 1230, ex * 810 / 1230), min(ey * 1450 / 1230, ey * 810 / 1230),
          max(ey * 1450 / 1230, ey * 810 / 1230), z + 940, z + 997, collide=False)

# --- Cables and hoses -------------------------------------------------------------


def span(name, a, b, s=1.0, sag=2700, space=800.0):
    """Something that hangs between two points 200 m apart, more or less."""
    length = math.dist(a, b)
    flat = math.hypot(b[0] - a[0], b[1] - a[1])
    points = [tuple(a[k] + (b[k] - a[k]) * i / 40 - (sag * s * 4 * (i / 40) * (1 - i / 40) if k == 2 else 0) for k in range(3)) for i in range(41)]
    if not mesh(name) or not keep.free_path(points[1:-1], 130 * s, space, views=False):
        growth_left_out.append(f'{name} from {a} to {b}')
        return
    for x, y, z in (a, b):                  # a plate and a sleeve where it goes into the wall
        k = 0 if abs(x) >= abs(y) else 1
        wall = abs((x, y)[k]) > 5000
        out = (-1 if wall else 1) * math.copysign(1, (x, y)[k])
        for half, far in ((230 * s, 90), (150 * s, 260)):
            low, high = [x - half, y - half, z - half], [x + half, y + half, z + half]
            low[k], high[k] = sorted(((x, y)[k] - out * 60, (x, y)[k] + out * far))
            block('Grown/Sockets', low[0], high[0], low[1], high[1], low[2], high[2], collide=False)
    add('Grown/Spans', name, *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(length / 20000, s, s))


span('SM_Span_Hose', (-5600, -9950, 6700), (-3000, 9950, 9500))      # above the gate, seen from the start
span('SM_Span_Hose', (9950, -4700, 9900), (1000, -500, 6900), 0.8)
span('SM_Span_Hose', (2500, 9950, 7600), (600, 1000, 5100), 0.75)
span('SM_Span_Hose', (-9950, -8200, 8600), (4200, -9950, 11800), 1.0)
span('SM_Span_Hose', (-9950, 2600, 17500), (9950, 7400, 19500), 1.3)
span('SM_Span_Hose', (-7200, 9950, -5200), (6400, -9950, -6400), 1.2)
for name, a, b, s in [('A', (-9950, -5200, 3300), (-1000, -650, 4400), 0.7), ('B', (9950, 8200, 4300), (1000, 700, 8800), 0.7), ('A', (-9950, 8900, 5900), (-2200, 9950, 4300), 0.8),
                      ('B', (5200, -9950, 2600), (9950, -3500, 5300), 0.7), ('A', (6800, 9950, 11800), (-6800, 9950, 13600), 0.9), ('B', (-9950, 700, 12800), (-1000, 100, 14600), 0.8),
                      ('A', (4100, -9950, 14000), (-9950, 5100, 16000), 1.1), ('B', (-8800, 9950, 9800), (9950, 1000, 14900), 1.0), ('A', (1000, -300, -4800), (9950, 2500, -6300), 0.8),
                      ('B', (-9950, -1800, -2900), (-1000, -400, -4700), 0.8), ('A', (-600, -1000, 900), (1500, -9950, 2100), 0.6), ('B', (3000, -9950, -5600), (-9950, 6800, -7600), 1.0)]:
    span(f'SM_Span_Cables_{name}', a, b, s, 2300)

# Along the walls
for face, z, u0, u1, space in [('South', 960, -5000, 9000, 250), ('West', -2350, -9000, 9000, 800), ('West', 7000, -8000, 6000, 800), ('East', 2750, -9000, 9000, 800), ('East', -3500, -6000, 9000, 800),
                               ('North', 9000, -4900, 1500, 700), ('North', 1300, -4900, 9000, 700), ('South', 7900, -9000, 9000, 700), ('West', 13200, -9000, 9000, 800), ('East', 12600, -9000, 7000, 800)]:
    along = 1 if FACES[face][1] in (0, -90) else -1         # which way local +Y runs
    drop = 0
    for u in range(u0, u1 - 1999, 2000):
        if grown.random() < 0.12:       # a piece is missing
            continue
        if near.random() < 0.3:         # and from here on it hangs at another height
            drop = near.choice((-420, -260, -120, 0, 150, 300))
        if near.random() < 0.12:
            continue
        grow_on(face, f'SM_Garland_{grown.choice("AB")}', u if along > 0 else u + 2000, z + drop, near.uniform(0.92, 1.0), 45, space=space, views=False, group=f'Grown/Garlands_{face}')
# Bundles that hang from walls and bridges
for x, y, z, yaw, s, kind in [(-9750, -5000, 2900, 0, 0.8, 'B'), (-9780, 8800, 3600, 0, 0.7, 'A'), (4200, -9780, 1500, 90, 1.0, 'A'), (-1500, -9780, 4600, 90, 1.0, 'B'), (9750, 7300, 1500, 180, 0.5, 'B'),
                              (9780, -3700, 4300, 180, 0.8, 'A'), (6200, 9780, 1900, -90, 0.7, 'A'), (-4800, 9780, 3000, -90, 1.0, 'A'), (300, 9780, 5900, -90, 1.1, 'B'), (-1130, -750, 3900, 0, 0.7, 'B'),
                              (1150, -350, 2700, 0, 0.6, 'A'), (2800, 8800, 8250, 0, 1.0, 'A'), (-6300, 8800, 8250, 0, 1.0, 'B'), (-2500, -8700, 4850, 0, 1.0, 'A'), (5800, -8700, 4850, 0, 0.9, 'B')]:
    grow(f'SM_Drape_{kind}', x, y, z, yaw, s, space=600, group='Grown/Drapes')

# The great hose: beside the first bridge at arm's length behind the railing, then up the pillar to the top of the shaft.
# The same thickness everywhere, so it shows how far away the top is.
if mesh('SM_Great_Hose') and mesh('SM_Hose_Piece'):
    add('Grown/Great_Hose', 'SM_Great_Hose', 0, 0, 0)
    for z in range(0, Z_MAX, 1000):
        add('Grown/Great_Hose', 'SM_Hose_Piece', -1122, 350, z, yaw=180)
        if z % 2000 == 0 and z:         # small cold lights, so the eye can follow it
            add('Grown/Great_Hose', 'SM_LightStrip', -1122 - 112, 350, z + 560, scale=(0.6, 0.06, 2.2))

# --- The older volumes: something hangs below them and grows on them ---------------------

for (group, name, _), rows in list(batches.items()):
    if not group.startswith('Mega/'):
        continue
    side = group[5:]
    for x, y, z, yaw, _, _, (s, _, _) in list(rows):
        n = unreal.Rotator(yaw=yaw).get_forward_vector()
        b = mesh(name).get_bounding_box()
        deep, u = b.max.x * s, y if side in ('South', 'North') else x
        if -5000 < z < 14000:
            for _ in range(3):          # an even lower edge looks like a box
                a, kind = near.uniform(-2100, 2100) * s, near.choice('AABC')
                out = near.uniform(0.35, 0.95) * deep
                hx, hy = (x + n.x * out, u + a) if side in ('South', 'North') else (u + a, y + n.y * out)
                grow(f'SM_Hanging_{kind}', hx, hy, z + near.uniform(20, 160), yaw + near.choice((0, 90, 180, 270)), near.uniform(0.5, 0.95), group='Grown/Below')

# One more layer far above, behind the gaps. Without it the open top looks like a sky.
for x, y, z, yaw, k in ((-4700, 4600, 31500, 180, 1.05), (4900, -5000, 34500, 0, 1.1), (5200, 5100, 37500, 90, 1.1), (-5000, -4700, 38800, 270, 1.1)):
    if grow('SM_Broken_Floor', x, y, z, yaw, k, group='Grown/Floors', views=False):
        for _ in range(7):
            grow(f'SM_Hanging_{near.choice("ABC")}', x + near.uniform(-3400, 3400), y + near.uniform(-3400, 3400), z - 40, near.choice((0, 90, 180, 270)), near.uniform(0.8, 1.5), group='Grown/Hanging')
# And far below: masses that go down into the mist instead of flat tops
for x, y, z, k in ((-6200, 3300, -10500, 1.0), (6700, -2600, -11800, 1.1), (-3000, -7100, -12500, 1.2), (3600, 7000, -13200, 1.1), (1700, -4200, -15500, 1.3)):
    grow(f'SM_Hanging_{near.choice("AB")}', x, y, z, near.choice((0, 90, 180, 270)), k, group='Grown/Hanging')

# --- Black shapes against pale haze ---------------------------------------------------------------------
# Haze in the depth of three corners, behind the masses. They get no light of their own and stand in front of it as black shapes.

# Two overlapping parts each with very soft edges, leaning a little: a single one shows its oval outline.
for label, x, y, z, rx, ry, rz, pitch, k in (('West', 5000, -9500, 1500, 3700, 2300, 9500, 7, 1.0),       # to the left from the first ledge and from the first bridge
                                             ('West_Low', 3200, -9600, -5200, 5200, 2500, 4600, -9, 0.9),
                                             ('South_West', -6400, -9300, -500, 3300, 2500, 8500, -8, 0.8),       # from the ring and the second bridge
                                             ('South_West_Low', -4300, -9500, -6800, 5000, 2600, 4200, 10, 0.8),
                                             ('East', 5000, 9600, 600, 4200, 2300, 8500, -7, 0.65),       # behind the jumping part and the gallery
                                             ('East_Low', 2600, 9700, -6000, 5600, 2500, 4400, 8, 0.65)):
    haze(f'Pale_{label}', x, y, z, rx, ry, rz, (0.082 * k, 0.119 * k, 0.166 * k), noise=-1.6, pitch=pitch)
for x, y, z, yaw, s, kind in ((3300, -7800, 9800, 90, 1.0, 'A'), (6500, -7900, 8600, 90, 0.75, 'C'), (-5000, -7000, 3900, 0, 0.8, 'B'), (-7400, -7300, 4300, 90, 0.7, 'A'),
                              (3900, 8000, 7800, -90, 0.8, 'B'), (6500, 8100, 6900, -90, 0.65, 'A')):        # in front of it, hanging from what is above
    grow(f'SM_Hanging_{kind}', x, y, z, yaw, s, group='Grown/Hanging')
    block('Grown/Beams', *sorted((x - 260, x + 260)), *sorted((y - math.copysign(300, y), math.copysign(HALF, y))), z - 60, z + 240, collide=False)     # what it hangs on

# --- Walls that nobody can see any more --------------------------------------------
# The big volumes are solid, so the panels and pipes behind them only cost time.

hidden = {side: [] for side in SIDES}
for (group, name, _), rows in batches.items():
    if group.startswith('Mega/'):
        side = group[5:]
        for x, y, z, _, _, _, (s, _, _) in rows:
            u = y if side in ('South', 'North') else x
            hidden[side].append((u - 2500 * s, u + 2500 * s, z, z + 5000 * s))
cover = growth_shapes.Cover()       # the same for panels that are completely behind new layers
for (group, name, _), rows in batches.items():
    if name in growth_shapes.LAYERS:
        for x, y, z, yaw, pitch, roll, (s, _, _) in rows:
            turn = unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
            cover.add(name, (x, y, z), *([v.x, v.y, v.z] for v in (turn.get_forward_vector(), turn.get_right_vector(), turn.get_up_vector())), s)
panels_removed = 0
for (group, name, _), rows in batches.items():
    side = group[6:].split('_')[0] if group.startswith('Walls/') else None
    if side in hidden and (name.startswith('SM_Wall_') or name == 'SM_Pipe'):
        half = 520 if name != 'SM_Pipe' else 90
        kept = []
        for row in rows:
            u, z = row[1] if side in ('South', 'North') else row[0], row[2]
            by_volume = any(u - half >= a and u + half <= b and z - 10 >= c and z + 1010 <= d for a, b, c, d in hidden[side])
            along = (0, 1, 0) if side in ('South', 'North') else (1, 0, 0)
            if by_volume or (name != 'SM_Pipe' and cover.hides((row[0] - 520 * along[0], row[1] - 520 * along[1], z - 20), along)):
                panels_removed += 1
            else:
                kept.append(row)
        rows[:] = kept
