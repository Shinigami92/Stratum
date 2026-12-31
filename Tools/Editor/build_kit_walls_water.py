"""Walls of stratum 3, the cisterns, in /Game/Stratum/Greybox: cast concrete that was made for water. Wide smooth bays with the lines and tie holes of the formwork
between slim piers with a groove, one ledge every 10 m, lines where the water stood, lime and rust that ran out of joints and holes. Units are cm. Safe to run again.
Needs build_surfaces.py, build_kit.py and build_kit_round.py.

  SM_Wall_Water_A to _D             as SM_Wall_A: 10 x 10 m, faces +X, origin at the bottom center. Sticks out 38 (piers and gates), the bays are at 0
  SM_Wall_Water_Low_A to _E         the same with lines where the water stood, for the lowest row
  SM_Wall_In_25_Water_..., _Low_... as SM_Wall_In_25_A, a pier at one side of every piece
  SM_Wall_In_60_Water_A to _E       as SM_Wall_In_60_A, two bays. Only for the lake of `cistern`, whose lines are in its material
      _A bays with drain holes, _B and _C only bays, _D a recess with pipes from top to bottom, so it belongs into a column with others of its kind,
      _E a shut gate, only for the lowest row
  SM_Wall_In_6_Water_A to _D        as SM_Wall_In_6. Sticks out 18. _A and _C bays, _B with a pier, _D with a drain hole
  M_Plaster_Wall                    M_Plaster, and what ran down: alpha of the vertices is 0 for rust, 0.5 for nothing, 1 for lime. As many texture samples as M_Plaster
  M_Plaster_Lake                    the same with the lines of the lake at their heights in the map, see lake_lines() in wall_lib.py
round_room(..., style='water') and wall_name('water', ...) of round_place.py know which one belongs where. The narrow plain pieces around openings stay as they are, they look like boards.
"""
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import kit_lib
importlib.reload(kit_lib)   # an open editor would keep the old version
import round_place
importlib.reload(round_place)
import round_lib
importlib.reload(round_lib)
import strata
importlib.reload(strata)
import wall_lib
importlib.reload(wall_lib)
from kit_lib import existing, report, static_mesh
from wall_lib import DOWN, LEFT, RIGHT, UP, Arc, Flat, Wall, hull

RUST, LIME = -1.0, 1.0
LIFTS = ((0, 250, 0.0), (250, 500, 1.3), (500, 750, 0.4), (750, 1000, 1.6))        # one pour of concrete each, (from, to, how far it came forward)
LEDGE = 968, 999.5, 15.0            # the ledge at the upper end, from, to, how deep
PIER = 58, 38.0                     # width and depth
problems = []


# --- The material -------------------------------------------------------------------------------------------------------------------------------

SPILL = '''
const float3 SpillRust = float3(0.082, 0.040, 0.022), SpillLime = float3(0.330, 0.345, 0.305);
'''
CHANGES = (
    # Alpha means something else here
    ('float fromTop = Lower < 0.99 ? 200.0 * Lower : 1000.0;', 'const float spill = 2.0 * Lower - 1.0;\nfloat streak = 0.5;\nfloat fromTop = 1000.0;'),
    # The same sample as before, it also tears up what ran down
    ('run = wall * smoothstep(0.50, 0.74, Texture2DSampleGrad(Clouds, CloudsSampler, p * narrowed, dx * narrowed, dy * narrowed).r);',
     '''const float pulled = Texture2DSampleGrad(Clouds, CloudsSampler, p * narrowed, dx * narrowed, dy * narrowed).r;
        run = wall * smoothstep(0.50, 0.74, pulled);
        streak = lerp(0.5, smoothstep(0.30, 0.70, pulled), near);'''),
    ('if (Water > 0.0)\n', '''const float rusty = saturate(1.10 * saturate(-spill) * lerp(0.35, 1.50, streak) * lerp(0.6, 1.4, clouds.g));
const float limy = saturate(0.95 * saturate(spill) * lerp(0.15, 1.75, streak) * lerp(0.7, 1.3, clouds2.r));
color = lerp(color, SpillRust * bc * lerp(0.7, 1.35, clouds.r), 0.9 * rusty);
color = lerp(color, SpillLime * bc, 0.75 * limy);
Rough = lerp(Rough, 0.80, max(rusty, 0.7 * limy));

if (Water > 0.0)
'''),
)


def wall_material(name='M_Plaster_Wall', more=''):
    """The shader is the one of build_surfaces.py. Only the part of that file is run that explains how, not the one that builds. `more`: HLSL after what ran down."""
    path = os.path.join(HERE, 'build_surfaces.py')
    with open(path, encoding='utf-8') as f:
        source = f.read()
    end = "\nattempt('textures', paint_all)"
    if source.count(end) != 1:
        raise RuntimeError('build_surfaces.py builds from another line now, look for paint_all there')
    surfaces = {'__name__': 'surfaces', '__file__': path}
    exec(compile(source.split(end)[0], path, 'exec'), surfaces)
    skin = surfaces['SKIN']
    for old, new in CHANGES:
        if skin.count(old) != 1:
            raise RuntimeError(f'SKIN of build_surfaces.py changed: {old[:60]}')
        skin = skin.replace(old, new)
    if more:
        end = '\nif (Water > 0.0)\n'
        if skin.count(end) != 1:
            raise RuntimeError('SKIN of build_surfaces.py changed: where its water begins')
        skin = skin.replace(end, more + end)
    surfaces['SKIN'] = SPILL + skin
    return surfaces['skin_material'](name, **surfaces['MATERIALS']['M_Plaster'])


# The walls of the lake with the lines of its water. The same lime as below the joints
LAKE = wall_lib.lake_lines(100.0 * strata.PLACES['cistern']['at'][2]) + '''
color = lerp(color, 0.85 * SpillLime * bc, 0.62 * chalk);
Rough = lerp(Rough, 0.85, chalk);
'''

try:
    COST = wall_material()
    plaster = existing('M_Plaster_Wall')
except Exception as error:          # the walls are right without it, only nothing ran down them
    COST = None
    problems.append(f'M_Plaster_Wall: {str(error)[:400]}')
    plaster = existing('M_Concrete')
try:
    COST = COST, wall_material('M_Plaster_Lake', LAKE)
    lake = existing('M_Plaster_Lake')
except Exception as error:          # then it has no lines
    problems.append(f'M_Plaster_Lake: {str(error)[:400]}')
    lake = plaster


# --- The walls ----------------------------------------------------------------------------------------------------------------------------------

def pier(s, u, wide, deep, z0=0.0, z1=1000.0):
    """Slim, with the groove in front that once held boards against the water."""
    groove = 0.17 * wide
    tone = s.tone(0.02)
    for side, skip in ((-1, (UP, DOWN)), (1, (UP, DOWN))):
        a, b = sorted((u + side * wide / 2, u + side * groove / 2))
        s.block(a, b, z0, z1, deep, bevel=3.5, size=deep, tone=tone, low=0.74, high=1.0, skip=skip)
    s.block(u - groove / 2 - 1, u + groove / 2 + 1, z0, z1, 0.55 * deep, size=0.5 * deep, tone=tone, low=0.35, high=0.42, skip=(LEFT, RIGHT, UP, DOWN))


def formwork(s, u0, u1, holes=(), skip=()):
    """Joints and tie holes of the boards the concrete was poured into. `holes`: (u0, u1, z0, z1) without them"""
    n = max(1, round((u1 - u0) / 122))
    wide = (u1 - u0) / n

    def free(a, b, c, e):
        return not any(a < q[1] + 5 and b > q[0] - 5 and c < q[3] + 5 and e > q[2] - 5 for q in holes)
    for i, (z0, z1, d) in enumerate(LIFTS):
        z1 = min(z1, LEDGE[0])
        for k in range(n):
            u = u0 + wide * k
            if k and free(u - 1, u + 1, z0, z1):
                s.line(u - 0.7, u + 0.7, z0 + 2.4, z1 - 2.4, d + 0.35, 0.60)
            for z in (z0 + 62, z0 + 187):
                if free(u + wide / 2 - 4, u + wide / 2 + 4, z - 4, z + 4):
                    s.disc(u + wide / 2, z, d + 0.4, 3.1, 6, 0.24, 0.0, size=2.2)
        if i:                           # where one pour ended and the next one began
            spans = [(u0, u1)]
            for a, b, c, e in holes:
                if c < z0 + 2 and e > z0 - 2:
                    spans = [q for p, r in spans for q in ((p, min(r, a - 4)), (max(p, b + 4), r)) if q[1] - q[0] > 1]
            for a, b in spans:
                s.line(a, b, z0 - 1.5, z0 + 1.5, max(d, LIFTS[i - 1][2]) + 0.35, 0.45, 2.4)
    return wide


def weather(s, u0, u1, seed_of, many=1.0, holes=()):
    """What came down the bay in all that time."""
    r, wide = seed_of, u1 - u0

    def room(a, w, high, low):
        """Not over a hole and not over another one, or it gets restless"""
        return not any(a - w < q[1] + 6 and a + w > q[0] - 6 and low < q[3] and high > q[2] for q in holes) and \
            not any(abs(a - q[0]) < w + q[1] + 4 and low < q[2] and high > q[3] for q in s.runs)
    for i in range(max(1, round(many * wide / 130))):           # from the joint below the ledge
        w, long, kind = r.uniform(14, 46), r.uniform(150, 720), r.random()
        a = r.uniform(u0 + w + 3, u1 - w - 3)
        if room(a, w, LEDGE[0], LEDGE[0] - long):
            s.run(a, w, LEDGE[0] - 0.5, LEDGE[0] - long, 0.75 * LIME if kind < 0.45 else 0.8 * RUST if kind < 0.65 else 0.0, 0.10 if kind < 0.45 else 0.22 if kind < 0.65 else 0.42)
    for i in range(max(1, round(many * wide / 330))):           # from the joints between the pours
        z, w = LIFTS[r.randrange(1, 4)][0], r.uniform(8, 24)
        a, long = r.uniform(u0 + w + 3, u1 - w - 3), r.uniform(60, 200)
        if room(a, w, z, z - long):
            s.run(a, w, z - 2, z - long, r.choice((0.65 * LIME, 0.65 * LIME, 0.6 * RUST)), 0.12)


def bays(s, deep, wide):
    """Piers of a wall and the bays between them, as (from, to)"""
    half = s.face.half
    feet = [-half + 1 + wide / 2] + ([0.0] if half > 600 else [])
    for u in feet:
        pier(s, u, wide, deep)
        s.corner(u + wide / 2, 1).corner(u - wide / 2, -1)
    s.corner(half, -1, 30, 0.16)                    # the pier of the next piece
    return [(u + wide / 2, v - wide / 2) for u, v in zip(feet, feet[1:] + [half + wide / 2])]


def tides(s):
    s.tide(331, 0.62, 30, 0.10).tide(352, 0.30, 9, 0.05).tide(628, 0.34, 18, 0.05)


def drain_hole(s, u, z, kind, long, r=15):
    s.spout(u, z, 0.0, 11.0, r, 0.74, 10, stain=0.45 * RUST if kind < 0 else 0.25 * LIME, size=11)
    s.disc(u, z, 1.9, r + 9, 10, 0.72, 0.3 * kind, size=6)
    s.run(u, 26, z - 0.6 * r, z - long, 0.95 * kind, 0.25)
    if s.face.half > 200:
        s.run(u + 6, 60, z - r, z - 0.75 * long, 0.25 * kind, 0.28)


def chase(s, u, wide, deep):
    """A recess from top to bottom with pipes in it. Returns the hole."""
    a, b = u - wide / 2, u + wide / 2
    s.recess(a, b, 0.0, 1000.0, deep, 4.0, 0.40, open_ends=True)
    s.pipe(u - 0.20 * wide, -deep + 22, 0, 1000, 17, 12, 0.55 * RUST, low=0.35, high=0.80)
    s.pipe(u + 0.17 * wide, -deep + 17, 0, 1000, 11, 10, 0.12 * LIME, low=0.35, high=0.85)
    s.pipe(u + 0.36 * wide, -deep + 12, 0, 1000, 6, 8, 0.8 * RUST, low=0.35, high=0.75)
    for z in (118, 451, 784):                       # a bar across that holds them
        s.block(a - 1, b + 1, z - 5, z + 5, -8.0, -15.0, bevel=0.8, size=8, low=0.7, high=0.85, stain=0.6 * RUST, skip=(LEFT, RIGHT))
        s.run(a - 9, 8, z + 4, z - 120, 0.8 * RUST, 0.1).run(b + 9, 8, z + 4, z - 90, 0.7 * RUST, 0.1)
    s.block(u - 0.20 * wide - 23, u - 0.20 * wide + 23, 560, 578, -deep + 44, -deep, bevel=1.5, size=12, stain=0.7 * RUST, low=0.4, high=0.8)          # a flange
    return a, b, 0.0, 1000.0


def gate(s, u, wide=200.0, low=96.0, high=250.0, top=790.0):
    """A shut sluice: an iron plate between two guides, and the rod that would lift it. Rust ran out below. Returns where no tie holes go."""
    a, b, rust = u - wide / 2, u + wide / 2, 0.82 * RUST
    for v, side in ((a, -1), (b, 1)):
        s.block(v - 11, v + 11, low - 30, top, 20, bevel=1.8, size=20, low=0.62, high=0.95, stain=0.5 * RUST)
        s.corner(v + side * 11, side, 26, 0.24, low - 30, top)
    s.block(a + 10, b - 10, low, low + high, 9, bevel=1.5, size=30, low=0.55, high=0.88, stain=rust, skip=(LEFT, RIGHT))
    for k in range(4):
        z = low + high * (k + 0.5) / 4
        s.block(a + 12, b - 12, z - 7, z + 7, 17, 8.0, bevel=1.5, size=9, low=0.6, high=0.98, stain=rust, skip=(LEFT, RIGHT))
    s.block(u - 12, u + 12, low + 8, low + high + 26, 19.5, 8.0, bevel=1.5, size=10, low=0.6, high=0.98, stain=rust)
    s.block(a - 24, b + 24, low - 52, low - 30, 26, bevel=3.0, size=20, low=0.62, high=1.0, stain=0.12 * LIME)               # the sill
    s.block(a - 18, b + 18, top - 2, top + 30, 30, bevel=2.5, size=24, low=0.60, high=0.98, stain=0.5 * RUST)                # and what the rod hangs on
    s.pipe(u, 14, low + high + 20, top + 1, 3.6, 8, rust, size=7)
    s.spout(u, top + 14, 28, 38, 21, 0, 12, stain=rust, size=14)
    s.run(a + 34, 26, low - 52, 1.0, 0.95 * RUST, 0.2).run(b - 52, 38, low - 52, 1.0, 0.8 * RUST, 0.25).run(u + 6, 30, low - 52, 1.0, 0.7 * LIME, 0.1)
    s.run(a - 10, 24, low - 30, 1.0, 0.0, 0.35)
    return a - 24, b + 24, low - 52, top + 30


def water(face, kind, seed, low):
    """One panel of 10 m height. `low`: with lines of the water. Returns the shape and its collision."""
    s = Wall(face, seed)
    half = face.half
    if low:
        tides(s)
    wide, deep = PIER
    found, clear = bays(s, deep, wide), []
    if kind == 'D':
        a, b = found[-1]
        clear = [chase(s, a + 0.62 * (b - a), 128.0, 56.0)]
    if kind == 'E':
        a, b = found[0]
        clear = [gate(s, a + 0.5 * (b - a))]
    for i, (a, b) in enumerate(found):
        formwork(s, a, b, clear)
        if kind == 'A':
            at = [a + t * (b - a) for t in ((0.27, 0.76) if b - a > 700 else (0.36,) if i == 0 else (0.68,))]
            for k, u in enumerate(at):
                drain_hole(s, u, (612, 398)[(i + k) % 2], (RUST, LIME)[(i + k + seed) % 2], s.random.uniform(300, 390))
        weather(s, a, b, s.random, 1.0 if kind not in 'BC' else 1.4, clear)
    s.fields(-half, half, LIFTS)
    s.slab()
    spans = [(-half, half)] if kind != 'D' else [(-half, clear[0][0] - 4), (clear[0][1] + 4, half)]
    tone = s.tone(0.02)
    for a, b in spans:
        s.block(a, b, *LEDGE, bevel=3.0, size=LEDGE[2], tone=tone, low=0.72, high=1.0, stain=0.10 * LIME)
    feet = [-half + 1 + wide / 2] + ([0.0] if half > 600 else [])
    bodies = [(-half, half, 0, 1000, -100, 6), *((u - wide / 2, u + wide / 2, 0, 1000, 0, deep) for u in feet)]
    if kind == 'E':
        bodies.append((*clear[0], 0, 30))
    return s, hull(face, bodies)


def small(kind, seed):
    """For the rooms of 6 m: hardly wider than two boards, so only every fourth one has a pier."""
    face = Arc(6)
    s, half = Wall(face, seed), face.half
    s.tide(331, 0.55, 30, 0.10).tide(352, 0.28, 9, 0.05)
    a, b = -half, half
    bodies = [(-half, half, 0, 1000, -100, 4)]
    if kind == 'B':
        pier(s, 0.0, 50, 18)
        s.corner(25, 1, 36).corner(-25, -1, 36)
        bodies.append((-25, 25, 0, 1000, 0, 18))
    for z0, z1, d in LIFTS:
        z1 = min(z1, 974)
        if kind != 'B':
            for u in (-half + 0.7, -half / 3, half / 3):
                s.line(u - 0.7, u + 0.7, z0 + 2.4, z1 - 2.4, d * 0.6 + 0.35, 0.60)
            for u in (-half * 0.66, 0.0, half * 0.66):
                for z in (z0 + 62, z0 + 187):
                    if kind != 'D' or abs(u) > 1 or abs(z - 437) > 40:
                        s.disc(u, z, d * 0.6 + 0.4, 2.8, 6, 0.24, 0.0, size=2.2)
        if z0:
            s.line(a, b, z0 - 1.5, z0 + 1.5, 1.2, 0.45, 2.4)
    if kind == 'D':
        drain_hole(s, 0.0, 430, (RUST, LIME)[seed % 2], 330, 13)
    r = s.random
    for i in range({'A': 2, 'B': 1, 'C': 3, 'D': 1}[kind]):
        w, long, kind_of = r.uniform(12, 26), r.uniform(160, 600), r.random()
        u = r.uniform(a + w + 1, b - w - 1) if kind != 'B' else half - w - 6
        s.run(u, w, 973, 973 - long, 0.7 * LIME if kind_of < 0.5 else 0.75 * RUST if kind_of < 0.7 else 0.0, 0.12 if kind_of < 0.5 else 0.35)
    s.fields(-half, half, [(z0, z1, 0.6 * d) for z0, z1, d in LIFTS])
    s.slab()
    s.block(-half, half, 974, 999.5, 9.0, bevel=2.0, size=12, tone=0.135, low=0.72, high=1.0, stain=0.10 * LIME)
    return s, hull(face, bodies)


meshes = {}


def add(name, made, material=plaster):
    shape, bodies = made
    meshes[name] = static_mesh(name, shape, material, bodies)


for i, letter in enumerate('ABCDE'):
    for low in (False, True) if letter != 'E' else (True,):
        name = f'Water_Low_{letter}' if low else f'Water_{letter}'
        add(f'SM_Wall_{name}', water(Flat(), letter, 31 + i, low))
        add(f'SM_Wall_In_25_{name}', water(Arc(25), letter, 41 + i, low))
    add(f'SM_Wall_In_60_Water_{letter}', water(Arc(60), letter, 51 + i, False), lake)
for i, letter in enumerate('ABCD'):
    add(f'SM_Wall_In_6_Water_{letter}', small(letter, 61 + i))
RESULT = {'problems': problems, 'cost of M_Plaster_Wall': COST, **report(meshes)}
