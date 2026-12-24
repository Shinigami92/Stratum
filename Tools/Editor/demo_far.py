"""The big space behind the gate of L_Demo: two massive layers, what stands and hangs between them, and what is still being built.
Runs inside build_demo.py and uses its helpers and names. Everything here is out of reach. Units are cm.

From the edge, looking along +X:
- The upper layer hangs 1.1 km above the player. In front of him it has a hole, where light falls in from the stratum above.
- The lower layer lies 250 m below. A canyon runs through it to the main tower and glows, because there is another space below.
- The main tower comes out of the canyon and goes on through the hole. Nothing here has a top or a foot that can be seen.
- On the left a wall closes the space. Through a gap in it another, paler space can be seen.
The meshes come from build_kit_far.py, which also holds the light on the surfaces (FAR_HOLE and FAR_DEEP there belong to the hole and the canyon here).
"""

# --- To tune -------------------------------------------------------------------

FAR_UPPER = 120000          # underside of the upper layer
FAR_LOWER = -14000          # surface of the lower layer
FAR_NEXT = 362000           # underside of the layer after the next, seen only through the hole
FAR_RADIUS = 745000         # the layers end about here, single corners reach 765000. The backdrop has 800000

TOWER_X = 270000            # main tower, 2.6 km from the edge
FAR_RING_Z = 45000          # height of its ring
FAR_RING_TURN = 0.6         # degrees per second

# Openings, as outlines from above
FAR_HOLE_SHAPE = [(176000, 2000), (168000, 52000), (205000, 96000), (290000, 118000), (398000, 104000), (432000, 40000), (418000, -38000), (352000, -72000),
                  (262000, -66000), (214000, -40000)]
FAR_CANYON_SHAPE = [(0, -500000), (62000, -300000), (74000, -90000), (112000, -64000), (170000, -62000), (236000, -78000), (330000, -58000), (372000, -8000),
                    (338000, 46000), (262000, 52000), (196000, 22000), (128000, 4000), (84000, 26000), (66000, 110000), (58000, 320000), (0, 500000)]

# More openings, so that neither layer reads as a floor or a lid
FAR_LOWER_SHAPES = [FAR_CANYON_SHAPE,
                    [(95000, 128000), (150000, 104000), (215000, 134000), (240000, 210000), (190000, 262000), (120000, 236000), (86000, 180000)],
                    [(60000, -128000), (120000, -116000), (176000, -150000), (192000, -230000), (120000, -264000), (68000, -216000)],
                    [(302000, 72000), (382000, 60000), (422000, 150000), (340000, 192000), (292000, 142000)]]
FAR_UPPER_SHAPES = [FAR_HOLE_SHAPE,
                    [(80000, -26000), (122000, -46000), (184000, -32000), (204000, -6000), (174000, 12000), (126000, -12000)],
                    [(214000, 104000), (292000, 128000), (304000, 214000), (240000, 236000), (204000, 172000)]]

# Glow, linear color. The amount in the middle of each volume.
FAR_HORIZON = (0.14, 0.20, 0.27)        # behind everything, between the layers
FAR_ABOVE = (0.17, 0.235, 0.30)         # the stratum above, seen through the hole
FAR_SHAFT = (0.05, 0.072, 0.097)        # wide veil below the hole
FAR_BEAM = (0.13, 0.185, 0.24)          # light falling through the hole
FAR_DEPTH = (0.085, 0.125, 0.16)        # the space below, seen through the canyon
FAR_MIST = (0.05, 0.072, 0.098)         # lies on the lower layer
FAR_SIDE = (0.075, 0.108, 0.148)        # far to the right, behind what grows down from the upper layer
FAR_SECOND = (0.25, 0.24, 0.205)        # the other space behind the gap on the left, another shade on purpose

# Machines that build: seconds a machine needs for one block and back, and blocks that are already there at the start.
# The way a block takes is about 500 to 1300 m long, so much less than 40 s looks like a toy.
FAR_BUILD_TOWER = (48.0, 24)
FAR_BUILD_BRIDGE = (46.0, 9)
FAR_BUILD_HANGING = (60.0, 12)

# --- Helpers ---------------------------------------------------------------------

far_rng = random.Random(5150)       # not `rng`, or everything after this would change
FAR_TRUNKS = ('SM_Far_Trunk_A', 'SM_Far_Trunk_B', 'SM_Far_Trunk_C')
FAR_MASSES = ('SM_Far_Mass_A', 'SM_Far_Mass_B')
FAR_CEILING = ('SM_Far_Ceiling_A', 'SM_Far_Ceiling_B')
FAR_GROUND = ('SM_Far_Ground_A', 'SM_Far_Ground_B')
FAR_TALL = 40000                    # height of a tower segment at scale 1


def far_inside(shape, x, y):
    """Whether a point lies in an outline."""
    inside = False
    for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            inside = not inside
    return inside


def far_layer(group, z, openings, up, near_x, size=200000):
    """A layer of large pieces, smaller ones near the player and around the openings. `up`: whether its ragged side points up."""
    def opening(px, py):
        return any(far_inside(shape, px, py) for shape in openings)

    def cell(x, y, a):
        corners = [(x + a * u, y + a * v) for u in (0, 0.5, 1) for v in (0, 0.5, 1)]
        far_x, far_y = x + a, max(abs(y), abs(y + a))
        if math.dist((0, 0, 0), (x, min(abs(y), abs(y + a)), z)) > FAR_RADIUS or x + a <= near_x:
            return
        hits = [opening(*c) for c in corners]
        if all(hits):
            return
        too_far = math.dist((0, 0, 0), (far_x, far_y, abs(z) + 45000)) > FAR_RADIUS
        if a > 50000 and (any(hits) or too_far or math.hypot(x + a / 2, y + a / 2) < a * 1.6):
            for i in (0, 1):
                for k in (0, 1):
                    cell(x + i * a / 2, y + k * a / 2, a / 2)
            return
        if too_far or opening(x + a / 2, y + a / 2):
            return
        s = a / 100000 * far_rng.uniform(1.0, 1.05)
        jitter = far_rng.uniform(-1800, 1800)
        # Around the opening every piece ends at another place and height
        loose = 0.06 * a if any(hits) else 0.0
        if up:          # terraces, or it reads as one floor
            jitter -= far_rng.choice((0, 0, 6000, 13000, 24000))
        add(group, far_rng.choice(FAR_GROUND if up else FAR_CEILING), x + a / 2 + far_rng.uniform(-loose, loose), y + a / 2 + far_rng.uniform(-loose, loose), z + jitter * (2.2 if loose else 1.0),
            yaw=90 * far_rng.randrange(4) + (far_rng.uniform(-5, 5) if loose else far_rng.uniform(-1, 1)), roll=180 if up else 0,
            scale=(s, s, far_rng.uniform(0.92, 1.08) * (0.8 if a <= 50000 else 1.0)))

    reach = math.ceil(FAR_RADIUS / size)
    for i in range(math.ceil((FAR_RADIUS - near_x) / size)):
        for k in range(-reach, reach):
            cell(near_x + i * size, k * size, size)


def far_tower(x, y, z0, z1, s, kinds=(0, 1, 2), masses=3, group='Far/Towers'):
    """Segments on top of each other, never quite in line, with masses that grew on it. `s` 1 is about 240 m wide."""
    z = z0
    while z < z1:
        k = s * far_rng.uniform(0.86, 1.12)
        tall = far_rng.uniform(0.8, 1.15) * s
        add(group, FAR_TRUNKS[far_rng.choice(kinds)], x + far_rng.uniform(-900, 900) * s, y + far_rng.uniform(-900, 900) * s, z,
            yaw=90 * far_rng.randrange(4) + far_rng.uniform(-4, 4), scale=(k, k, tall))
        z += FAR_TALL * tall
    for i in range(masses):
        a, h = far_rng.uniform(0, 360), z0 + (z1 - z0) * (i + far_rng.random()) / masses
        m = s * far_rng.uniform(0.55, 1.0)
        reach = 9000 * s
        add('Far/Masses', far_rng.choice(FAR_MASSES), x + reach * math.cos(math.radians(a)), y + reach * math.sin(math.radians(a)), h, yaw=far_rng.uniform(0, 360),
            scale=(m, m, m * far_rng.uniform(0.8, 1.6)))


def far_root(x, y, z, s, n=3, group='Far/Masses'):
    """Where a tower meets a layer it gets wider."""
    for i in range(n):
        a = 360 / n * i + far_rng.uniform(-30, 30)
        m = s * far_rng.uniform(0.7, 1.15)
        add(group, far_rng.choice(FAR_MASSES), x + 9500 * s * math.cos(math.radians(a)), y + 9500 * s * math.sin(math.radians(a)), z + far_rng.uniform(-4000, 6000),
            yaw=far_rng.uniform(0, 360), scale=(m, m, m * far_rng.uniform(0.7, 1.3)))


def far_line(group, name, p0, p1, width=1.0, sag=1.0, native=100000):
    """A mesh of 1000 m along +X, stretched from one point to another."""
    d = [p1[k] - p0[k] for k in range(3)]
    length = math.dist(p0, p1)
    add(group, name, *p0, yaw=math.degrees(math.atan2(d[1], d[0])), pitch=math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), scale=(length / native, width, sag))


def far_beam(group, p0, p1, w):
    """A straight beam from one point to another. SM_Far_Block has its origin in the middle, so far_line doesn't fit."""
    d = [p1[k] - p0[k] for k in range(3)]
    add(group, 'SM_Far_Block', *((p0[k] + p1[k]) / 2 for k in range(3)), yaw=math.degrees(math.atan2(d[1], d[0])), pitch=math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))),
        scale=(math.dist(p0, p1) / 100, w / 100, w / 100))


def far_post(x, y, z0, z1, w=1500, yaw=0.0, group='Far/Posts'):
    add(group, 'SM_Far_Block', x, y, (z0 + z1) / 2, yaw=yaw, scale=(w / 100, w / 100, (z1 - z0) / 100))


# --- Layers ------------------------------------------------------------------------

far_layer('Far/Upper', FAR_UPPER, FAR_UPPER_SHAPES, False, 52000)
far_layer('Far/Lower', FAR_LOWER, FAR_LOWER_SHAPES, True, 25000)
for i, y in enumerate((-155000, 10000, 175000)):    # the layer after the next
    add('Far/Next', FAR_CEILING[i % 2], 490000, y, FAR_NEXT + 5000 * i, yaw=90 * i + 3, scale=(1.75, 1.75, 0.8))
for x, y, turn in ((292000, -95000, 91), (300000, 90000, 184), (330000, 255000, 272)):       # seen through the gaps in front
    add('Far/Next', FAR_CEILING[turn % 2], x, y, FAR_NEXT + 9000, yaw=turn, scale=(1.8, 1.8, 0.8))
far_tower(478000, 88000, 160000, FAR_NEXT + 10000, 1.3, masses=3, group='Far/Next')
far_tower(520000, -30000, 160000, FAR_NEXT + 10000, 1.0, masses=2, group='Far/Next')
far_line('Far/Next', 'SM_Far_Bridge', (468000, -70000, 214000), (482000, 170000, 226000), 1.5, 1.5)
add('Far/Next', 'SM_Far_Hanging', 455000, 44000, FAR_NEXT, yaw=40, scale=(1.3, 1.3, 1.0))
# A plate of the upper layer broke at the edge of the hole and hangs down
add('Far/Upper', 'SM_Far_Ceiling_B', 236000, -62000, FAR_UPPER - 9000, yaw=24, pitch=-13, roll=9, scale=(0.42, 0.5, 0.6))

# --- Main tower ----------------------------------------------------------------------

far_tower(TOWER_X, 0, -200000, 420000, 2.15, masses=9, group='Far/Tower')
far_root(TOWER_X, 0, FAR_LOWER - 26000, 2.0, 4)
if cls('StratumDrifter') and has('SM_Tower_Ring'):
    ring = spawn(unreal.StratumDrifter, 'Far_Ring', 'Demo/Far', TOWER_X, 0, FAR_RING_Z, 0)
    ring.get_editor_property('mesh').set_static_mesh(mesh('SM_Tower_Ring'))
    if has('SM_Far_Block'):
        ring.get_editor_property('mesh').set_material(0, lib.load_asset(f'{KIT}/M_Far'))
    ring.set_editor_property('turn_rate', unreal.Rotator(yaw=FAR_RING_TURN))
    ring.set_actor_scale3d(unreal.Vector(2.4, 2.4, 2.4))

# --- Other towers ----------------------------------------------------------------------

for x, y, s, kinds, masses in (
        (80000, -74000, 0.95, (0, 2), 5), (126000, 68000, 1.1, (0, 2), 6),            # the two dark ones in front
        (215000, -150000, 1.2, (1,), 3), (262000, 158000, 1.5, (0, 2), 5), (430000, 118000, 1.8, (2, 0), 4), (500000, -38000, 1.4, (1, 0), 2),
        (330000, 270000, 1.6, (1,), 2), (92000, 196000, 1.2, (0, 2), 4), (190000, 390000, 1.8, (2,), 3), (97000, -205000, 1.4, (2, 1), 4)):
    # Next to an opening a tower goes on, down until it is lost and up into the next layer
    low = -190000 if any(math.dist((x, y), c) < 62000 for shape in FAR_LOWER_SHAPES[1:] for c in shape) else -70000
    far_tower(x, y, low, FAR_NEXT if (x, y) == (262000, 158000) else FAR_UPPER + 12000, s, kinds, masses)
    far_root(x, y, FAR_UPPER - 2000, s, 2)
    far_root(x, y, FAR_LOWER + 2000, s * 0.9)
    add('Far/Masses', 'SM_Far_Roots', x, y, FAR_UPPER, yaw=far_rng.uniform(0, 360), scale=(s, s, s * far_rng.uniform(0.9, 1.3)))

# --- Hanging from the upper layer ------------------------------------------------------------

for x, y, s, long in ((112000, -8000, 0.7, 0.55), (150000, -170000, 1.2, 1.1), (462000, 30000, 1.6, 0.8), (350000, 185000, 1.4, 1.1), (72000, 118000, 0.8, 0.6),
                      (520000, 100000, 1.9, 1.0), (222000, 252000, 1.3, 1.0), (160000, 268000, 1.2, 0.9)):
    add('Far/Hanging', 'SM_Far_Hanging', x, y, FAR_UPPER + 2000, yaw=far_rng.uniform(0, 360), scale=(s, s, long))

# --- Bridges and hoses -------------------------------------------------------------------------

far_line('Far/Bridges', 'SM_Far_Bridge', (270000, 10000, 86000), (430000, 118000, 80000), 1.9, 1.9)
far_line('Far/Bridges', 'SM_Far_Bridge', (262000, 158000, 24000), (330000, 270000, 30000), 1.4, 1.4)
far_line('Far/Bridges', 'SM_Far_Bridge', (80000, -80000, 31000), (97000, -198000, 37000), 1.0, 1.0)
far_line('Far/Bridges', 'SM_Far_Bridge', (215000, -145000, 12000), (246000, -62000, 15000), 1.1, 1.1)        # ends in the open
add('Far/Bridges', 'SM_Far_Frame', 249000, -53000, 2000, yaw=70, scale=(0.75, 0.75, 0.9))
add('Far/Bridges', 'SM_Far_Frame', 402000, 92000, FAR_UPPER - 26000, yaw=22, scale=(1.7, 1.7, 1.6))      # at the edge of the hole
far_line('Far/Bridges', 'SM_Far_Bridge', (148000, -64000, -40000), (172000, 24000, -43000), 0.8, 0.8)       # deep in the canyon
far_line('Far/Bridges', 'SM_Far_Bridge', (84000, -62000, -66000), (152000, 12000, -72000), 0.7, 0.7)       # below that one
far_tower(108000, -34000, -200000, -46000, 0.45, masses=2)       # and something that never got as high as the player
far_tower(140000, 190000, -200000, -38000, 0.7, masses=3)
far_tower(133000, -176000, -200000, -52000, 0.6, masses=2)
for p0, p1, w, sag in (((80000, -74000, 80000), (262000, -8000, 98000), 1.0, 1.4), ((126000, 68000, 76000), (262000, 158000, 74000), 1.2, 1.3)):
    far_line('Far/Hoses', 'SM_Far_Hoses', p0, p1, w, sag)

# --- What is still being built --------------------------------------------------------------------


def far_block(x, y, z, sx, sy, sz, yaw=0.0):
    """A place for a block of this size in cm. x and y are its middle, z its bottom."""
    return x, y, z, yaw, sx / 8000, sy / 8000, sz / 5000        # size of SM_Far_Brick


def far_ring(radius, angles, z):
    return [(radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a)), z) for a in angles]


def far_builder(label, x, y, z, rotation, posts, blocks, timing, machine, clearance, rest_reach):
    """`blocks`: steps of blocks in the actor's own directions, from bottom to top. `posts`: (x, y, where the blocks come from)."""
    if not (cls('StratumBuilder') and has('SM_Far_Brick')):
        return
    order = []
    for step in blocks:         # inside a step, every machine takes what is closest to it
        rest = list(step)
        while rest:
            px, py, _ = posts[len(order) % len(posts)]
            order.append(min(rest, key=lambda c: math.hypot(c[0] - px, c[1] - py)))
            rest.remove(order[-1])
    b = spawn(unreal.StratumBuilder, label, 'Demo/Far', x, y, z)
    b.set_actor_rotation(rotation, False)
    put(b, block_mesh=mesh('SM_Far_Brick'), climber_mesh=mesh('SM_Far_Climber'), arm_mesh=mesh('SM_Far_Arm'), lamp_mesh=mesh('SM_LightStrip'),
        lamp=unreal.Transform(location=[-6700, 300, 12700], rotation=unreal.Rotator(), scale=[40, 5, 40]),
        blocks=[unreal.Transform(location=list(at[:3]), rotation=unreal.Rotator(yaw=at[3]), scale=list(at[4:])) for at in order],
        posts=[unreal.Vector(*p) for p in posts], cycle=float(timing[0]), placed_at_start=timing[1], clearance=float(clearance), rest_reach=float(rest_reach),
        machine_scale=float(machine))


def far_build_tower(x, y, z):
    """A tower in the canyon: columns, something between them, a plate on top. Its blocks come up from the space below."""
    steps, u = [], far_rng.uniform
    for i in range(12):
        up, wide, deep = i * 10000, u(7000, 12500), u(7000, 11500)
        columns = [(-wide, -deep), (wide, -deep), (wide, deep), (-wide, deep), (u(-3000, 3000), u(-3000, 3000))]
        steps.append([far_block(*at, up, u(2200, 4200), 2600, 10050) for at in columns if far_rng.random() < 0.85])
        steps.append([far_block(u(-6000, 6000), u(-6000, 6000), up + 50, *far_rng.choice(((9500, 7000, 7600), (15000, 2000, 9000), (2200, 13500, 9300), (12000, 9000, 4000))))
                      for _ in range(far_rng.choice((1, 1, 2)))])
        steps.append([far_block(u(-6500, 6500), u(-5000, 5000), up + 10000, u(16000, 33000), u(16000, 28000), u(1500, 3400))])
    posts = far_ring(29000, (38, 130, 222, 310), -30000)
    far_builder('Far_Builder_Tower', x, y, z, unreal.Rotator(), posts, steps, FAR_BUILD_TOWER, 1.2, 9000, 23000)
    for px, py, _ in posts:
        far_post(x + px, y + py, -160000, FAR_UPPER + 12000, 2100)
    far_tower(x, y, -160000, z - 41000, 1.0, masses=0)


def far_build_bridge(x, y, z):
    """A bridge that grows from the right towards the main tower, along two rails. The actor is turned: its Z is the way the bridge grows, its -X is up."""
    steps, u = [], far_rng.uniform
    for i in range(14):
        on = i * 9000
        steps.append([far_block(0, beside * 5200, on, 2700, 2700, 9050) for beside in (-1, 1)])
        steps.append([far_block(-2300, u(-1500, 1500), on + 600, 1500, u(12500, 19000), 7600)])
        if far_rng.random() < 0.6:
            tall = u(4000, 13000)
            steps.append([far_block(1300 + tall / 2, u(-4500, 4500), on + 1500, tall, u(3000, 8000), u(3000, 6500))])
    up, beside = 11000, 8600
    far_builder('Far_Builder_Bridge', x, y, z, unreal.Rotator(pitch=-90, yaw=-90), [(-up, beside, -4000), (-up, -beside, -4000)], steps, FAR_BUILD_BRIDGE, 0.85, 12000, 15000)
    for v in (-beside, beside):
        far_beam('Far/Posts', (x + v, y, z + up), (TOWER_X + v, 15000, z + up), 1200)
    for on in (118000, 72000):          # what carries the rails until the bridge does: masts with stays
        px = x + (TOWER_X - x) * (y - on) / (y - 15000)
        far_post(px, on, FAR_LOWER - 30000, z + up + 30000, 3000)
        far_beam('Far/Posts', (px - beside - 1500, on, z + up - 900), (px + beside + 1500, on, z + up - 900), 1500)
        for reach in (-36000, -18000, 18000, 36000):
            far_beam('Far/Posts', (px, on, z + up + 28500 - abs(reach) * 0.1), (px, on + reach, z + up), 800)


def far_build_hanging(x, y, z):
    """Something that grows down from the upper layer. The actor stands on its head."""
    steps, u = [], far_rng.uniform
    for i in range(12):
        on, w = i * 10000, 17000 * (1.0 - 0.045 * i)
        steps.append([far_block(u(-3000, 3000), u(-3000, 3000), on, w * u(0.7, 1.3), w * u(0.7, 1.3), 10050)])
        steps.append([far_block(cx * w * 0.8, cy * w * 0.8, on + u(0, 2500), w * u(0.3, 0.7), w * u(0.3, 0.7), u(6000, 19000))
                      for cx, cy in ((-1, 0), (0, 1), (1, 0), (0, -1)) if far_rng.random() < 0.7])
    posts = far_ring(39000, (70, 190, 310), -15000)
    far_builder('Far_Builder_Hanging', x, y, z, unreal.Rotator(roll=180), posts, steps, FAR_BUILD_HANGING, 1.5, 15000, 27000)
    for px, py, _ in posts:
        far_post(x + px, y - py, FAR_LOWER - 15000, z + 20000, 2600)


far_build_tower(178000, -54000, -12000)             # 16 degrees to the left of the main view
far_build_bridge(258000, 158000, 20000)             # comes out from behind the dark tower on the right
far_build_hanging(146000, 166000, FAR_UPPER - 4000)     # straight ahead on the first bridge from the edge

# --- Lights ---------------------------------------------------------------------------------------------
# Few. Warm ones only where somebody could stand.

# Many small ones instead of a few large ones: they show how large the towers are. Smaller than 2 pixels they would glitter.
light_rng = random.Random(33)
for x, y, z, size, rows, columns, gap in ((TOWER_X - 27000, -9000, 61000, 1.0, 7, 5, 2400), (TOWER_X - 28000, 11000, 6000, 1.0, 5, 7, 2300), (TOWER_X - 27000, 5000, 84000, 1.0, 9, 3, 2300),
                                          (TOWER_X - 27000, -4000, 30000, 1.0, 3, 9, 2600), (69000, -76000, 33000, 0.42, 6, 4, 1100), (69000, -70000, 9000, 0.42, 4, 5, 1100),
                                          (113500, 64000, 26000, 0.5, 7, 3, 1300), (240000, 152000, 52000, 1.0, 6, 4, 2600), (406000, 112000, 40000, 1.5, 5, 5, 4000)):
    for i in range(rows):
        for k in range(columns):
            if light_rng.random() < 0.5:
                add('Far/Lights', 'SM_LightStrip', x, y + k * gap, z + i * gap * 1.4, scale=(120 * size, 1.4 * size * light_rng.choice((1, 1, 1.8)), 5.5 * size))
for x, y, z in ((245500, -63000, 17600), (69500, -70000, 21500), (69500, -76500, 21500), (112500, 66000, 41000), (88500, -139000, 36200)):
    add('Far/Lights', 'SM_LightStrip_Warm', x, y, z, scale=(20, 1.6, 14))

# --- The other space behind the wall on the left ------------------------------------------------------


def far_seen(yaw, distance, side=0.0):
    """A place at a distance from the edge, in a direction. `side`: beside that line, to the right."""
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return 10600 + c * distance - n * side, -7500 + n * distance + c * side


FAR_GAP = -29       # direction from the edge
for side, w in ((-118000, 1.75), (70000, 0.9), (-260000, 1.3)):      # turned by 90 degrees, so the ragged side points at the player
    add('Far/Wall', FAR_CEILING[w > 1], *far_seen(FAR_GAP, 470000 - abs(side) * 0.3, side), 52000 + 4000 * w, yaw=180 + FAR_GAP + side / 12000, pitch=90, scale=(1.6, w, 0.8))
for side, z0, z1, s in ((-22000, -60000, 70000, 0.7), (16000, -60000, 45000, 0.55), (-2000, 62000, 150000, 0.5)):
    far_tower(*far_seen(FAR_GAP, 575000, side), z0, z1, s, masses=1, group='Far/Second')
far_line('Far/Second', 'SM_Far_Bridge', (*far_seen(FAR_GAP, 560000, -60000), 30000), (*far_seen(FAR_GAP, 580000, 60000), 36000), 1.2, 1.2)

# Faint shapes inside the glows, or they look like lamps on a last wall
for yaw, away, z0, z1, s in ((23, 505000, -70000, 170000, 0.85), (52, 420000, -70000, 62000, 0.6), (48, 455000, 40000, FAR_UPPER + 12000, 0.7), (-14, 440000, -70000, FAR_UPPER + 12000, 0.8),
                             (29, 560000, -70000, 58000, 0.8), (4, 600000, -70000, 95000, 0.9)):
    far_tower(*far_seen(yaw, away), z0, z1, s, masses=2, group='Far/Second')
add('Far/Hanging', 'SM_Far_Hanging', *far_seen(57, 370000), FAR_UPPER + 2000, yaw=70, scale=(1.3, 1.3, 1.1))

# --- The wall around the shaft --------------------------------------------------------------------------
# The shaft is only a hole in something larger. Low next to the shaft, or it could be seen from inside, through its open top.

for y, z, s in ((-54500, 5000, 0.5), (50500, 7000, 0.5), (-152000, 52000, 1.4), (150000, 50000, 1.4), (-300000, 52000, 1.6), (296000, 52000, 1.6), (-470000, 52000, 1.7), (470000, 52000, 1.7)):
    add('Far/Shore', FAR_CEILING[y > 0], 17000 + 0.02 * abs(y), y, z, yaw=far_rng.uniform(-3, 3), pitch=90, scale=(1.05 if s < 1 else 1.4, s, s * 0.8))
for x, y, _ in PIERS:       # their feet
    far_post(x, y, -90000, -5450, 460, group='Far/Piers')

# --- Flat sides close to the player ------------------------------------------------------------------------
# The ends of the shore beside the shaft and the old volumes around the gate were blank from the platform and the edge.

side_rng = random.Random(909)
for y, out in ((-29500, 1), (25500, -1)):       # the sides of the two closest pieces of the shore
    for i in range(16):
        m = side_rng.uniform(0.16, 0.42)
        add('Far/Sides', side_rng.choice(FAR_MASSES), side_rng.uniform(1000, 17000), y - out * side_rng.uniform(0, 900), -26000 + 5200 * i + side_rng.uniform(-1500, 1500),
            yaw=90 * side_rng.randrange(4), scale=(m, m, m * side_rng.uniform(0.7, 1.9)))
    for i in range(18):         # and the corner that stands against the haze
        m = side_rng.uniform(0.08, 0.26)
        add('Far/Sides', side_rng.choice(FAR_MASSES), 19300 + side_rng.uniform(-900, 700), y - out * side_rng.uniform(-300, 1500), -26000 + 3300 * i + side_rng.uniform(-900, 900),
            yaw=90 * side_rng.randrange(4), scale=(m, m, m * side_rng.uniform(0.6, 1.6)))
    for x in (2600, 6100, 7000, 11900, 15800):
        far_post(x, y + out * 350, -60000 + side_rng.uniform(0, 30000), 48000 + side_rng.uniform(-9000, 9000), side_rng.uniform(350, 900), group='Far/Sides')
    for x, z in ((4500, 14300), (13600, 6900), (9300, 27500)):
        # Small balconies, only to show the size of all this. There is no way to them
        add('Far/Lights', 'SM_LightStrip_Warm', x, y + out * 1000, z + 330, yaw=90, scale=(1, 0.45, 0.8))
        block('Far_Near/Balcony', x - 900, x + 700, *sorted((y - out * 800, y + out * 2100)), z - 60, z, collide=False)
        rail('Far_Near/Balcony', x - 900, y + out * 2080, x + 700, y + out * 2080, z)


def ragged(p0, p1, reach, n, size=(500, 2600)):
    """Blocks of all sizes along an edge of a plain volume, so its outline is no ruler line any more. `reach`: how far they may stick out in x, y and z.
    The closer the player can get, the smaller and the more they are."""
    middle = [(p0[k] + p1[k]) / 2 for k in range(3)]
    n = round(n / min(1.0, max(0.25, keep.distance(middle, middle) / 11000)))
    for i in range(n):
        t = (i + side_rng.random()) / n
        at = [p0[k] + (p1[k] - p0[k]) * t for k in range(3)]
        near = min(1.0, max(0.12, keep.distance(at, at) / 14000))
        w = [side_rng.uniform(*size) * (0.5 if side_rng.random() < 0.5 else 1.0) for _ in range(3)]
        if side_rng.random() < 0.4:         # long ones
            w[side_rng.choice((0, 1, 2, 2))] *= 2.2
        w = [v * near for v in w]
        c = [at[k] + side_rng.uniform(-0.5, 1.0) * reach[k] * near for k in range(3)]
        low, high = [c[k] - w[k] / 2 for k in range(3)], [c[k] + w[k] / 2 for k in range(3)]
        if keep.distance(low, high) > 900:
            block('Far_Near/Edges', low[0], high[0], low[1], high[1], low[2], high[2], collide=False)


for x1, y0, y1, z0, z1 in ((19200, 8500, 33500, -14000, 11000), (15600, 1500, 16500, 17000, 32000), (17400, -32000, -12000, -20000, 0), (16500, -24750, -7250, 20000, 37500)):
    # The old volumes outside, see Walls/Outside: the corners that stand against the haze
    for y, out in ((y0, -1), (y1, 1)):
        ragged((x1, y, z0), (x1, y, z1), (700, 700 * out, 0), 16)
        ragged((x1 - 6000, y, z1), (x1, y, z1), (0, 500 * out, 900), 7)
        ragged((x1 - 6000, y, z0), (x1, y, z0), (0, 500 * out, -900), 7)
    ragged((x1, y0, z1), (x1, y1, z1), (600, 0, 900), 14)
    ragged((x1, y0, z0), (x1, y1, z0), (600, 0, -1200), 14)
if 'grow' in globals():
    for x, y, z, yaw, s in ((12900, 1500, 17300, -90, 1.0), (15600, 5200, 17400, 0, 1.1), (15600, 11800, 18200, 0, 1.2),         # the volume above the platform
                            (12600, 8500, 1500, -90, 0.95), (16700, 8500, 5200, -90, 1.0), (14300, 8500, -3500, -90, 1.1), (12100, 8500, 6700, -90, 0.8),      # the one beside it
                            (13600, -7250, 20400, 90, 1.1), (16500, -12500, 20300, 0, 1.3), (16500, -19500, 21500, 0, 1.4)):       # above the edge
        grow(side_rng.choice(LAYERS), x, y, z, yaw, s, space=700, group='Far_Near/Layers')
    for x0, x1, y0, y1, z, n in ((10900, 15200, 2300, 15800, 17000, 6), (10900, 16000, -24000, -8000, 20000, 8)):
        for _ in range(n):
            grow(f'SM_Hanging_{side_rng.choice("ABC")}', side_rng.uniform(x0, x1), side_rng.uniform(y0, y1), z + side_rng.uniform(0, 90), 90 * side_rng.randrange(4), side_rng.choice((0.3, 0.4, 0.55, 0.8, 1.05)),
                 space=1700, views=False, group='Far_Near/Hanging')

# --- Glow ----------------------------------------------------------------------------------------------

haze('Far_Glow', 480000, 15000, 50000, 125000, 330000, 90000, FAR_HORIZON)
haze('Far_Above', 540000, 20000, 285000, 110000, 260000, 110000, FAR_ABOVE)
haze('Far_Shaft', 330000, 20000, 75000, 95000, 130000, 140000, FAR_SHAFT, top=0.6, pitch=8)
haze('Far_Beam', 345000, 50000, 95000, 42000, 42000, 150000, FAR_BEAM, top=1.0, pitch=14)
haze('Far_Depth', 190000, -15000, -95000, 170000, 120000, 55000, FAR_DEPTH)
haze('Far_Mist', 200000, -10000, -15000, 140000, 190000, 17000, FAR_MIST, noise=0.45, size=3.0)
haze('Far_Second', *far_seen(FAR_GAP, 625000), 50000, 80000, 80000, 85000, FAR_SECOND)
haze('Far_Side', 285000, 330000, 40000, 110000, 130000, 85000, FAR_SIDE)
haze('Far_Depth_Right', 160000, 190000, -85000, 95000, 100000, 50000, [0.9 * v for v in FAR_DEPTH])
haze('Far_Depth_Left', 125000, -190000, -85000, 85000, 90000, 50000, [0.9 * v for v in FAR_DEPTH])
haze('Far_Above_Near', 300000, 20000, 275000, 160000, 200000, 75000, [0.7 * v for v in FAR_ABOVE])
# Thin veils in front of the old volumes beside the platform. Without them they are black holes in the picture
haze('Far_Near_Veil', 17800, 8200, 5000, 3600, 3000, 8500, (0.030, 0.043, 0.060), noise=-1.5)
haze('Far_Near_Under', 13800, 9000, 18200, 4200, 7000, 3000, (0.030, 0.043, 0.060), noise=-1.5)
