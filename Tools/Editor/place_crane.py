"""Stratum 1, the gantry under the south wall: from the pier to the engine hall, two levers around the winch of the long lift, then along the wall
as far as the rails go, on through the loft and over a ledge to the lobby of the lift, and a small lift from there back to the first ledge. Units are cm, coordinates of the shaft.

  pier      (-1000, -3000, -4000) to the platform at (-419, -7000)        hall   behind the wall at -Y, x 3400 to 6600, floors at -4500, -4000, -3500
  gantry    along X at y = -8300, stops at x = -5600, -419 and 5000        lobby  behind the wall at -X, y -4900 to -3100, z -4800
"""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import place_lib
import round_place as rp
importlib.reload(place_lib)
importlib.reload(rp)
import rope_lib
importlib.reload(rope_lib)
import shaft_look as look
importlib.reload(look)
from place_lib import ACT, CLIP, COLD, L

p = place_lib.Place('crane')
r = p.rng
W, Z = 10000, -4000
LINE = -8300                                # y of the gantry
WEST, EAST = -5600, 5000                    # its ends
OLD = -9000                                 # the dock in the west, where it can't get to any more


def cable(group, a, b, thick=1.0):
    flat = math.dist(a[:2], b[:2])
    p.add(group, 'SM_Cable', *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], flat)), scale=(math.dist(a, b) / 1000, thick, thick))


def wall(group, side, plane, u0, u1, z0, z1, holes=(), thick=60, skin=True):
    """A wall whose face lies at `plane` and looks towards `side`. `holes`: (u0, u1, z0, z1). `skin`: the panels of the shaft on its face."""
    out, yaw = 1 if side[0] == '+' else -1, {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    us = sorted({u0, u1, *(u for h in holes for u in h[:2])})
    for a, b in zip(us, us[1:]):
        at = z0
        for low, high in sorted((h[2], h[3]) for h in holes if h[0] <= a and b <= h[1]) + [(z1, z1)]:
            if low - at > 1:
                q = sorted((plane - out * (6 if skin else 0), plane - out * thick))
                p.block(group, *((*q, a, b) if side[1] == 'x' else (a, b, *q)), at, low)
                if skin:
                    nu, nz = max(1, round((b - a) / 1000)), max(1, round((low - at) / 1000))
                    for i in range(nu):
                        for k in range(nz):
                            u = a + (b - a) * (i + 0.5) / nu
                            p.add(group + '_Skin', f'SM_Wall_Shaft_{"ABC"[(i + 2 * k + int(-a)) % 3]}', *((plane, u) if side[1] == 'x' else (u, plane)), at + (low - at) * k / nz, yaw=yaw,
                                  scale=(0.55, (b - a) / nu / 1000, (low - at) / nz / 1000), collide=True)
            at = max(at, high)


def conduit(group, *points, k=1.2):
    """Thin pipe along the axes from point to point: from a post towards what its button moves."""
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        long = math.dist((x0, y0, z0), (x1, y1, z1))
        p.add(group, 'SM_Conduit', x0, y0, z0, yaw=math.degrees(math.atan2(y1 - y0, x1 - x0)) if abs(z1 - z0) < 1 else 0, pitch=0 if abs(z1 - z0) < 1 else math.copysign(90, z1 - z0), scale=((long + 2.6) / 100, k, k))


def iron(group, x0, x1, y0, y1, z0, z1, collide=False):
    """Like p.block, but painted steel at any size."""
    p.add(group, 'SM_Bar', (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, scale=((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100), collide=collide)


def flight(group, x, y, z, yaw, rails, strings):
    """SM_Stair, whose railings are part of its mesh, with railings and stringers only where there is room for them: at these distances from its middle, + is to the right when going up.
    What one feels and hears is still SM_Stair, which nobody sees, so no side is open."""
    a, pitch, long = math.radians(yaw), 32.005, 943.4

    def put(mesh, u, v, up, size, tilt=0.0, where=group, collide=False):
        p.add(where, mesh, x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), z + up, yaw=yaw, pitch=tilt, scale=[k / 100 for k in size], collide=collide)

    p.add(CLIP, 'SM_Stair', x, y, z, yaw=yaw, collide=True)
    for i in range(25):
        put('SM_Bar', 32 * (i + 0.5), 0, 20 * (i + 1) - 4, (35, 290, 8))
    for v in strings:
        put('SM_Bar', 400, v, 235, (long, 10, 40), pitch)
    for v in rails:
        for h in (55, 110):
            put('SM_Bar', 400, v, 250 + h, (long, 5, 5), pitch)
        for u in range(50, 800, 100):
            put('SM_Bar', u, v, u * 0.625 + 55, (4.6, 4.6, 110))
        put('SM_Block', 400, v, 300, (long, 10, 110), pitch, CLIP, True)


def rides(label, mesh, x, y, z, solid=False, seen=True, turned=None, **more):
    """Something that lies or hangs on the gantry and comes along. `solid`: one bumps into it, also while it moves. `turned`: roll, pitch, yaw."""
    a = p.single(label, mesh, x, y, z, folder='Mechanisms', **more)
    c = a.static_mesh_component
    if solid:
        c.set_collision_profile_name('BlockAll')
    c.set_visibility(seen)
    c.set_hidden_in_game(not seen)
    if turned:
        a.set_actor_rotation(unreal.Rotator(roll=turned[0], pitch=turned[1], yaw=turned[2]), False)
    return p.attach(a, gantry)


def lamp_that_rides(label, at, out, along, length, turned):
    """A strip of light in its housing, like place_lib.strip makes them for walls. `at`: the middle of where it is screwed on, `out` points away from there, `along` is where its length goes."""
    def part(name, mesh, scale, t=0.0, away=0.0):
        rides(label + name, mesh, *(at[k] + out[k] * away + along[k] * t for k in range(3)), scale=scale, turned=turned)

    high, panes = 0.5, max(2, round(length / 55))
    part('', 'SM_LightStrip_Warm', (1, length / 400, high), away=7.5)
    part('_Tray', 'SM_Lamp_Tray', (1, (length + 5) / 100, high + 0.05))
    for i, side in enumerate((-1, 1)):
        part(f'_End_{i}', 'SM_Lamp_End', (1, 1, high + 0.05), side * (length / 2 + 4.7))
    for i in range(1, panes):
        part(f'_Clip_{i}', 'SM_Lamp_Clip', (1.08, 1, high + 0.05), length * (i / panes - 0.5))


def bright(label, group, y, x0, x1, z0, z1, deep, color, bars, noise=-0.9):
    """An opening in a back wall, and behind it a closed room with pale mist: what stands in front of it is black. `bars`: x of the bars in it. Nobody gets through."""
    floor, top = z0 - 40, z1 + 40
    for q in ((x0 - 60, x1 + 60, y - deep - 40, y - deep, floor, top), (x0 - 100, x0 - 60, y - deep - 40, y - 59, floor, top), (x1 + 60, x1 + 100, y - deep - 40, y - 59, floor, top),
              (x0 - 100, x1 + 100, y - deep - 40, y - 59, floor - 30, floor), (x0 - 100, x1 + 100, y - deep - 40, y - 59, top, top + 30)):
        p.block(f'{group}/Behind', *q, collide=False)
    for x in bars:
        p.block(f'{group}/Bars', x - 7, x + 7, y - 38, y - 18, z0 - 6, z1 + 6, collide=False)
    n = max(2, round((z1 - z0) / 260))
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        p.block(f'{group}/Bars', x0 - 6, x1 + 6, y - 42, y - 14, z - 9, z + 9, collide=False)
    p.block(CLIP, x0 - 5, x1 + 5, y - 30, y, z0 - 5, z1 + 5)
    p.haze(label, (x0 + x1) / 2, y - deep * 0.62, (z0 + z1) / 2, (x1 - x0) * 0.62, deep * 0.36, (z1 - z0) * 0.62, color, noise=noise)


# --- 1. The pier and the platform where the gantry waits ----------------------------------------------------

way = rp.way((-1000, -3000, Z), -90, (1500, 20), (1700, -20), 1200)
PX = way[-1][0]
Y_END = way[-1][1]
p.rows('Pier', rp.curve(way, 'bridge', 30))
p.block('Pier/Platform', PX - 420, PX + 420, LINE + 710, Y_END + 5, Z - 40, Z)
for x in (PX - 400, PX, PX + 400):
    p.block('Pier/Platform', x - 15, x + 15, LINE + 720, Y_END - 4, Z - 86, Z - 39, collide=False)
for a in ((PX - 411, LINE + 710, PX - 411, Y_END), (PX + 411, LINE + 710, PX + 411, Y_END), (PX - 420, LINE + 719, PX - 125, LINE + 719), (PX + 125, LINE + 719, PX + 420, LINE + 719),
          (PX - 420, Y_END - 4, PX - 200, Y_END - 4), (PX + 200, Y_END - 4, PX + 420, Y_END - 4)):
    p.rail('Pier/Rail', *a, Z)
for x in (PX - 380, PX + 380):              # it hangs from the same beams as the rails of the gantry
    for y in (LINE + 760, Y_END - 60):
        p.turned('Pier/Rods', x, y, -2600, 8, 8, 1440, 0, collide=False)
    p.block('Pier/Rods', x - 20, x + 20, LINE + 700, Y_END, -2640, -2600, collide=False)
p.block('Pier/Rods', PX - 420, PX + 420, Y_END - 90, Y_END - 40, -2602, -2540, collide=False)
for t, (x, y, _) in enumerate(rp.curve_points(way, 'bridge', 30, 900)[1:-1]):
    if t % 2 == 0:
        for side in (-215, 215):
            p.turned('Pier/Rods', x + side, y, 1200, 6, 6, 5300, 0, collide=False)
        p.block('Pier/Rods', x - 240, x + 240, y - 14, y + 14, 1198, 1226, collide=False)
        away = math.hypot(x, y)                 # and from there to the pillar
        p.turned('Pier/Rods', x * (1 + 1150 / away) / 2, y * (1 + 1150 / away) / 2, 1250, away - 1150, 24, 26, math.degrees(math.atan2(y, x)), collide=False)
p.turned('Pier/Post', PX - 330, Y_END - 140, Z + 215, 40, 130, 215, 0)
p.sphere('Sphere_Crane', PX - 310, Y_END - 140, Z, 0, view=-90)
p.add('Pier/Post', 'SM_Post_Pipes', PX + 245, LINE + 765, Z, yaw=180, collide=True)
conduit('Pier/Conduit', (PX + 265, LINE + 765, Z + 4), (PX + 372, LINE + 765, Z + 4), (PX + 372, LINE + 765, Z + 900))          # along the rod it hangs from, up to the rails
p.button('Button_Crane_Pier', PX + 245, LINE + 765, Z + 125, 180, [(L('Gantry'), ACT.MOVE_TO_REST, 0)])

# --- 2. Rails on brackets, and the gantry -----------------------------------------------------------------------

for y in (LINE - 1000, LINE + 1000):
    for z0, z1, wide in ((Z + 902, Z + 914, 60), (Z + 914, Z + 968, 14), (Z + 968, Z + 980, 60)):
        for i in range(7):
            a, b = -6250 + 1764 * i, -6250 + 1764 * (i + 1)
            p.block('Rails', a, b, y - wide / 2, y + wide / 2, z0, z1, collide=False)
        p.block('Rails', -9700, -8480 + y % 7 * 40, y - wide / 2, y + wide / 2, z0, z1, collide=False)            # what is left of them in the west
    x, z = -6250, Z + 941                       # where they tore, the part that is still in use bends down
    for k, (long, down) in enumerate(((240, 24), (150, 52))):
        c, s = math.cos(math.radians(down)), math.sin(math.radians(down))
        for up, wide, thick in ((-33, 60, 12), (0, 14, 58), (33, 60, 12)):
            along = long / 2 - 7                # each begins a bit inside the one before
            p.add('Rails', 'SM_Block', x - along * c - up * s, y, z - along * s + up * c, pitch=down, scale=((long + 14) / 100, (wide - 1 - k) / 100, thick / 100))
        x, z = x - long * c, z - long * s
RAILS_END = 6040                            # the last arm. The gantry stops 6 m before it
for x in (*range(-9400, 6000, 1300), RAILS_END):
    if -8600 < x < -6300:                   # torn out with the rails
        continue
    p.add('Rails/Arms', 'SM_Crane_Arm', x, -W, Z + 981, yaw=90)
# There was a second gantry. It took the rails and a piece of the ledge with it when it fell, and now it hangs by one of its carriages from what is left of them, 4.5 m away from where one walks. It is
# steeper than anybody can stand on, and what has slipped off its deck is gone
BENT = -8335, LINE + 1000, Z + 862              # the end of the rail that holds it
for y, x in ((LINE - 1000, -8360), (LINE + 1000, -8440)):       # the rails in the west are bent down as well
    z = Z + 941
    for k, (long, down) in enumerate(((130, 22), (90, 44))):
        c, s = math.cos(math.radians(down)), math.sin(math.radians(down))
        for up, wide, thick in ((-33, 60, 12), (0, 14, 58), (33, 60, 12)):
            along = long / 2 - 7
            p.add('Rails', 'SM_Block', x + along * c + up * s, y, z - along * s + up * c, pitch=-down, scale=((long + 14) / 100, (wide - 1 - k) / 100, thick / 100))
        x, z = x + long * c, z - long * s
FALLEN = -30.0, -38.0, 35.0                     # roll, pitch, yaw


def turned_axes(roll, pitch, yaw):
    (sr, cr), (sp, cp), (sy, cy) = ((math.sin(math.radians(v)), math.cos(math.radians(v))) for v in (roll, pitch, yaw))
    return (cp * cy, cp * sy, sp), (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp), (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)


def on_wreck(x, y, z, start=(0.0, 0.0, 0.0)):
    return tuple(start[k] + sum(v * axis[k] for v, axis in zip((x, y, z), turned_axes(*FALLEN))) for k in range(3))


ORIGIN = tuple(b - v for b, v in zip(BENT, on_wreck(-374, 1000, 872)))
for mesh in ('SM_Crane_Wreck', 'SM_Crane_Wreck_Red'):
    p.add('West/Wreck', mesh, *ORIGIN, roll=FALLEN[0], pitch=FALLEN[1], yaw=FALLEN[2], collide=mesh == 'SM_Crane_Wreck')
for x, y in ((-404, 1000), (-330, 1000), (-404, -1000), (330, -1000), (404, 1000)):           # some of its wheels are missing
    p.add('West/Wreck', 'SM_Crane_Wheels', *on_wreck(x, y, 890, ORIGIN), roll=FALLEN[0], pitch=FALLEN[1], yaw=FALLEN[2])
p.block('West/Wreck', -8352, -8296, LINE - 1036, LINE - 964, Z + 892, Z + 990, collide=False)       # a clamp around the rail
for k, (x, y) in enumerate(((-374, -1000), (-374, -960))):         # somebody has tied up its other corner, so that it stays there
    cable('West/Wreck', (-8330 + 12 * k, LINE - 1000 + 30 * k, Z + 884), on_wreck(x, y, 872, ORIGIN), 1.1)
a = on_wreck(300, 250, 806, ORIGIN)             # and its rope still hangs down
cable('West/Wreck', a, (a[0], a[1], a[2] - 2300), 0.6)
# In the east the next piece of the rail hangs straight down, on the plates that joined the two
x, z = -6566, Z + 716
for up, wide, thick in ((-33, 58, 12), (0, 13, 58), (33, 58, 12)):
    c, s = math.cos(math.radians(83)), math.sin(math.radians(83))
    p.add('Rails', 'SM_Block', x - 260 * c - up * s, LINE + 1000, z - 260 * s + up * c, pitch=83, scale=(4.9, wide / 100, thick / 100))
for y in (-10, 10):
    p.add('Rails', 'SM_Block', x + 2, LINE + 1000 + y, z + 4, pitch=68, scale=(0.9, 0.05, 0.36))

# In the east a girder closes the rails, and in front of it every rail has a stop with a buffer, at the height of the carriages
p.block('Rails/Arms', RAILS_END + 28, RAILS_END + 84, LINE - 1085, LINE + 1085, Z + 872, Z + 1010, collide=False)
for y in (LINE - 1000, LINE + 1000):
    p.block('Rails/Arms', RAILS_END - 140, RAILS_END - 40, y - 62, y + 62, Z + 796, Z + 940, collide=False)
    p.turned('Rails/Arms', RAILS_END - 4, y, Z + 900, 150, 34, 30, 0, pitch=36, collide=False)      # leans on the girder
    p.add('Rails/Arms', 'SM_Pipe', RAILS_END - 260, y, Z + 846, pitch=-90, scale=(0.2, 0.2, 0.14))
    p.block('Rails/Arms', RAILS_END - 276, RAILS_END - 254, y - 26, y + 26, Z + 820, Z + 872, collide=False)
p.turned('Rails/Arms', RAILS_END - 640, LINE, Z + 1046, 2370, 26, 26, 59, collide=False)            # a brace between the last two arms
p.add('Rails/Arms', 'SM_LightStrip_Warm', RAILS_END + 26, LINE, Z + 940, yaw=180, scale=(1.5, 0.35, 1.0))

gantry = p.mover('Gantry', 'SM_Crane_Gantry', WEST, LINE, Z, (EAST - WEST, 0, 0), 420, sounds='lift', acceleration=55.0, rest_part=(PX - WEST) / (EAST - WEST), sound_radius=5000.0)
lever = p.lever('Lever_Crane', WEST + 317, LINE - 330, Z + 125, 180, [(L('Gantry'), ACT.TOGGLE, 0.5)], once=False)
p.attach(lever, gantry)
p.attach(p.single('Gantry_Red', 'SM_Crane_Gantry_Red', WEST, LINE, Z, folder='Mechanisms'), gantry)
rolls = [p.attach(p.single(f'Gantry_Wheels_{i}_{k}', 'SM_Crane_Wheels', WEST + x, LINE + y, Z + 890, folder='Mechanisms'), gantry) for i, x in enumerate((-404, -330, 330, 404)) for k, y in enumerate((-1000, 1000))]
rope_lib.run(p, 'Follow_Gantry', 'Gantry', (), [(w, 17.0) for w in rolls])
# What lies on its deck, beside the way
for name, mesh, x, y, yaw, k in (('Crate_0', 'SM_Crate_Wood', -290, 420, 12, 1.5), ('Crate_1', 'SM_Crate_Wood', -210, 480, 80, 1.3), ('Crate_1_Bands', 'SM_Crate_Wood_Bands', -210, 480, 80, 1.3), ('Crate_0_Bands', 'SM_Crate_Wood_Bands', -290, 420, 12, 1.5),
                                 ('Hose', 'SM_Hose_Coil', -280, -420, 30, 1.6), ('Hose_Ends', 'SM_Hose_Coil_Ends', -280, -420, 30, 1.6)):
    rides(f'Gantry_{name}', mesh, WEST + x, LINE + y, Z + (0 if 'Crate' in name else 1), solid=mesh == 'SM_Crate_Wood', yaw=yaw, scale=(k, k, k))
for i in (0, 1):                                # the hose has no collision of its own. Low enough to step over
    rides(f'Gantry_Hose_Solid_{i}', 'SM_Block', WEST - 280, LINE - 420, Z + 11, solid=True, seen=False, yaw=30 + 45 * i, scale=(0.74, 0.74, 0.2))
for i, (x, y) in enumerate(((-362, -674), (-362, 674), (362, -674), (362, 674))):          # a small lamp at each foot of the frame, upright on the post, so one sees the deck and its edges
    lamp_that_rides(f'Gantry_Foot_{i}', (WEST + x, LINE + y, Z + 84), (math.copysign(1, -x), 0, 0), (0, 0, 1), 90, (90, 0, 0 if x < 0 else 180))
# Half way a mass has grown over the rails. For a moment the ride is dark and close, then the shaft opens again
MX = 1900                                   # not further west, there it would stand between the window of the loft and the lamps
for x0, x1, y0, y1, z0, z1 in ((-560, 560, -7110, -6250, Z - 3000, Z + 1900), (-420, 720, -6400, -5900, Z - 1900, Z + 900), (-680, 400, -7000, -6100, Z - 1200, Z + 300),
                               (-500, 500, -W, -7109, Z + 1070, Z + 1560), (-320, 620, -9700, -6800, Z + 1400, Z + 1690), (-320, 620, -9700, -6800, Z + 1905, Z + 1980), (-320, 620, -9700, -9010, Z + 1689, Z + 1906),
                               (-320, 620, -8210, -6800, Z + 1689, Z + 1906), (-200, 200, -7118, -6600, Z - 3900, Z - 2990)):
    p.block('Ride/Mass', MX + x0, MX + x1, y0, y1, z0, z1, collide=False)
# The rope of the winch goes through its upper part: in through one framed hole and out through another, and between them one looks into a dark gap from wall to wall
for x, out, y in ((620, 1, -8792), (-320, -1, -8433)):
    a, b = sorted((MX + x - out * 60, MX + x))
    p.block('Ride/Mass', a, b, -9011, y - 78, Z + 1688, Z + 1907, collide=False)
    p.block('Ride/Mass', a, b, y + 78, -8209, Z + 1688, Z + 1907, collide=False)
    a, b = sorted((MX + x - out * 64, MX + x + out * 9))
    for y0, y1, z0, z1 in ((y - 96, y - 70, 1690, 1905), (y + 70, y + 96, 1690, 1905), (y - 71, y + 71, 1883, 1905), (y - 71, y + 71, 1690, 1742)):
        iron('Ride/Slot', a, b, y0, y1, Z + z0, Z + z1)
    for dy in (-83, 83):                        # its bolts
        for z in range(1712, 1900, 58):
            p.add('Ride/Slot', 'SM_Crane_Bolt', MX + x + out * 9, y + dy, Z + z, yaw=0 if out > 0 else 180)
for x in (-400, -110, 180, 450):
    p.block('Ride/Mass_Ribs', MX + x - 24, MX + x + 24, -7126, -7100, Z - 2900, Z + 1072, collide=False)
    p.block('Ride/Mass_Ribs', MX + x - 24, MX + x + 24, -W, -7105, Z + 1052, Z + 1072, collide=False)
for x, y, s in ((0, -6600, 0.42), (400, -7000, 0.3)):
    p.add('Ride/Mass', 'SM_Hanging_C', MX + x, y, Z - 2980, yaw=90, scale=(s, s, s))


def clad(side, plane, u0, u1, z0, z1, deep=0.8):
    """The panels of the shaft on one side of the mass. Nobody can touch them."""
    yaw = {'+x': 0, '-x': 180, '+y': 90, '-y': -90}[side]
    n = max(1, round((z1 - z0) / 1000))
    for k in range(n):
        at = (plane, (u0 + u1) / 2) if side[1] == 'x' else ((u0 + u1) / 2, plane)
        p.add('Ride/Mass_Skin', f'SM_Wall_Shaft_{"ABC"[(k + int(plane)) % 3]}', *at, z0 + (z1 - z0) * k / n, yaw=yaw, scale=(deep, (u1 - u0) / 1000, (z1 - z0) / n / 1000))


clad('-x', MX - 560, -7110, -6250, Z - 3000, Z + 1900)
clad('+x', MX + 560, -7110, -6400, Z - 3000, Z + 1900)
clad('-y', -7110, MX - 560, MX + 560, Z - 3000, Z + 1070, 0.5)      # the gantry passes 1.3 m from this side
clad('+y', -5900, MX - 420, MX + 720, Z - 1900, Z + 900)
clad('+y', -6250, MX - 560, MX + 560, Z + 900, Z + 1900)
clad('+y', -6250, MX - 560, MX + 560, Z - 3000, Z - 1900)
clad('+x', MX + 720, -6400, -5900, Z - 1900, Z + 900)
clad('-x', MX - 420, -6250, -5900, Z - 1900, Z + 900)
clad('-x', MX - 680, -7000, -6100, Z - 1200, Z + 300)               # what grew out of its west side
clad('+y', -6100, MX - 680, MX - 420, Z - 1200, Z + 300)
p.block('Ride/Mass_Ribs', MX - 715, MX - 420, -7010, -6070, Z + 262, Z + 306, collide=False)
p.block('Ride/Mass_Ribs', MX - 715, MX - 420, -7010, -6070, Z - 1206, Z - 1150, collide=False)
# What tells how large it is: pipes, ledges with a railing, and one window where somebody left the light on
for x, y, yaw, s, z0, z1 in ((MX - 606, -6330, 180, 0.62, -3000, 2300), (MX - 596, -6420, 180, 0.34, -3000, 1500), (MX - 600, -7060, 180, 0.4, -1200, 2050), (MX + 612, -6480, 0, 0.62, -3000, 2150),
                             (MX + 600, -6590, 0, 0.36, -1600, 1700), (MX - 260, -5852, 90, 0.5, -1900, 1400), (MX + 330, -5856, 90, 0.36, -1900, 1100)):
    n = max(1, round((z1 - z0) / 1000))
    for k in range(n):
        p.add('Ride/Mass_Pipes', 'SM_Pipe', x, y, Z + z0 + (z1 - z0) * k / n, yaw=yaw, scale=(s, s, (z1 - z0) / n / 1000))
for x, y, z, yaw, s in ((MX - 575, -6760, 560, 180, 0.8), (MX - 695, -6560, -560, 180, 0.62), (MX - 575, -6800, 1420, 180, 0.6), (MX + 575, -6800, 700, 0, 0.8), (MX + 575, -6700, -420, 0, 0.62), (MX + 130, -5885, 330, 90, 0.7)):
    p.add('Ride/Mass_Ledges', 'SM_Balcony', x, y, Z + z, yaw=yaw, scale=(s, s, s))
    if z != 560:
        p.add('Ride/Mass_Ledges', 'SM_Door_Blind', x, y, Z + z + 1, yaw=yaw, scale=(0.4, 0.42, 0.5))
p.add('Ride/Mass_Ledges', 'SM_Door_Glow', MX - 607, -6760, Z + 640, yaw=180, scale=(1, 0.46, 0.4))
p.block('Ride/Mass_Ledges', MX - 616, MX - 560, -6764, -6756, Z + 636, Z + 784, collide=False)
for z0, z1 in ((618, 640), (780, 800)):
    p.block('Ride/Mass_Ledges', MX - 624, MX - 560, -6850, -6670, Z + z0, Z + z1, collide=False)
p.haze('Crane_Window', MX - 640, -6760, Z + 700, 170, 230, 190, (0.034, 0.020, 0.009), noise=-1.6)
# It was once higher. What is left of its walls ends at different heights, with the iron still in it
for x0, x1, y0, y1, top in ((-560, -470, -7110, -6700, 520), (-560, -480, -6700, -6480, 250), (-470, -180, -7110, -7020, 330), (-180, 90, -7110, -7030, 610), (90, 300, -7110, -7010, 190), (420, 560, -7110, -6760, 400),
                            (470, 560, -6760, -6420, 700), (-560, -330, -6340, -6250, 380), (-330, 60, -6330, -6250, 150), (60, 380, -6345, -6250, 470), (-120, 40, -6760, -6600, 820)):
    p.block('Ride/Mass_Top', MX + x0, MX + x1, y0, y1, Z + 1880, Z + 1900 + top, collide=False)
for x, y, z, long, yaw, pitch in ((-520, -6900, 500, 190, 200, 70), (-50, -7070, 590, 230, 100, 62), (515, -6600, 680, 260, 20, 58), (220, -6300, 450, 200, 300, 66), (-40, -6680, 800, 300, 150, 74), (-430, -6300, 360, 170, 250, 50)):
    for k in (-1, 0, 1):
        p.turned('Ride/Mass_Iron', MX + x + 26 * k, y + 14 * k, Z + 1900 + z + 9 * k, long - 30 * abs(k), 5, 5, yaw + 13 * k, pitch=pitch - 7 * k, collide=False)
p.add('Ride/Mass_Iron', 'SM_Truss', MX + 260, -6480, Z + 1860, yaw=205, pitch=61, scale=(0.95, 0.5, 0.5))

for i, (x, y) in enumerate(((-250, 0), (250, 0))):
    a = p.lamp(f'Crane_Gantry_{i}', WEST + x, LINE + y, Z + 640, 14, 1500, strip=0)
    p.attach(a, gantry)
    lamp_that_rides(f'Crane_Lamp_{i}', (WEST + x, LINE + y, Z + 758), (0, 0, -1), (0, 1, 0), 240, (0, -90, 0))
rides('Crane_Lamp_Bar', 'SM_Bar', WEST, LINE, Z + 765, scale=(7.44, 0.16, 0.14))         # from beam to beam, both lamps hang on it

# --- 3. The engine hall ----------------------------------------------------------------------------------------------

X0, X1, Y0, Y1 = 3400, 6600, -12600, -W - 60
LOW, UP, TOP = Z - 500, Z + 500, -3010
p.ledge('Hall/Dock', '-y', -W, EAST - 420, EAST + 420, Z, 40)          # only its corbels, the slab is below
p.block('Hall/Dock', EAST - 420, EAST + 420, -W - 60, LINE - 706, Z - 40, Z)
for x in (EAST - 300, EAST + 300):
    p.turned('Hall/Dock', x, -9520, Z - 337, 1090, 34, 34, 90, pitch=33, collide=False)
for a in ((EAST - 411, -W, EAST - 411, LINE - 706), (EAST + 411, -W, EAST + 411, LINE - 706), (EAST - 420, LINE - 715, EAST - 125, LINE - 715), (EAST + 125, LINE - 715, EAST + 420, LINE - 715)):
    p.rail('Hall/Dock_Rail', *a, Z)
p.add('Hall/Dock_Post', 'SM_Post_Pipes', EAST + 250, LINE - 760, Z, yaw=180, collide=True)
conduit('Hall/Conduit', (EAST + 270, LINE - 760, Z + 4), (EAST + 396, LINE - 760, Z + 4), (EAST + 396, -W + 62, Z + 4), (EAST + 396, -W + 62, Z + 930))
p.button('Button_Crane_Hall', EAST + 250, LINE - 760, Z + 125, 180, [(L('Gantry'), ACT.MOVE_TO_END, 0)])

D0, D1 = EAST - 120, EAST + 120                 # door
S0, S1, SLOT = EAST - 42, EAST + 42, (-3415, -3268)      # slot of the rope, above it
for x0, x1, z0, z1 in ((2985, D0, -5005, -2995), (D1, 7015, -5005, -2995), (D0, D1, -5005, Z), (D0, D1, Z + 290, SLOT[0]), (D0, S0, SLOT[0], SLOT[1]), (S1, D1, SLOT[0], SLOT[1]), (D0, D1, SLOT[1], -2995)):
    p.block('Hall/Front', x0, x1, -W - 60, -W, z0, z1)
for y0, y1 in ((-W - 68, -W - 59), (-W - 1, -W + 7)):       # an iron frame around its edges on both sides
    for x0, x1, z0, z1 in ((S0 - 16, S0 + 3, SLOT[0] - 16, SLOT[1] + 16), (S1 - 3, S1 + 16, SLOT[0] - 16, SLOT[1] + 16), (S0 + 2, S1 - 2, SLOT[0] - 16, SLOT[0] + 3), (S0 + 2, S1 - 2, SLOT[1] - 3, SLOT[1] + 16)):
        iron('Hall/Sheave', x0, x1, y0, y1, z0, z1)
# A frame of steel in it, a lamp over that, and beside both the panels of the shaft
p.add('Hall/Frame', 'SM_Hall_Frame', EAST, -W, Z, yaw=90, collide=True)
for i, (x0, x1) in enumerate(((2985, 3850), (3850, D0 - 54), (D1 + 54, 6150), (6150, 7015))):
    for k in (0, 1):
        p.add('Hall/Front_Skin', f'SM_Wall_Shaft_{"ABC"[(i + 2 * k) % 3]}', (x0 + x1) / 2, -W, -5005 + 1005 * k, yaw=90, scale=(0.55, (x1 - x0) / 1000, 1.005), collide=True)
for x in (D0 - 60, D1 + 60):                    # two pillars carry what is above the door
    p.block('Hall/Front_Skin', x - 22, x + 22, -W, -W + 44, Z + 327, -3010, collide=False)
p.block('Hall/Front_Skin', D0 - 90, D1 + 90, -W, -W + 60, Z + 328, Z + 372, collide=False)
for x in (3500, 4300, 5700, 6500):
    p.block('Hall/Front_Ribs', x - 36, x + 36, -W, -W + 34, -5005, -2995, collide=False)
for z in (-4560, -3380):                        # it stops beside the door
    for x0, x1 in ((2985, D0 - 83), (D1 + 83, 7015)):
        p.block('Hall/Front_Ribs', x0, x1, -W, -W + 18, z - 24, z + 24, collide=False)
p.room('Hall/Walls', X0, X1, Y0, Y1, LOW, TOP, sides='-x+x', floor=False)
p.block('Hall/Floor_Low', X0 - 60, X1 + 60, Y0 - 60, Y1, LOW - 60, LOW)
# Behind the winch the wall is open in two places. Pale dust hangs there, and the drum, its brake and the pipes stand black in front of it
PALE = ((3480, 4440, LOW + 96, UP - 130), (4990, 5850, LOW + 96, UP - 130))
wall('Hall/Walls', '+y', Y0, X0 - 60, X1 + 60, LOW, TOP, PALE, skin=False)
for i, hole in enumerate(PALE):
    bright(f'Crane_Hall_Pale_{i}', 'Hall', Y0, *hole, 440, (0.105, 0.084, 0.054) if i else (0.074, 0.060, 0.040), [x for x in range(int(hole[0]) + 150, int(hole[1]) - 60, 150)])
    for x, wide in ((hole[0] + 210, 44), (hole[0] + 560, 30), (hole[0] + 690, 56)):
        p.block('Hall/Behind', x - wide, x + wide, Y0 - 260 - wide, Y0 - 260 + wide, hole[2] - 40, hole[3] + 40, collide=False)
for x in range(X0 + 400, X1, 800):              # ribs and beams
    p.block('Hall/Ribs', x - 45, x + 45, Y0, Y0 + 60, LOW, TOP)
    p.block('Hall/Ribs', x - 40, x + 40, Y0 + 60, Y1, TOP - 90, TOP, collide=False)
# Middle floor: along the front, and down the east side
FRONT = -10760
p.block('Hall/Floor', X0, X1, FRONT, Y1, LOW, Z)
p.block('Hall/Floor', 5900, X1, Y0, FRONT, LOW, Z)
p.rail('Hall/Rail', 3640, FRONT + 9, 5900, FRONT + 9, Z)              # also along the stairs, which have none on this side
for i, x in enumerate((4820, 5540)):            # the wall behind the winch
    p.add('Hall/Floor_Skin', f'SM_Wall_Shaft_{"BA"[i]}', x, FRONT, LOW, yaw=-90, scale=(0.5, 0.71, 0.49), collide=True)
for x in (4470, 5180, 5890):
    p.block('Hall/Floor_Skin', x - 26, x + 26, FRONT - 40, FRONT, LOW, Z - 1, collide=False)
for z, s in ((LOW + 440, 0.2), (LOW + 400, 0.13)):
    p.add('Hall/Floor_Pipes', 'SM_Pipe', 4480, FRONT - 34, z, yaw=90, pitch=-90, scale=(s, s, 1.41))
p.rail('Hall/Rail', 5909, FRONT, 5909, Y0 + 5, Z)
# Down to the lower floor at the west end
flight('Hall/Stair', 4400, FRONT - 125, LOW - 0.5, 180, rails=(131,), strings=(131,))          # on the other side the steps end in the wall
p.block('Hall/Floor', X0, 3605, FRONT - 260, FRONT, LOW, Z)
p.rail('Hall/Rail', X0 + 5, FRONT - 251, 3600, FRONT - 251, Z)
# The winch
DX, DY, DZ = EAST, -11650, LOW + 600
p.block('Hall/Pit', 4180, 5820, DY - 330, DY - 270, LOW, LOW + 45)
p.block('Hall/Pit', 4180, 5820, DY + 270, DY + 330, LOW, LOW + 45)
drum = p.drifter('Winch_Drum', 'SM_Crane_Drum', DX, DY, DZ, turn=9.0, rotation=unreal.Rotator(pitch=90, yaw=0, roll=0))
p.scenery.remove(drum)                          # keeps turning, so it has to be always there
p.put(drum, powered=False, start_time=6.0, start_sound='Weight_Start', loop_sound='Winch_Loop', loop_volume=1.7, loop_radius=6000.0)        # it never stops again, and is heard in the whole hall
p.attach(p.single('Winch_Drum_Rims', 'SM_Crane_Drum_Rims', DX, DY, DZ, pitch=90, folder='Mechanisms'), drum, part='mesh')
# What turns it: two gears on one axle, over it and in front of it, and a motor. All of it hangs from the beams
AY, AZ = DY + 339.7, DZ + 467.6                 # the axle. A tooth of the drum meets a gap of the gear there, see MESH_AT in the kit
axle = p.drifter('Winch_Gears', 'SM_Crane_Gears', DX, AY, AZ, turn=-9.0 * 60 / 42, rotation=unreal.Rotator(pitch=90, yaw=0, roll=0))
p.scenery.remove(axle)
p.put(axle, powered=False, start_time=6.0, start_sound='Chain_Tighten', loop_sound='Chains_Loop', loop_volume=0.8, loop_radius=3500.0)
for x in (4600, 5400):
    p.add('Hall/Drive', 'SM_Crane_Hanger', x, AY, AZ)
p.add('Hall/Drive', 'SM_Crane_Motor', DX + 900, AY, AZ)
for d in (-96, 96):
    p.block('Hall/Drive', 5441, 6159, AY + d - 13, AY + d + 13, AZ + 333, TOP - 46, collide=False)
for x in (DX - 610, DX + 610):
    p.add('Hall/Winch', 'SM_Crane_Bearing', x, DY, LOW, collide=True)
# The rope, in one piece from the drum to the lift. It comes off the upper side of the drum, through the slot over the door, below a wheel and up the wall, over a second wheel and across
# the whole shaft, over a third one down to the lobby, and below its ceiling to the lift. All of it runs once the winch turns, and never stops again. Where it lies: rope_lib.py
LOBBY = (-W, -4000)
winch_way, winch_wheels = rope_lib.winch()
winch_rope = [p.single(f'Winch_Rope_{i}', f'SM_Rope_Winch_{i}', *part[0][0], folder='Mechanisms') for i, part in enumerate(winch_way.parts)]
turning = []
for i, (at, yaw, k, reach, way_round) in enumerate(winch_wheels):
    a = p.single(f'Winch_Wheel_{i}', 'SM_Rope_Wheel', *at, yaw=yaw, scale=(k, 1, k), folder='Mechanisms')
    turning.append((a, reach * way_round))
A, B, C, D, E = (w[0] for w in winch_wheels)
for x in (-52, 52):
    p.add('Hall/Sheave', 'SM_Rope_Arm', A[0] + x, -W, A[2], yaw=90)
yaw = math.radians(winch_wheels[1][1])
p.add('Hall/Sheave', 'SM_Rope_Boom', *B, yaw=winch_wheels[1][1])                       # it turns across the wall, so its axle goes on into it
x, y = B[0] - 324 * math.sin(yaw), B[1] + 324 * math.cos(yaw)
p.block('Hall/Sheave', x - 74, x + 58, -W, -W + 46, B[2] - 300, B[2] + 70, collide=False)      # the wheel stands at an angle to the wall, so its feet need a base
for side in (-1, 1):                            # the third one stands at the same angle. Its rope comes down 1.4 m before the wall, clear of all pipes there
    x, y = C[0] - 52 * side * math.sin(yaw), C[1] + 52 * side * math.cos(yaw)
    p.add('Lobby/Sheave', 'SM_Rope_Arm_Long', x + 209 * math.cos(yaw), y + 209 * math.sin(yaw), C[2], yaw=winch_wheels[2][1] + 180)
p.block('Lobby/Sheave', -W, -W + 58, C[1] - 20, C[1] + 170, C[2] - 60, C[2] + 190, collide=False)
for side in (-1, 1):
    p.add('Lobby/Sheave', 'SM_Rope_Arm_Short', -W, D[1] + 52 * side, D[2])

# Lower lever: pulls the brake off the drum. Both halves stand on the floor and hold its smooth part. A rod goes from the lever over the player to the one, and over the drum
# lies the spring that holds both together
BX = DX - 320                                   # the smooth part
for i, (side, yaw) in enumerate(((-1, 90), (1, -90))):
    half = p.mover(f'Brake_{i}', 'SM_Crane_Shoe', BX, DY + side * 296, DZ, (0, side * 70, 0), 35, yaw, 'weight', acceleration=30.0)
    p.attach(p.single(f'Brake_{i}_Lining', 'SM_Crane_Shoe_Lining', BX, DY + side * 296, DZ, yaw=yaw, folder='Mechanisms'), half)
    if not i:
        p.attach(p.single('Brake_Rod', 'SM_Crane_Brake_Rod', BX, Y0 - 14, DZ - 330, yaw=90, folder='Mechanisms'), half)
    q = sorted((DY + side * 312, DY + side * 480))
    p.block(CLIP, BX - 132, BX + 132, *q, LOW, LOW + 230)
p.add('Hall/Brake', 'SM_Crane_Brake_Spring', BX, DY, DZ + 392, yaw=90)
for d in (-50, 50):
    p.block('Hall/Brake', BX - 5, BX + 5, DY + d - 5, DY + d + 5, DZ + 420, TOP, collide=False)
for side in (-1, 1):                    # what held the brake together lets go
    p.jet(f'Brake_Jet_{side}', BX, DY + side * 70, DZ + 396, side * 90, 24, reach=430, burst=1.9, radius=6000, gain=1.0)
p.lever('Lever_Brake', EAST - 340, Y0 + 60, LOW + 125, 90, [(L('Brake_Jet_-1'), ACT.POWER_ON, 0.3), (L('Brake_Jet_1'), ACT.POWER_ON, 0.6), (L('Brake_0'), ACT.MOVE_TO_END, 0.3), (L('Brake_1'), ACT.MOVE_TO_END, 0.6), (L('Row_Winch_0'), ACT.POWER_ON, 0.8), (L('Row_Lobby_0'), ACT.POWER_ON, 0.8), (L('Relay_Winch'), ACT.POWER_ON, 1.0)])
p.add('Hall/Lever_Post', 'SM_Post_Pipes', EAST - 340, Y0 + 60, LOW, yaw=90, collide=True)
conduit('Hall/Conduit', (EAST - 332, Y0 + 50, LOW + 160), (EAST - 332, Y0 + 50, LOW + 236), k=1.6)              # up to the rod of the brake
p.block('Hall/Lever_Plate', BX - 30, BX + 30, Y0, Y0 + 44, LOW + 220, LOW + 306, collide=False)       # where the rod goes in


def sign(group, name, x, y, z, yaw, k=1.0):
    """What a lever or a row of lamps is for: the drum between its brakes, or the cage on its rope."""
    for part in (f'SM_Crane_Sign_{name}', f'SM_Crane_Sign_{name}_Red'):
        p.add(group, part, x, y, z, yaw=yaw, scale=(1, k, k))


sign('Hall/Signs', 'Brake', EAST - 150, Y0 + 1, LOW + 190, 90)
# Outside beside the door hangs a gauge, higher than three men: where the lift stands on its way of 452 m, for whoever holds the brake. Nobody holds it any more, but its line still follows the lift
GAUGE, G_LOW, G_HIGH = 4690, Z + 236, Z + 776
iron('Hall/Front_Gauge', GAUGE - 46, GAUGE + 46, -W + 46, -W + 50, G_LOW - 26, G_HIGH + 26)
for x in (GAUGE - 46, GAUGE + 40):
    iron('Hall/Front_Gauge', x, x + 6, -W + 47, -W + 58, G_LOW - 26, G_HIGH + 26)
for z in (G_LOW - 26, G_HIGH + 20):
    iron('Hall/Front_Gauge', GAUGE - 41, GAUGE + 41, -W + 47, -W + 57, z, z + 6)
for z in (G_LOW + 60, (G_LOW + G_HIGH) / 2, G_HIGH - 60):
    for x in (GAUGE - 30, GAUGE + 22):
        iron('Hall/Front_Gauge', x, x + 8, -W, -W + 47, z - 4, z + 4)
for i in range(31):
    wide = 44 if i % 5 == 0 else 20
    p.add('Hall/Front_Gauge', 'SM_LightStrip_Dead', GAUGE - 34 + wide / 2, -W + 51, G_HIGH - i * (G_HIGH - G_LOW) / 30, yaw=90, scale=(0.2, wide / 400, 0.17 if i % 5 else 0.3))
for (low, high), side in zip(((-7900, -6500), (-24600, -20300), (-39600, -38200)), (0, 0, 0)):       # the three openings on the way down, as in place_descent.py
    z0, z1 = (G_HIGH + (G_HIGH - G_LOW) * z / 45200 for z in (low, high))
    p.add('Hall/Front_Gauge', 'SM_LightStrip_Dead', GAUGE + 27, -W + 51, (z0 + z1) / 2, yaw=90, scale=(0.2, 0.05, max(z1 - z0, 9) / 24))
gauge = p.spawn(unreal.StratumGauge, 'Gauge_Hall', f'{p.tag}/Mechanisms', GAUGE, -W + 54, G_HIGH, 90)
pointer = gauge.get_editor_property('pointer')
pointer.set_static_mesh(p.mesh('SM_LightStrip'))
pointer.set_relative_scale3d(unreal.Vector(0.2, 0.19, 0.2))
p.put(gauge, travel=unreal.Vector(0, 0, G_LOW - G_HIGH))
p.link(gauge, mover=L('Lift_Descent'))
sign('Hall/Front_Gauge', 'Lift', GAUGE, -W + 47, G_HIGH + 100, 90, 0.5)

# Upper floor: up on the east side, along the back wall over a gap, down in the west
p.add('Hall/Stair', 'SM_Stair', 6320, -10900, Z - 0.5, yaw=-90, collide=True)
p.block('Hall/Upper', 5900, X1, Y0, -11695, UP - 40, UP)
p.block('Hall/Upper', 5180, 5900, Y0, Y0 + 330, UP - 40, UP)
p.block('Hall/Upper', X0, 4900, Y0, Y0 + 330, UP - 40, UP)
p.block('Hall/Upper', X0, X0 + 330, Y0 + 330, -11250, UP - 40, UP)
p.block('Hall/Upper', X0, X0 + 400, -11190, -11020, LOW, Z + 250)            # a step on the way down, on a pillar
for a in ((5909, -11700, 5909, Y0 + 330), (5600, Y0 + 321, 5900, Y0 + 321), (X0 + 330, Y0 + 321, 4550, Y0 + 321), (X0 + 321, Y0 + 330, X0 + 321, -11440), (5900, -11704, 6200, -11704), (6440, -11704, X1, -11704)):
    p.rail('Hall/Upper_Rail', *a, UP)
for x, y in ((5950, -11740), (5950, Y0 + 380), (4860, Y0 + 290), (5220, Y0 + 290), (X0 + 290, -11300), (X0 + 290, Y0 + 290)):
    p.block('Hall/Posts', x - 22, x + 22, y - 22, y + 22, LOW if x < 5900 else Z, UP - 40)
    p.block('Hall/Posts', x - 34, x + 34, y - 34, y + 34, UP - 70, UP - 40, collide=False)
# Upper lever: the lift. Beside it hangs a plan, on which lamps run along the rope, from the winch over the two wheels to the cage
p.lever('Lever_Descent', X0, -12300, UP + 125, 0, [(L('Row_Plan'), ACT.POWER_ON, 0.3), (L('Row_Winch_1'), ACT.POWER_ON, 0.4), (L('Row_Lobby_1'), ACT.POWER_ON, 0.4), (L('Relay_Winch'), ACT.POWER_ON, 0.8)])
PLAN = (-11880, UP + 226)                       # its middle
for part in ('SM_Crane_Plan', 'SM_Crane_Plan_Red', 'SM_Crane_Plan_Shaft'):
    p.add('Hall/Signs', part, X0 + 1, PLAN[0], PLAN[1], yaw=0)
p.light_row('Row_Plan', [(X0 + 4, PLAN[0] + u, PLAN[1] + v, 0) for u, v in ((-190, 28), (-190, 62), (-130, 118), (-70, 118), (-10, 118), (50, 118), (110, 118), (160, 118), (206, 62), (206, 30))], fix=None,
            length=20, high=0.55, interval=0.28, light_intensity=5, light_radius=700.0, max_lights=1)
# Over the way in: what is still missing before the winch turns, one field of lamps for each lever, with its sign
for i, (x0, name, at) in enumerate(((4240, 'Brake', 4060), (5280, 'Lift', 5920))):
    p.light_row(f'Row_Winch_{i}', [(x0 + 160 * k, Y1 - 5, TOP - 160 - 60 * n, -90) for k in range(4) for n in (0, 1)], length=130, high=0.7, interval=0.09, cold=True, light_intensity=8, light_radius=1100.0, max_lights=1 - i)
    sign('Hall/Signs', name, at, Y1 - 1, TOP - 190, -90)
p.relay('Relay_Winch', DX, DY, TOP - 100, 2, [(L('Winch_Drum'), ACT.POWER_ON, 1.2), (L('Winch_Gears'), ACT.POWER_ON, 1.2), (L('Lift_Descent'), ACT.POWER_ON, 1.4), (L('Row_Descent_Lift'), ACT.POWER_ON, 1.5), (L('Row_Lobby'), ACT.POWER_ON, 1.6), (L('Row_Winch_2'), ACT.POWER_ON, 2.0), (L('Loft_Wheel'), ACT.POWER_ON, 2.2)])
p.light_row('Row_Winch_2', [(x, Y0 + 5, TOP - 200, 90) for x in (3560, 4060, 4340, 4860, 5140, 5660, 5940, 6440)], length=170, high=0.9, interval=0.12, light_intensity=20, light_radius=1700.0, max_lights=2)

# The walls are full of what once ran here
for i, (x0, x1) in enumerate(((X0, 3755), (3845, 4555), (4645, 5355), (5445, 6155), (6245, X1))):
    for z0, z1 in (((LOW, UP - 41),) if i == 4 else ()) + ((UP, TOP),):          # below, the wall is open or carries the lever
        p.add('Hall/Back_Skin', f'SM_Wall_Shaft_{"BCA"[(i + (z0 > LOW)) % 3]}', (x0 + x1) / 2, Y0, z0, yaw=90, scale=(0.36, (x1 - x0) / 1000, (z1 - z0) / 1000), collide=False)
for y0, y1, z0, z1, name in ((-11190, Y1, UP + 60, TOP, 'A'), (-11190, Y1, Z, UP + 60, 'C')):
    p.add('Hall/Back_Skin', f'SM_Wall_Shaft_{name}', X0, (y0 + y1) / 2, z0, yaw=0, scale=(0.3, (y1 - y0) / 1000, (z1 - z0) / 1000), collide=False)
p.add('Hall/Back_Skin', 'SM_Wall_Shaft_B', X1, -12140, UP, yaw=180, scale=(0.36, 0.91, 0.49), collide=False)
for x, r in ((3930, 13), (3966, 9), (4500, 11), (5520, 15), (5562, 9), (5590, 9), (6110, 12)):
    p.add('Hall/Pipes', 'SM_Pipe', x, Y0 + 26 + r * 1.4, LOW, yaw=90, scale=(r / 60, r / 60, (TOP - LOW) / 1000))
for y, r in ((-12330, 12), (-12370, 8), (-11930, 10), (-11700, 14)):
    p.add('Hall/Pipes', 'SM_Pipe', X0, y, TOP - 96 - r * 1.3, yaw=90, pitch=-90, scale=(r / 60, r / 60, (X1 - X0) / 1000))
for y in (-11580, -12060):                      # generators that nobody will start again
    p.add('Hall/Engines', 'SM_Crane_Engine', X0 + 122, y, LOW, yaw=90, collide=True)
    for d in (-24, 0, 24):
        p.add('Hall/Engines', 'SM_Cable', X0 + 8, y + d, LOW + 10, pitch=90, scale=(0.95, 0.7, 0.7))

p.block('Hall/Sphere_Plate', X1 - 40, X1, -10420, -10290, Z, Z + 215)
p.sphere('Sphere_Engine', X1 - 38, -10355, Z, 180, view=180, later=[(L('Lever_Descent'), 110)])
# Rails in the floor, on which they once brought the drum in. A cart still stands on them
for x in (EAST - 62, EAST + 62):
    p.block('Hall/Upper_Track', x - 4, x + 4, FRONT + 20, Y1 - 6, Z, Z + 2.6, collide=False)
for y in range(FRONT + 60, int(Y1) - 20, 88):
    p.block('Hall/Upper_Track', EAST - 96, EAST + 96, y - 11, y + 11, Z, Z + 1.3, collide=False)
p.rows('Hall/Things', rp.thing('SM_Cart', 5330, -10650, Z, 168))
p.rows('Hall/Things', rp.thing('SM_Hose_Coil', 4620, -10665, Z, 40, scale=(1.5, 1.5, 1.5)))
for yaw in (40, 85):                            # it has no collision of its own. Low enough to step over
    p.turned(CLIP, 4620, -10665, Z + 20, 70, 70, 20, yaw)
p.rows('Hall/Things', rp.thing('SM_Toolbox_Open', 6180, -10180, Z, -100))
p.rows('Hall/Things', rp.thing('SM_Jerrycan', 6260, -10170, Z, 20))
p.rows('Hall/Things', rp.thing('SM_Stool', 4060, -11600, LOW, 75))
p.rows('Hall/Things', rp.thing('SM_Kettle', 4060, -11600, LOW + 45, 200))

# --- 3b. The loft: the rails end here, 34 m before the old dock, and the way goes on through the wall ------------------------------------
# A dark room around a wheel of the long lift. One goes down, around the wheel and up again, and pulls a chain on the far side. The shutters fall, and through the window one
# sees what one has lit: the lamps up to the ring. The same chain lifts the gate to the ledge outside

RX0, RX1, RY0, RY1, UPPER, LOWER, ROOF = -7600, -5200, -11300, -W - 60, Z, Z - 500, Z + 1500
DOOR_2, WINDOW, GATE = (WEST - 120, WEST + 120), (-7060, -5900, Z + 150, Z + 1380), (-7460, -7180)     # the window is as high as it takes to see the ring


p.block('Loft/Dock', WEST - 420, WEST + 420, -W - 60, LINE - 706, Z - 40, Z)
for x in (WEST - 380, WEST, WEST + 380):
    p.block('Loft/Dock', x - 20, x + 20, -W, LINE - 720, Z - 88, Z - 39, collide=False)
    p.turned('Loft/Dock', x, -9520, Z - 337, 1090, 30, 30, 90, pitch=33, collide=False)
for a in ((WEST - 411, -W, WEST - 411, LINE - 706), (WEST + 411, -W, WEST + 411, LINE - 706), (WEST - 420, LINE - 715, WEST - 125, LINE - 715), (WEST + 125, LINE - 715, WEST + 420, LINE - 715)):
    p.rail('Loft/Dock_Rail', *a, Z)
p.add('Loft/Dock_Post', 'SM_Post_Pipes', WEST + 250, LINE - 760, Z, yaw=180, collide=True)
conduit('Loft/Conduit', (WEST + 270, LINE - 760, Z + 4), (WEST + 397, LINE - 760, Z + 4), (WEST + 397, -W + 75, Z + 4), (WEST + 397, -W + 75, Z + 930))
p.button('Button_Crane_West', WEST + 250, LINE - 760, Z + 125, 180, [(L('Gantry'), ACT.MOVE_TO_START, 0)])

wall('Loft/Front', '+y', -W, -8015, -4985, -5005, -1995, [(*DOOR_2, Z, Z + 280), WINDOW, (*GATE, Z, Z + 290)])
for x0, x1, top in ((*DOOR_2, Z + 280), (*GATE, Z + 290)):          # frames: angle irons, and only over the first door the rail with its red leaf, which nobody closes any longer
    p.block('Loft/Frames', x0, x1, -W - 60, -W + 20, Z - 44, Z - 0.5)
    if x0 == GATE[0]:                           # one plain frame of steel around the edge of the wall, in front of everything else there. The gate falls behind it
        for side, a, b in ((-1, x0 - 30, x0 + 8), (1, x1 - 8, x1 + 30)):
            iron('Loft/Irons', a, b, -W - 2, -W + 40, Z - 2, top + 26, collide=True)
            iron('Loft/Irons', max(a, x0), min(b, x1), -W - 66, -W - 2, Z - 2, top, collide=True)
        iron('Loft/Irons', x0 + 8, x1 - 8, -W - 2, -W + 40, top - 8, top + 26, collide=True)
        iron('Loft/Irons', x0 + 8, x1 - 8, -W - 66, -W - 2, top - 8, top, collide=True)
        iron('Loft/Irons', x0 + 8, x1 - 8, -W - 66, -W + 40, Z - 3, Z + 1.2, collide=True)
        continue
    p.add('Loft/Irons', 'SM_Crane_Door_Frame', (x0 + x1) / 2, -W + 46, Z, scale=((x1 - x0) / 240, 1, (top - Z) / 280), collide=True)
    for x in (x0 - 22, x1 + 22):
        p.block('Loft/Frames', x - 22, x + 22, -W - 60, -W + 34, Z - 30, top + 12)
    p.block('Loft/Frames', x0 - 44, x1 + 44, -W - 60, -W + 34, top + 3, top + 40)
p.add('Loft/Irons', 'SM_Crane_Door_Leaf', WEST, -W + 46, Z, collide=True)
for i, (z, k) in enumerate(((262, 0.62), (270, 0.42))):              # cables go in through the corner of the door and up to the roof
    line = [(WINDOW[1] + 25, -W + 86, Z + 350 + 14 * i), (WEST - 160, -W + 92, Z + 322 + 12 * i), (WEST - 104, -W + 40, Z + z - 4), (WEST - 104, RY1 - 40, Z + z), (WEST - 140, RY1 - 240, Z + 420), (WEST - 160, RY1 - 330, ROOF - 60)]
    for u, v in zip(line, line[1:]):
        cable('Loft/Cables', u, v, k)
for x in (WINDOW[0], (WINDOW[0] + WINDOW[1]) / 2, WINDOW[1]):
    p.block('Loft/Frames', x - 9, x + 9, -W - 40, -W + 8, WINDOW[2] - 30, WINDOW[3] + 30, collide=False)
iron('Loft/Cables', WINDOW[1] + 8, WINDOW[1] + 42, -W + 77, -W + 99, Z + 332, Z + 382)        # the box they come from, on the frame of the window
for z in (WINDOW[2] - 14, WINDOW[3] + 14):
    p.block('Loft/Frames', WINDOW[0] - 56, WINDOW[1] + 56, -W - 58, -W + 82, z - 20, z + 20, collide=False)
for x in (WINDOW[0] - 25, WINDOW[1] + 25):      # both ends of the sill carry a post, and stand on a foot
    p.block('Loft/Frames', x - 25, x + 25, -W - 58, -W + 77, WINDOW[2] + 5, WINDOW[3] - 5, collide=False)
    p.block('Loft/Frames', x - 21, x + 21, -W - 58, -W + 66, Z - 40, WINDOW[2] - 33)
p.block('Loft/Frames', WINDOW[1] + 45, DOOR_2[0] - 43, -W - 58, -W + 58, Z - 40, Z + 34)        # the pipes of the wall end in it
wall('Loft/Walls', '-y', RY1, RX0, RX1, LOWER - 60, ROOF, [(*DOOR_2, Z, Z + 280), WINDOW, (*GATE, Z, Z + 290)], thick=4, skin=False)
wall('Loft/Walls', '+x', RX0, RY0, RY1, LOWER - 60, ROOF)
wall('Loft/Walls', '-x', RX1, RY0, RY1, LOWER - 60, ROOF)
# The back wall is open behind the wheel and behind the first door: from outside one already sees the light, and in the loft the wheel stands black in front of it
PALE_2 = ((-6960, -5960, LOWER + 70, Z + 770), (-5850, -5350, Z + 112, Z + 770))
wall('Loft/Walls', '+y', RY0, RX0, RX1, LOWER - 60, ROOF, PALE_2)
for i, hole in enumerate(PALE_2):
    bright(f'Loft_Pale_{i}', 'Loft', RY0, *hole, 560, (0.062, 0.088, 0.118), [x for x in range(int(hole[0]) + 166, int(hole[1]) - 60, 166)])
    for x, wide in ((hole[0] + 130, 36), (hole[1] - 190, 48)):
        p.block('Loft/Behind', x - wide, x + wide, RY0 - 170 - wide, RY0 - 170 + wide, hole[2] - 40, hole[3] + 40, collide=False)
    a, b = hole[0] + 130, hole[1] - 190                     # what the light behind shows black: beams between the two, a walkway and somebody's ladder
    long, high = math.hypot(b - a, hole[3] - Z - 330), hole[3] - Z - 330
    p.add('Loft/Behind', 'SM_Block', (a + b) / 2, RY0 - 170, Z + 330 + high / 2, pitch=math.degrees(math.atan2(high, b - a)) * (-1) ** i, scale=(long / 100, 0.16, 0.2))
    p.block('Loft/Behind', hole[0] - 40, hole[1] + 40, RY0 - 260, RY0 - 180, Z + 300, Z + 330, collide=False)
    for z in (Z + 375, Z + 425):
        p.block('Loft/Behind', hole[0] - 40, hole[1] + 40, RY0 - 184, RY0 - 180, z, z + 4, collide=False)
    for k in range(int((hole[1] - hole[0]) // 150) + 1):
        p.block('Loft/Behind', hole[0] + 20 + 150 * k, hole[0] + 25 + 150 * k, RY0 - 185, RY0 - 180, Z + 329, Z + 429, collide=False)
p.block('Loft/Walls', RX0 - 60, RX1 + 60, RY0 - 60, RY1 + 4, ROOF, ROOF + 60)
p.block('Loft/Floor_Low', RX0 - 60, RX1 + 60, RY0 - 60, RY1 + 4, LOWER - 60, LOWER)
for x in range(RX0 + 300, RX1, 600):
    p.block('Loft/Beams', x - 22, x + 22, RY0, RY1 - 40, ROOF - 70, ROOF + 1, collide=False)
E_IN, W_IN = -5900, -7000                            # edges of the two upper floors
for x0, x1, edge in ((E_IN, RX1, E_IN + 14), (RX0, W_IN, W_IN - 14)):
    p.block('Loft/Floor', x0, x1, RY0, RY1, UPPER - 40, UPPER)
    p.block('Loft/Floor', edge - 13, edge + 13, RY0, RY1, UPPER - 86, UPPER - 39, collide=False)
    for y in (RY0 + 420, RY1 - 596):
        p.block('Loft/Floor', edge - 16, edge + 16, y - 16, y + 16, LOWER, UPPER - 85)
BACK, FRONT_LANE = RY0 + 200, RY1 - 230              # the two stairs
p.add('Loft/Stair', 'SM_Stair', E_IN - 800, BACK, LOWER - 0.5, yaw=0, collide=True)
p.add('Loft/Stair', 'SM_Stair', W_IN + 800, FRONT_LANE, LOWER - 0.5, yaw=180, collide=True)
p.rail('Loft/Rail', E_IN + 6, BACK + 168, E_IN + 6, RY1 - 6, UPPER)
p.rail('Loft/Rail', W_IN - 6, RY0 + 6, W_IN - 6, FRONT_LANE - 168, UPPER)
# The wheel. It turns as soon as the winch does
GX, GY, GZ, GK = -6550, -10780, Z - 62, 0.62
wheel = p.drifter('Loft_Wheel', 'SM_Loft_Wheel', GX, GY, GZ, turn=16.0, scale=(GK, GK, GK), rotation=unreal.Rotator(roll=90, pitch=0, yaw=0))
p.scenery.remove(wheel)
p.put(wheel, powered=False, start_time=6.0)
for y in (GY - 112, GY + 112):
    p.block('Loft/Wheel', GX - 26, GX + 26, y - 13, y + 13, LOWER, GZ + 60)
    p.block('Loft/Wheel', GX - 70, GX + 70, y - 24, y + 24, LOWER, LOWER + 30, collide=False)
p.block('Loft/Wheel', GX - 17, GX + 17, GY - 124, GY + 124, GZ - 17, GZ + 17, collide=False)
# Its rope, down from the roof, around below the wheel and up again. The groove does not lie in the middle of the wheel
rope_lib.run(p, 'Follow_Loft', 'Loft_Wheel', [p.single('Loft_Rope', 'SM_Rope_Loft', *rope_lib.loft().parts[0][0][0], folder='Mechanisms')], thick=7.0, source_radius=386.0)
for x in (GX - 386, GX + 386):                       # irons around the holes in the roof
    for x0, x1, y0, y1 in ((-22, -11, -22, 22), (11, 22, -22, 22), (-12, 12, -22, -11), (-12, 12, 11, 22)):
        iron('Loft/Wheel', x + x0, x + x1, GY - 35 + y0, GY - 35 + y1, ROOF - 9, ROOF + 2)
for y in (GY - 128, GY + 128):
    p.rail('Loft/Rail', GX - 440, y, GX + 440, y, LOWER)
# The chain, and what hangs on it
CHAIN = (-7150, -10560)
p.chain('Chain_Loft', *CHAIN, UPPER + 150, 224, [(L('Loft_Shutter_0'), ACT.MOVE_TO_END, 0.5), (L('Loft_Shutter_1'), ACT.MOVE_TO_END, 1.5), (L('Loft_Gate'), ACT.MOVE_TO_END, 2.6)], up=ROOF - UPPER - 150)
for i, x in enumerate((WINDOW[0] + 288, WINDOW[1] - 288)):
    p.mover(f'Loft_Shutter_{i}', 'SM_Loft_Shutter', x, RY1 - 20 - 5 * i, WINDOW[2] - 5,      # one before the other, they overlap in the middle
            (0, 0, -1240), 560, 0, 'weight', scale=(1.22, 1, 1.75), acceleration=600.0)
p.mover('Loft_Gate', 'SM_Loft_Shutter', sum(GATE) / 2, RY1 - 20, UPPER + 1, (0, 0, 292), 80, 0, 'weight', scale=(0.62, 1, 0.41), acceleration=40.0)
p.block('Loft/Sphere_Plate', RX0, RX0 + 60, -10660, -10540, UPPER, UPPER + 215)
p.sphere('Sphere_Loft', RX0 + 58, -10600, UPPER, 0, view=62)
p.rows('Loft/Things', rp.thing('SM_Stool', -5330, -10900, UPPER, 40))
p.rows('Loft/Things', rp.thing('SM_Kettle', -5330, -10900, UPPER + 45, 160))
# The ledge from the gate to the old dock, with a piece missing
p.ledge('Loft/Ledge', '+y', -W, -7900, -7040, Z, rails=[(-7880, -7050)])
p.rail('Loft/Dock_Rail', -7049, -W + 10, -7049, -9650, Z)
p.ledge('Loft/Ledge', '+y', -W, -8579, -8150, Z)
p.fall_zone('Fall_Loft', -8640, -7000, -W, -9200, Z - 2600, Z - 60, (-7320, -9810, Z), 180)

# --- 4. From the old dock down to the lobby ----------------------------------------------------------------------------------

p.block('West/Dock', -9700, OLD + 420, -W, LINE - 706, Z - 40, Z)
for x in (-9500, -9100, -8700):
    p.block('West/Dock', x - 20, x + 20, -W, LINE - 720, Z - 88, Z - 39, collide=False)
    p.turned('West/Dock', x, -9520, Z - 337, 1090, 30, 30, 90, pitch=33, collide=False)
for a in ((OLD + 411, -9640, OLD + 411, LINE - 706), (OLD + 125, LINE - 715, OLD + 420, LINE - 715), (-9640, LINE - 715, OLD - 125, LINE - 715)):
    p.rail('West/Rail', *a, Z)
p.ledge('West', '+x', -W, -W, -8290, Z, rails=[(-9000, -8500)])
p.ledge('West', '+x', -W, -8070, -7000, Z - 60, rails=[(-7900, -7010)])
flight('West/Stair', -9810, -6200, Z - 560.5, -90, rails=(-128, 150), strings=(-131, 150))      # the pipes of the wall come out to -9946
p.ledge('West', '+x', -W, -6205, -5480, Z - 560, rails=[(-6190, -5750)])
FLOOR = -4800
p.ledge('West', '+x', -W, -5479, -3010, FLOOR, 420, rails=[(-4900, -4250), (-3750, -3020)])
for i in range(6):                          # back up to the gantry, for whoever comes down before both levers are used
    p.block('West/Steps', -W + 40, -W + 290, -5479 + 36 * i, -5443 + 36 * i, FLOOR, FLOOR + 206 - 34 * i)
p.block('West/End', -W, -W + 430, -3010, -2960, FLOOR - 200, FLOOR + 300)
NOTCH = -4100, -4020, -4384, -4130          # the rope of the winch comes in over the door, around a wheel that stands half in the wall
for y0, y1, z0, z1 in ((-5015, -4150, -5005, -3995), (-3850, -2985, -5005, -3995), (-4150, -3850, -5005, FLOOR), (-4150, NOTCH[0], -4440, -3995), (NOTCH[1], -3850, -4440, -3995), (*NOTCH[:2], -4440, NOTCH[2]),
                       (*NOTCH[:2], NOTCH[3], -3995)):
    p.block('Lobby/Front', -W - 60, -W, y0, y1, z0, z1)
for y in (-4260, -3740):
    p.block('Lobby/Front', -W - 60, -W + 60, y - 55, y + 55, FLOOR, -4250)
for y0, y1, z1 in ((-4330, NOTCH[0], -4250), (NOTCH[1], -3670, -4250), (*NOTCH[:2], NOTCH[2])):
    p.block('Lobby/Front', -W - 60, -W + 70, y0, y1, -4400, z1)
for y0, y1 in ((NOTCH[0] - 14, NOTCH[0] + 2), (NOTCH[1] - 2, NOTCH[1] + 14)):       # sheets of steel on its edges
    iron('Lobby/Sheave', -W - 66, -W + 76, y0, y1, NOTCH[2] - 6, -4246)
for y in (-4800, -3200):
    p.block('Lobby/Front', -W, -W + 30, y - 40, y + 40, -5005, -3995, collide=False)

# --- 5. The lobby, and the way back up to the first ledge ---------------------------------------------------------------------

LX, CEIL = -11200, -4260                        # the lift begins there, it belongs to `descent`
p.room('Lobby/Walls', LX, -W - 60, -4900, -3100, FLOOR, CEIL, [('-x', -4000 - 270, -4000 + 270, 420), ('+y', -10500, -10240, 270)], wall=60, sides='-x-y+y', ceiling=False)
OPEN = (-11165, -10790, -3500, -3118)           # the hole in its ceiling, over the corner that has come down
for q in ((LX - 60, -W - 55, -4960, OPEN[2]), (LX - 60, -W, OPEN[3], -3040), (LX - 60, OPEN[0], OPEN[2], OPEN[3]), (OPEN[1], -W, OPEN[2], OPEN[3])):
    p.block('Lobby/Walls', *q, CEIL, CEIL + 60)
for x in (-10300, -10700):
    for y in (-4640, -3360):
        p.block('Lobby/Columns', x - 40, x + 40, y - 40, y + 40, FLOOR, CEIL)
        p.block('Lobby/Columns', x - 58, x + 58, y - 58, y + 58, CEIL - 34, CEIL, collide=False)
        p.block('Lobby/Columns', x - 54, x + 54, y - 54, y + 54, FLOOR, FLOOR + 22, collide=False)
for y, x0, x1 in ((-4640, LX, -W - 60), (-3360, -10770, -W - 60), (-3360, LX, LX + 40)):        # the second one broke where the ceiling came down
    p.block('Lobby/Beams', x0, x1, y - 26, y + 26, CEIL - 60, CEIL, collide=False)
for x, yaw in ((-10776, 8), (LX + 44, 171)):
    p.add('Lobby/Beams', 'SM_Cave_Slab', x, -3360, CEIL - 31, yaw=yaw, scale=(0.26, 0.38, 2.7))
    p.add('Lobby/Beams', 'SM_Cave_Slab_Bars', x, -3360, CEIL - 36, yaw=yaw, scale=(0.32, 0.3, 1.2))
p.light_row('Row_Lobby', [(x, y, CEIL - 32, 90 if y < -4000 else -90) for x in (-10180, -10430, -10570, -10830, -11010) for y in (-4640 + 26, -3360 - 26) if y < -4000 or x > -10770], length=150, high=0.7, interval=0.18, light_intensity=16, light_radius=1500.0, max_lights=2)
for y in (-4760,):                              # a bench along the wall
    p.block('Lobby/Benches', -11050, -10420, y - 28, y + 28, FLOOR + 38, FLOOR + 46)
    for x in (-10980, -10735, -10490):
        p.block('Lobby/Benches', x - 5, x + 5, y - 22, y + 22, FLOOR, FLOOR + 38)
p.rows('Lobby/Things', rp.thing('SM_Boots', -10620, -4700, FLOOR, 80))
# The other corner has come down
for x, y, top, long, wide, thick, yaw, pitch in ((-10975, -3335, 222, 560, 230, 36, 62, 44), (-10840, -3240, 96, 330, 210, 32, 100, 17), (-11100, -3470, 74, 260, 170, 30, 20, -14), (-10890, -3420, 45, 220, 150, 26, 150, 9),
                                                 (-11080, -3190, 330, 240, 150, 30, 5, -38)):
    p.turned(CLIP, x, y, FLOOR + top, long, wide, thick, yaw, pitch=pitch)
    t = math.radians(pitch)
    for mesh in ('SM_Cave_Slab', 'SM_Cave_Slab_Bars'):
        p.add('Lobby/Fallen', mesh, x, y, FLOOR + top - thick / 2 * math.cos(t), yaw=yaw, pitch=pitch, scale=(long / 220, wide / 152, thick / 24))
for x, y, yaw, s in ((-10930, -3390, 20, 1.5), (-11080, -3230, 130, 1.3)):
    p.add('Lobby/Fallen', 'SM_Rubble', x, y, FLOOR, yaw=yaw, scale=(s, s, s))
p.add('Lobby/Iron', 'SM_Rebar', -10745, -3445, FLOOR, yaw=120, scale=(1.2, 1.2, 1.2))
for x, y, yaw, s in ((-10790, -3500, 20, 1.2), (-10700, -3300, 60, 1.0), (-10820, -3590, 150, 0.7)):
    p.rows('Lobby/Fallen', rp.thing('SM_Stones', x, y, FLOOR, yaw, scale=(s, s, s)))
# Where it came from: a hole one can look up into, 7 m through a floor above that is torn as well. Nothing shines in there, so its end stays dark without the own lamp
AX0, AX1, AY0, AY1 = LX, -10745, -3545, -3060
MIDDLE, ROOF_UP = CEIL + 375, CEIL + 760        # the torn floor in between, and the end
for q in ((AX0 - 40, AX0, AY0 - 40, AY1 + 40), (AX1, AX1 + 40, AY0 - 40, AY1 + 40), (AX0, AX1, AY0 - 40, AY0), (AX0, AX1, AY1, AY1 + 40)):
    p.block('Lobby/Above', *q, CEIL + 58, ROOF_UP + 40, collide=False)
p.block('Lobby/Above', AX0, AX1, AY0, AY1, ROOF_UP, ROOF_UP + 40, collide=False)
for q in ((AX0, AX1, AY0, -3335), (-10885, AX1, -3335, AY1), (AX0, -11128, -3335, AY1)):
    p.block('Lobby/Above', *q, MIDDLE, MIDDLE + 44, collide=False)
for x in (-11060, -10890):                      # beams below its end
    p.block('Lobby/Above', x - 14, x + 14, AY0, AY1, ROOF_UP - 34, ROOF_UP, collide=False)
# The torn edges: along all four sides of the hole, then along the floor above, and there one piece still hangs on its iron
for i, (x, y, z, yaw, pitch, wide, deep, thick) in enumerate(((-11090, -3534, CEIL + 26, 4, 0, 0.95, 0.85, 2.4), (-10880, -3530, CEIL + 26, 184, 0, 0.9, 0.8, 2.4), (-11060, -3118, CEIL + 26, 2, 0, 0.9, 0.5, 2.4),
                                                              (-10880, -3116, CEIL + 26, 178, 0, 0.85, 0.45, 2.4), (-11182, -3390, CEIL + 26, 92, 0, 0.9, 0.5, 2.4), (-11180, -3225, CEIL + 26, 268, 0, 0.8, 0.45, 2.4),
                                                              (-10757, -3405, CEIL + 26, 88, 0, 0.95, 0.8, 2.4), (-10752, -3225, CEIL + 26, 272, 0, 0.9, 0.7, 2.4),
                                                              (-11090, -3368, MIDDLE + 20, 3, 0, 0.9, 0.7, 1.9), (-10940, -3372, MIDDLE + 20, 182, 0, 0.8, 0.75, 1.9), (-10862, -3190, MIDDLE + 20, 91, 0, 1.0, 0.6, 1.9),
                                                              (-11146, -3190, MIDDLE + 20, 270, 0, 0.9, 0.45, 1.9), (-10990, -3318, MIDDLE - 42, 86, 58, 0.62, 0.8, 1.7))):
    z -= 0.9 * (i % 8)
    p.add('Lobby/Torn', 'SM_Cave_Slab', x, y, z, yaw=yaw, pitch=pitch, scale=(wide, deep, thick))
    p.add('Lobby/Torn', 'SM_Cave_Slab_Bars', x, y, z, yaw=yaw, pitch=pitch, scale=(wide, deep, 1.0))
p.block(CLIP, OPEN[0] - 5, OPEN[1] + 5, OPEN[2] - 5, OPEN[3] + 5, CEIL - 2, CEIL + 40)            # whoever jumps on the highest slab hits their head as before


def rod(*points, thick=0.5):
    """Iron from the concrete, bent from point to point."""
    for a, b in zip(points, points[1:]):
        p.add('Lobby/Rods', 'SM_Conduit', *a, yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), pitch=math.degrees(math.atan2(b[2] - a[2], math.dist(a[:2], b[:2]))),
              scale=((math.dist(a, b) + 1.5) / 100, thick, thick))


rod((-10760, -3350, CEIL + 20), (-10828, -3346, CEIL + 14), (-10856, -3340, CEIL + 2), (-10866, -3336, CEIL - 24))
rod((-10950, -3540, CEIL + 24), (-10946, -3452, CEIL + 16), (-10938, -3420, CEIL - 20), (-10934, -3412, CEIL - 70))
rod((-11080, -3540, CEIL + 28), (-11086, -3440, CEIL + 22), (-11100, -3405, CEIL - 6), (-11108, -3398, CEIL - 48))
rod((-11198, -3300, CEIL + 30), (-11120, -3296, CEIL + 24), (-11086, -3290, CEIL - 2), (-11078, -3286, CEIL - 34))
rod((-10747, -3200, CEIL + 26), (-10822, -3206, CEIL + 20), (-10846, -3214, CEIL + 4), (-10856, -3218, CEIL - 20))
rod((-10747, -3430, CEIL + 34), (-10810, -3428, CEIL + 40), (-10836, -3424, CEIL + 70), (-10842, -3420, CEIL + 112))
rod((-11010, -3400, MIDDLE + 18), (-11004, -3290, MIDDLE + 14), (-10998, -3262, MIDDLE - 20), (-10996, -3256, MIDDLE - 74))
rod((-10800, -3150, MIDDLE + 24), (-10904, -3146, MIDDLE + 18), (-10934, -3140, MIDDLE - 12))
# What runs through the space above, from wall to wall
p.add('Lobby/Above', 'SM_Pipe', AX1 + 4, AY1 - 34, CEIL + 205, pitch=90, scale=(0.2, 0.2, (AX1 - AX0 + 8) / 1000))
p.add('Lobby/Above', 'SM_Pipe', AX0 + 40, AY1 + 4, MIDDLE + 190, yaw=90, pitch=90, scale=(0.3, 0.3, (AY1 - AY0 + 8) / 1000))
cable('Lobby/Above', (AX0 - 2, AY1 - 70, CEIL + 160), (AX1 + 2, AY1 - 58, CEIL + 128), 0.5)
# The rope of the winch comes in above the door and runs below the ceiling to the lift, on three rollers. `descent` has the wheel at its end, over the cabin
RUN = -4344                                     # middle of the rope
for i, x in enumerate((-10250, -10585, -10920)):
    a = p.single(f'Winch_Roller_{i}', 'SM_Rope_Roller', x, LOBBY[1] - 60, RUN - 35.5, yaw=180, folder='Mechanisms')
    turning.append((a, -15.0))
    for y in (-41, 41):
        iron('Lobby/Cable', x - 8, x + 8, LOBBY[1] - 60 + y - 3, LOBBY[1] - 60 + y + 3, RUN - 50, CEIL)
        iron('Lobby/Cable', x - 20, x + 20, LOBBY[1] - 60 + y - 13, LOBBY[1] - 60 + y + 13, CEIL - 5, CEIL + 2)
    iron('Lobby/Cable', x - 6, x + 6, LOBBY[1] - 60 - 44, LOBBY[1] - 60 + 44, RUN + 30, RUN + 40)
p.cut_block('Lobby/Walls', (LX - 30, LOBBY[1] - 60, RUN), 84, 60, RUN - 28, RUN + 40, along='y')          # over the door of the lift
for y0, y1, z0, z1 in ((-60, -39, -38, 56), (39, 60, -38, 56), (-40, 40, -38, -27), (-40, 40, 37, 56)):
    iron('Lobby/Cable', LX - 66, LX + 8, LOBBY[1] - 60 + y0, LOBBY[1] - 60 + y1, RUN + z0, RUN + z1)
rope_lib.run(p, 'Follow_Winch', 'Winch_Drum', winch_rope, turning, source_radius=277.5)

sign('Lobby/Signs', 'Lift', LX + 121, -4355, FLOOR + 362, 0, 1.0)            # the same sign as at the upper lever. On the pillar beside the lift, 170 wide, over the button that calls it
# Between sign and button: what the lift still waits for, the two signs of the engine hall, each with its lamp. They come on with the levers there
for i, (name, y) in enumerate((('Brake', -4400), ('Lift', -4306))):
    # Each on a plate of its own, with an iron edge and a hood over the lamp, and a conduit that leaves the button between them. So one takes them for something to read, not for light
    iron('Lobby/Signs', LX + 119, LX + 122, y - 43, y + 43, FLOOR + 139, FLOOR + 248)
    for y0, y1, z0, z1, out in ((y - 45, y - 41, 137, 250, 6), (y + 41, y + 45, 137, 250, 6), (y - 42, y + 42, 246, 250, 6), (y - 42, y + 42, 137, 141, 6), (y - 38, y + 38, 163.5, 166, 14)):
        iron('Lobby/Signs', LX + 120, LX + 122 + out, y0, y1, FLOOR + z0, FLOOR + z1)
    sign('Lobby/Signs', name, LX + 122, y, FLOOR + 207, 0, 0.4)
    p.light_row(f'Row_Lobby_{i}', [(LX + 160, y, FLOOR + 152, 0)], length=68, high=0.75, cold=True)

SX, SY = -10800, -1500                          # the small lift
A0, A1 = -10500, -10240                         # corridor from the lobby
p.room('Back/Corridor', A0, A1, -3040, SY + 130, FLOOR, FLOOR + 260, [('-x', SY - 120, SY + 120, 250)], wall=50, sides='-x+x+y')
for y in range(-2800, SY - 100, 420):
    p.block('Back/Corridor_Ribs', A0, A0 + 8, y - 12, y + 12, FLOOR, FLOOR + 259, collide=False)
    p.block('Back/Corridor_Ribs', A1 - 8, A1, y - 12, y + 12, FLOOR, FLOOR + 259, collide=False)
HOLE = 262
for x0, x1, y0, y1 in ((SX - HOLE - 50, SX - HOLE, SY - HOLE - 50, SY + HOLE + 50), (SX - HOLE, SX + HOLE, SY - HOLE - 50, SY - HOLE), (SX - HOLE, SX + HOLE, SY + HOLE, SY + HOLE + 50)):
    p.block('Back/Shaft', x0, x1, y0, y1, FLOOR - 90, 420)
for y0, y1, z0, z1 in ((SY - HOLE - 50, SY - 120, FLOOR - 90, 420), (SY + 120, SY + HOLE + 50, FLOOR - 90, 420), (SY - 120, SY + 120, FLOOR + 250, 0), (SY - 120, SY + 120, 270, 420), (SY - 120, SY + 120, FLOOR - 90, FLOOR)):
    p.block('Back/Shaft', SX + HOLE, A0 - 50 if z1 < -3000 and False else SX + HOLE + 50, y0, y1, z0, z1)
p.block('Back/Shaft', SX - HOLE - 50, SX + HOLE + 50, SY - HOLE - 50, SY + HOLE + 50, FLOOR - 140, FLOOR - 90)
p.block('Back/Shaft', SX - HOLE - 50, SX + HOLE + 50, SY - HOLE - 50, SY + HOLE + 50, 420, 470)
for z in range(FLOOR + 500, 0, 600):            # rings that pass by
    for y in (SY - HOLE + 5, SY + HOLE - 5):
        p.block('Back/Shaft_Rings', SX - HOLE, SX + HOLE, y - 5, y + 5, z - 14, z + 14, collide=False)
    p.block('Back/Shaft_Rings', SX - HOLE, SX - HOLE + 1, SY - HOLE + 10, SY + HOLE - 10, z - 14, z + 14, collide=False)       # flat, this side of the lift is open
# Its walls are only 15 cm away. At 420 they made the first guest sick, so it is slower now (24 s instead of 20 s), and sheets of steel on all sides ride along up to its frame. Only the way
# in and out stays open, as wide as the doors
short = p.lift('Lift_Short', SX, SY, FLOOR, -FLOOR, speed=260, acceleration=70.0, inside=(0, 218, 0), calls=[(A1, SY + 60, 180, 'start'), (-10300, SY - 120, 90, 'end')])
for name, x, y, z, long, wide, high in (('Left', 0, -240, 145, 451, 3, 286), ('Right', 0, 240, 145, 451, 3, 286), ('Back', -240, 0, 145, 3, 451, 286),
                                        ('Front_0', 240, -176, 145, 3, 100, 286), ('Front_1', 240, 176, 145, 3, 100, 286), ('Front_Edge_0', 239, -127, 144, 7, 6, 288), ('Front_Edge_1', 239, 127, 144, 7, 6, 288),
                                        ('Bar_Across', 0, 0, 306, 14, 470, 14), ('Bar_Along', 0, 0, 307.2, 470, 12, 14.5), ('Yoke', 0, 0, 320, 62, 62, 10), ('Sockets', 0, 0, 331, 44, 44, 12),
                                        *((f'Shoe_{k}', 12 * u, 247 * s, z, 6, 9, 24) for k, (u, s, z) in enumerate((u, s, z) for u in (-1, 1) for s in (-1, 1) for z in (296, -16)))):
    p.attach(p.single(f'Lift_Short_{name}', 'SM_Bar', SX + x, SY + y, FLOOR + z, scale=(long / 100, wide / 100, high / 100)), short)
# It hangs on four ropes. They move with it and end in the ceiling: M_Hoist_Rope is not drawn above the height it gets as data
for k, (x, y) in enumerate(((-15, -15), (-15, 15), (15, -15), (15, 15))):
    p.attach(p.single(f'Lift_Short_Rope_{k}', 'SM_Cable', SX + x, SY + y, FLOOR + 334, pitch=90, scale=((420 - 334 - FLOOR + 40) / 1000, 0.42, 0.42), data=(p.to_map(0, 0, 440)[2],), material='M_Hoist_Rope'), short)
p.add('Back/Shaft_Rails', 'SM_Bar', SX, SY, 414, scale=(0.8, 0.8, 0.14))
for y in (SY - 254, SY + 254):                  # two rails, its shoes hold on to them
    p.add('Back/Shaft_Rails', 'SM_Bar', SX, y, (FLOOR - 90 + 420) / 2, scale=(0.14, 0.17, (420 - FLOOR + 90) / 100))
p.attach(p.lamp('Lift_Short_Lamp', SX, SY, FLOOR + 262, 8, 520, strip=0), short)          # or one sees neither the ropes nor the cabin on the way
p.attach(p.single('Lift_Short_Glow', 'SM_LightStrip_Warm', SX, SY, FLOOR + 295, scale=(0.9, 0.4, 0.4)), short)
p.room('Back/Top', SX + HOLE + 50, -W - 160, SY - 120, SY + 120, 0, 270, wall=50, sides='-y+y')
# It opens the short way for good, so it is a lever and the place answers: a lamp on each side of the door comes on, then it goes up
p.light_row('Row_Short', [(-10260, SY - 60, 215, 90), (-W + 60, SY, 478, 0)], length=110, interval=0.45, max_lights=1, light_intensity=12, light_radius=1000.0)
p.lever('Lever_Short', -10230, SY + 120, 125, -90, [(L('Row_Short'), ACT.POWER_ON, 0.0), (L('Door_Short'), ACT.MOVE_TO_END, 0.7)])
conduit('Back/Conduit', (-10230, SY + 116, 147), (-10230, SY + 116, 252), (-10161, SY + 116, 252))

# --- Light ------------------------------------------------------------------------------------------------------------------------

def soft(label, x, y, z, out, size):
    """The haze around a lamp. Not for walls with a room behind them, it would come out on the other side."""
    a = math.radians(out)
    p.haze(f'Crane_Soft_{label}', x + 70 * math.cos(a), y + 70 * math.sin(a), z - 12, size * 0.7, size * 0.7, size * 0.5, (0.034, 0.020, 0.009), noise=-1.6)


x, y = (v + o for v, o in zip(rp.curve_points(way, 'bridge', 30, 400)[3][:2], (190, 0)))      # only its strip shines, 25 real lights are the limit
p.on_trail('Pier_0', 'SM_Lamp_Trail', (x, y, Z + 250), (x + 30, y, Z + 250), 0, 900, scale=(1, 0.35, 0.6), reach=900, air=(168, 0))
p.block('Pier/Lamp', x - 5, x + 5, y - 5, y + 5, Z, Z + 244, collide=False)
p.post_lamp('Pier_1', PX + 330, Y_END - 120, Z, 90, 20, 2100, 270, trail=True, reach=1000, air=(168, 0))      # without shadows: one sees it from the whole shaft, and they would be drawn from everywhere
for i, x in enumerate((-4300, 1900, -2100, 3500)):               # passing lamps for the ride, the second one in the narrow part
    p.wall_lamp(f'Ride_{i}', x, -W + 40, Z + 540 - 160 * (i % 2), 90, 26, 2600, 200, light=i != 3, trail=True, reach=1800, air=(174, 110))
p.wall_lamp('Dock', EAST, -W + 40, Z + 440, 90, 26, 1500, 170, trail=True, reach=1800, air=(174, 110))                      # over the door of the hall
# Beside the red leaf and low below the red shutters of the window. Their light stands away from the wall, or it only grazes what is red
for label, x, z, power, reach, length in (('Loft_Door', WEST + 560, Z + 360, 26, 1350, 160), ('Loft_Red', -6420, Z + 62, 22, 850, 140)):
    p.wall_lamp(label, x, -W + 50, z, 90, power, reach, length, trail=True, reach=1800, shine=(x - 40, -W + 260, z + 20))
p.wall_lamp('Loft', -5260, -10500, Z + 330, 180, 7.2, 1800, 120, light=False, color=COLD)         # the lights of these two are made here, because only a light that is there can have an area
p.light_area(p.lamp('Crane_Loft', -5260, -10500, Z + 330, 7.2, 1800, shadows=True, strip=0, color=COLD), ['Here_crane_2', 'Here_crane_4', 'Here_crane_7'])
p.wall_lamp('Loft_Low', GX - 640, RY1 - 5, LOWER + 330, -90, 13.5, 1300, 150, color=COLD)         # low and from the side, so that every tooth of the wheel has a bright edge
p.light_area(p.lamp('Crane_Loft_Pale', -6250, RY0 + 170, Z - 40, 85, 1500, color=COLD, strip=0), ['Here_crane_2', 'Here_crane_4', 'Here_crane_7'])       # what falls in through the openings
p.trail_zones |= {'Loft': ['Here_crane_2', 'Here_crane_4', 'Here_crane_7'], 'Hall': ['Here_crane_3', 'Here_crane_6']}
p.ceiling_lamp('Loft_Under', -5480, -10470, LOWER + 100, 0, 9, 1100, 110, trail='Loft', reach=850)            # below the gallery behind the wheel, where one saw a black hole
p.wall_lamp('Loft_Chain', -7330, RY0 + 60, Z + 330, 90, 16, 1400, 120, trail='Loft', reach=1000)
p.wall_lamp('Hall_Door', EAST - 420, Y1 - 5, Z + 300, -90, 5.4, 1700, 140, light=False, color=COLD)
p.light_area(p.lamp('Crane_Hall_Door', EAST - 420, Y1 - 35, Z + 300, 11.7, 1900, shadows=True, strip=0, color=COLD), ['Here_crane_3', 'Here_crane_6'])
for i, (x, power) in enumerate(((3960, 50), (5420, 95))):                            # what falls in through the two openings behind the winch
    p.lamp(f'Crane_Hall_Pale_{i}', x, Y0 + 150, LOW + 330, power * 0.9, 1500, strip=0, color=COLD)
p.wall_lamp('Hall_Brake', EAST - 488, Y0 + 5, LOW + 440, 90, 13.5, 1500, 70, color=COLD)         # over the lever, onto the brake
p.wall_lamp('Hall_East', X1 - 5, -11300, Z + 420, 180, 8.1, 1200, 140, color=COLD)
p.wall_lamp('Hall_Up', X0 + 5, PLAN[0], UP + 420, 0, 11, 900, 160, trail='Hall')                   # over the plan
p.wall_lamp('West_Dock', -9000, -W + 40, Z + 330, 90, 18, 2000, 160, trail=True, reach=1500, air=(174, 110))
p.wall_lamp('West_Next', -W + 40, -8760, Z + 300, 0, length=200, light=False, trail=True, reach=1200)                                # only a strip: where the way goes on
p.wall_lamp('West_Stair', -W + 40, -6700, Z + 100, 0, 18, 1900, 160, trail=True, reach=1750, air=(174, 110))
p.wall_lamp('Lobby_Door', -W + 40, -4900, FLOOR + 400, 0, 18, 1900, 160, trail=True, reach=1300)
p.wall_lamp('Lift_Long', LX, -3830, FLOOR + 470, 0, 26, 1300, 170, trail=True, reach=1500)                   # over the way on. The corridor on the right only leads back up, its first half stays dark
p.wall_lamp('Lobby', -10560, -4895, FLOOR + 330, 90, 8, 1300, 120, trail=True, reach=900)
p.wall_lamp('Corridor', A1 - 5, -1800, FLOOR + 215, 180, 6, 560, 90, high=0.7, trail=True)
p.wall_lamp('Short_Top', -10330, SY + 115, 215, -90, 7, 1000, 90, high=0.7, trail=True)
p.wall_lamp('Hall_Pit', EAST + 260, FRONT - 5, LOW + 330, -90, 9.9, 1700, 170, color=COLD)      # behind the drum: it stands in front of this light, and one sees where the wall is
p.haze('Crane_Hall', DX, DY, LOW + 60, 1200, 700, 420, (0.022, 0.018, 0.013), noise=-1.0)

# --- Sound, zones --------------------------------------------------------------------------------------------------------------------

p.sound('Crane_Wind', 'Wind_Open_Loop', PX, LINE + 1500, Z, 0.5, 6000, 0.9)
p.sound('Crane_Hall', 'Rumble_Loop', DX, DY, LOW + 200, 0.4, 2600, 0.8)
p.sound('Crane_Loft', 'Rumble_Loop', GX, GY, GZ, 0.35, 1900, 1.1)
p.sound('Crane_Lobby', 'Hum_Loop', -10650, -4000, CEIL - 60, 0.3, 1500, 0.85)
p.sound('Crane_West', 'Wind_Open_Loop', -9600, -6500, Z - 300, 0.45, 3500, 1.0)
p.here(-1900, 900, -7600, -2900, -7500, -1500, 'crane pier')
p.here(-3500, 2900, -W, -7550, -7500, -1500, 'crane ride')
p.here(-8100, -5000, RY0 - 150, -W, LOWER - 300, -2900, 'crane loft')
p.here(X0 - 150, X1 + 150, Y0 - 150, -W, LOW - 200, -2800, 'crane hall')
p.here(-W, -8400, -W, -2700, -7500, -2500, 'crane west')
p.here(-11900, -W, -5000, -1100, FLOOR - 200, 500, 'crane lobby')
p.here(2900, 6000, -W, -7550, -7500, -1500, 'crane ride east')                 # both ends of the ride, for the lights with shadows behind the doors there
p.here(-9750, -3500, -W, -7550, -7500, -1500, 'crane ride west')
p.mood('Hall', X0, X1, Y0, Y1, LOW - 50, TOP, 'inside', priority=1, blend=2.0, fog_density=0.004)
p.mood('Loft', RX0, RX1, RY0, RY1 - 20, LOWER - 50, ROOF, 'inside', priority=1, blend=2.0, fog_density=0.004)
p.mood('Lobby', LX - 60, -W - 80, -4900, -1100, FLOOR - 100, 450, 'inside', priority=1, blend=2.0)

# --- Route --------------------------------------------------------------------------------------------------------------------------------

for x, y, z in rp.curve_points(way, 'bridge', 30, 500)[1:-1]:
    p.go('walk', x, y, z)
p.go('shot', '01_Gantry', -85, 6)
p.go('walk', PX, Y_END - 140, Z)
p.go('expect', 'Sphere_Crane')
p.go('walk', PX, LINE + 600, Z)
p.go('walk', PX + 60, LINE - 330, Z)
p.go('walk', PX + 200, LINE - 330, Z)
p.go('use', 'Lever_Crane')
p.go('sleep', 2.5)
p.go('shot', '02_Ride', 60, 12)
p.go('wait', 'Gantry', 1)
p.go('walk', EAST, LINE - 330, Z)
p.go('walk', EAST, -9400, Z)
p.go('shot', '03_HallDoor', -90, 5)
p.go('walk', EAST, -10250, Z)
p.go('shot', '04_Winch', -90, -5)
p.go('walk', 6300, -10355, Z)
p.go('expect', 'Sphere_Engine')
p.go('walk', 3500, -10400, Z)
p.go('walk', 3500, FRONT - 125, Z)
p.go('walk', 4480, FRONT - 125, LOW)
p.go('walk', 4480, -11260, LOW)
p.go('walk', 4050, -11330, LOW)
p.go('walk', 4050, -12250, LOW)
p.go('walk', EAST - 340, Y0 + 170, LOW)
p.go('use', 'Lever_Brake')
p.go('wait', 'Brake_1', 1)
p.go('walk', 4180, -12330, LOW)
p.go('shot', '05_Brake', 36, 22)
p.go('walk', 4050, -12250, LOW)
p.go('walk', 4050, -11330, LOW)
p.go('walk', 4480, -11260, LOW)
p.go('walk', 4480, FRONT - 125, LOW)
p.go('walk', 3500, FRONT - 125, Z)
p.go('walk', 3500, -10400, Z)
p.go('walk', 6320, -10450, Z)
p.go('walk', 6320, -10820, Z)
p.go('walk', 6320, -11780, UP)
p.go('walk', 6100, -12430, UP)
p.go('walk', 5400, -12430, UP)
p.go('jump', 5215, -12430, 4810, -12430, UP)
p.go('walk', X0 + 170, -12430, UP)
p.go('walk', X0 + 140, -12300, UP)
p.go('use', 'Lever_Descent')
p.go('sleep', 3.6)
p.go('walk', X0 + 300, -12350, UP)
p.go('shot', '06b_Plan', 123, 6)
p.go('walk', X0 + 140, -12300, UP)
p.go('sleep', 1.4)
p.go('shot', '06_WinchTurns', 25, -10)
p.go('walk', X0 + 165, -11320, UP)
p.go('jump', X0 + 200, -11280, X0 + 200, -11110, Z + 250)
p.go('jump', X0 + 200, -11050, X0 + 200, -10900, Z)
p.go('walk', 3560, -10400, Z)
p.go('walk', EAST, -10380, Z)
p.go('walk', EAST, LINE - 330, Z)
p.go('walk', EAST + 200, LINE - 330, Z)
p.go('use', 'Lever_Crane')
p.go('sleep', 10.5)
p.go('shot', '07_NarrowPart', 150, 4)
p.go('sleep', 5.0)
p.go('shot', '08_LongRide', 90, 10)
p.go('wait', 'Gantry', 0)
p.go('walk', WEST, LINE - 330, Z)
p.go('walk', WEST, -9400, Z)
p.go('shot', '09_LoftDoor', -90, 5)
p.go('walk', WEST, -10400, Z)
p.go('shot', '10_Loft', 212, -10)
p.go('walk', WEST, BACK, Z)
p.go('walk', E_IN + 40, BACK, Z)
p.go('walk', E_IN - 850, BACK, LOWER)
p.go('walk', -7260, BACK, LOWER)
p.go('walk', -7260, -10540, LOWER)
p.go('shot', '11_Wheel', -20, 8)
p.go('walk', W_IN + 900, -10540, LOWER)
p.go('walk', W_IN + 900, FRONT_LANE, LOWER)
p.go('walk', W_IN - 40, FRONT_LANE, Z)
p.go('walk', -7300, -10600, Z)
p.go('expect', 'Sphere_Loft')
p.go('walk', CHAIN[0] - 62, CHAIN[1] - 60, Z)
p.go('use', 'Chain_Loft')
p.go('wait', 'Loft_Shutter_1', 1)
p.go('walk', -7330, -10560, Z)
p.go('shot', '12_Shutters', 42, 22)
p.go('wait', 'Loft_Gate', 1)
p.go('walk', sum(GATE) / 2, -10300, Z)
p.go('walk', sum(GATE) / 2, -9810, Z)
p.go('shot', '12b_Wreck', 118, 2)
p.go('walk', -7700, -9810, Z)
p.go('jump', -7860, -9810, -8230, -9810, Z)
p.go('walk', -8700, -9810, Z)
p.go('walk', -9810, -9500, Z)
p.go('shot', '13_West', 85, 0)
p.go('shot', '13b_WestWreck', 45, -4)
p.go('jump', -9810, -8330, -9810, -7980, Z - 60)
p.go('walk', -9810, -7080, Z - 60)
p.go('walk', -9810, -6120, Z - 560)
p.go('walk', -9810, -5200, FLOOR)
p.go('walk', -9780, -4000, FLOOR)
p.go('shot', '14_LobbyDoor', 180, 5)
p.go('walk', -10400, -4000, FLOOR)
p.go('shot', '15_Lobby', 172, 2)
p.go('walk', -10410, -3300, FLOOR)
p.go('walk', -10370, -2900, FLOOR)
p.go('walk', -10370, SY, FLOOR)
p.go('walk', SX, SY + 70, FLOOR)
p.go('use', 'Button_Lift_Short')
p.go('wait', 'Lift_Short', 1)
p.go('walk', -10230, SY, 0)
p.go('use', 'Lever_Short')
p.go('wait', 'Door_Short', 1)
p.go('walk', -9820, SY, 0)
p.go('shot', '16_FirstLedge', 60, 10)
p.go('walk', -10230, SY, 0)
p.go('walk', SX, SY + 70, 0)
p.go('use', 'Button_Lift_Short')
p.go('wait', 'Lift_Short', 0)
p.go('walk', -10370, SY, FLOOR)
p.go('walk', -10370, -2900, FLOOR)
p.go('walk', -10410, -3300, FLOOR)
p.go('walk', -10500, -4000, FLOOR)
p.go('walk', -10800, -4000, FLOOR)

p.reflection('Crane_Hall', DX - 600, DY + 700, Z + 250, 1800)
p.reflection('Crane_Loft', -6700, -10650, Z + 200, 1500)
p.reflection('Crane_Lobby', -10650, -4000, FLOOR + 220, 1000)
p.bench('412_Gantry', PX, Y_END - 200, Z + 165, -80, 5)
p.bench('413_Hall', EAST, -10300, Z + 165, -80, -4)
p.bench('414_West', -9800, -9300, Z + 165, 80, 4)
p.bench('415_Lobby', -10150, -4000, FLOOR + 165, 180, 0)
# Lights and mist of the halls only shine while one can see them
look.only_from(p, 'Hall', ('Crane_Hall_Pale_*', 'Haze_Crane_Hall_Pale_*', 'Haze_Crane_Hall', 'Crane_Hall_Brake', 'Crane_Hall_East', 'Crane_Hall_Pit'), ('Here_crane_3', 'Here_crane_6'))
look.only_from(p, 'Loft', ('Haze_Loft_Pale_*', 'Crane_Loft_Low'), ('Here_crane_2', 'Here_crane_4', 'Here_crane_7'))
RESULT = p.finish()
RESULT['look'] = look.dress(p, look.CRANE)
