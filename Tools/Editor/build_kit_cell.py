"""Builds what somebody left in the first rooms of the game, in /Game/Stratum/Greybox. Units are cm. Safe to run again.
Needs build_kit.py, build_kit_demo.py, build_kit_growth.py, build_kit_round.py and build_kit_things.py (their materials).

  SM_Cell_Stove, _Glow       a stove made of a barrel, faces +X, stands 100 in front of a wall. Its pipe goes up to 300 and back into the wall. The embers behind its door flicker
  SM_Cell_Shelf, _Tins       shelf on a wall, faces +X, 168 wide, 172 high, with tins and jars
  SM_Cell_Boards             planks on the floor, 270 x 170, 8 high
  SM_Cell_Days               days counted with chalk, on the wall between two ribs of a vault, faces +X, origin on the floor, 360 wide
  SM_Cell_Days_Last          the same, but it ends in the middle of a row
  SM_Cell_Model, _Metal, _Thread, _Warm, _Cold      the shaft outside, built of scrap by somebody who has seen it. 1 cm is 1 m. Origin on the floor, 455 high.
                             Its first door lies 300 above the floor. Like out there: -X the wall with the door, +Y the wall with the hoist, +X the ring
  SM_Cell_Ladder             a stepladder, 190 high
  SM_Cell_Drawings, _Lines   sheets of paper on a wall, faces +X, 250 x 130, origin in the middle
  SM_Cell_Cord               the cord of the lamp, for a lever that is pulled down. Origin at its knob, 66 high
  SM_Cell_Lamp_Glass         the glass of SM_Lamp_Cage, it reads from custom primitive data 0 how bright it is (AStratumHomeLamp)
  SM_Cell_Chalk              a piece of chalk, 9 long. It lies on what is behind it (-X), so its actor points up where it lies on something
  SM_Cell_Stroke             a tenth of a stroke of chalk, faces +X, 1 high. Ten above each other are one more round
  SM_Shaft_Last, _Glow       SM_Shaft_Lamp and its light on the wall, for AStratumLastLamps
  SM_Cell_Slit_View          what one sees through the slit in the corridor, faces +X. The depth is worked out by its material, like the mouth in build_kit_shaft3.py
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import Shape, custom, existing, lib, material, mel, new_material, report, static_mesh
from round_lib import Round

KINDS = unreal.CustomMaterialOutputType
UNLIT = unreal.MaterialShadingModel.MSM_UNLIT
ALWAYS = 99999                  # as `size`: a part that no LOD leaves out
Z0 = 300.0                      # where the first door is in the model
meshes = {}


# --- Materials -----------------------------------------------------------------------------------------------------

def linked(source, pin, target, name=''):
    if not mel.connect_material_expressions(source, pin, target, name):
        raise RuntimeError(f'{source.get_name()} was not connected to {name or target.get_name()}')
    return target


def finished(name, mat, look):
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the result was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def passed(node, source, y):
    """From the vertex to the pixel shader."""
    return linked(source, '', node(unreal.MaterialExpressionVertexInterpolator, -900, y)), ''


EMBERS = '''
const float2 q = Pos.yz * 0.55;
const float a = sin(q.x * 1.7 + sin(q.y * 2.3 + 0.31 * Time)) * sin(q.y * 1.9 - 0.23 * Time);
const float b = sin(3.1 * q.x + 0.9 * Time) * sin(2.7 * q.y + 1.3 * Time);
const float heat = saturate(0.5 + 0.38 * a + 0.12 * b) * (0.92 + 0.08 * sin(2.3 * Time) * sin(3.7 * Time));
return lerp(float3(0.35, 0.03, 0.004), float3(9.0, 2.6, 0.45), heat * heat);
'''
# In the space of the window: `Pos` on its sheet, `d` where the view goes, -X is in. A wall 90 m away with a few windows, mist from below, a lantern that somebody lets down on a rope
SLIT = '''
const float3 w = -normalize(Toward);
const float2 A = normalize(Axis.xy);
float3 d = float3(dot(w.xy, A), dot(w.xy, float2(-A.y, A.x)), w.z);
if (d.x > -0.02) return AIR;                                            // along the wall
d += 0.0002 * (1.0 - step(0.0001, abs(d)));
const float up = d.z / -d.x, side = d.y / -d.x;
const float glow = 0.95 * exp(-(up + 0.30) * (up + 0.30) / 0.045 - (side - 0.10) * (side - 0.10) / 0.09) + 0.12;
float3 color = AIR + GLOW * glow;                                       // light in the haze, far below
for (int i = 0; i < 3; ++i)                                             // three rows of masses, 150, 82 and 43 m away. Some hang, some stand
{
	const float away = i == 0 ? 15000.0 : i == 1 ? 8200.0 : 4300.0;
	const float wide = i == 0 ? 1500.0 : i == 1 ? 1150.0 : 820.0;
	const float t = (-away - Pos.x) / d.x;
	const float2 q = Pos.yz + d.yz * t;
	const float soft = 4.0 + 0.0016 * t;
	const float k = floor(q.x / wide);
	const float h = frac(sin(k * 12.9898 + i * 37.7) * 43758.5453), h2 = frac(h * 91.7), h3 = frac(h * 417.3);
	// Every mass is made of seven strips of different height, and of storeys of different width. That is what everything grown out there looks like, and no edge is long
	const float strip = floor((q.x / wide - k) * 7.0), storey = floor(q.y / (0.17 * wide) + 5.0 * h);
	const float s1 = frac(sin(k * 53.13 + strip * 17.77 + i * 5.1) * 24634.63), s2 = frac(s1 * 83.1), r1 = frac(sin(storey * 41.17 + k * 9.73 + i * 3.7) * 15731.7);
	const float half_wide = wide * lerp(0.24, 0.52, h2) * lerp(0.74, 1.06, r1), f = abs(q.x - (k + 0.5) * wide);
	const float foot = (lerp(-0.10, 0.26, h3) - 0.15 * s1 * s1) * away, top = (lerp(-0.30, -0.04, h2) + 0.13 * s2 * s2) * away;
	const float inside = 1.0 - smoothstep(half_wide, half_wide + soft, f);
	float mass = inside * max(smoothstep(foot - soft, foot + soft, q.y) * step(0.38, h), (1.0 - smoothstep(top - soft, top + soft, q.y)) * step(h, 0.70));
	const float beside = abs(frac(q.x / wide * 7.0) - 0.5) * wide / 7.0;                // ropes below what hangs, masts on what stands
	const float thin = 1.0 - smoothstep(3.0, 3.0 + soft, beside);
	mass = max(mass, 0.8 * thin * inside * (step(0.55, s2) * step(0.38, h) * step(foot - 0.16 * s2 * away, q.y) + step(0.80, s1) * step(h, 0.70) * step(q.y, top + 0.09 * s1 * away)));
	const float across = q.y - (i == 0 ? 1500.0 : i == 1 ? -1250.0 : 900.0) - 0.06 * q.x;            // a bridge of lattice from mass to mass, one in each row
	const float high_b = 0.0105 * away, zig = abs(abs(frac(q.x / (2.6 * high_b)) - 0.5) * 4.0 - 1.0) * high_b - high_b * 0.5 - across;
	mass = max(mass, step(abs(across), high_b * 0.62) * max(1.0 - smoothstep(6.0, 6.0 + soft, abs(abs(across) - 0.5 * high_b)), 1.0 - smoothstep(5.0, 5.0 + soft, 0.6 * abs(zig))));
	const float tone = lerp(0.72, 1.25, frac(sin(floor(q.y / (0.55 * wide) + h * 7.0) * 78.233 + k * 3.1 + strip * 11.9) * 9371.3)) * lerp(0.85, 1.1, r1);
	const float haze = i == 0 ? 0.46 : i == 1 ? 0.22 : 0.06;
	color = lerp(color, AIR * 0.6 + GLOW * haze * tone * (0.35 + glow), saturate(mass));
	if (i == 1)
	{
		const float row = floor(q.y / 260.0), some = frac(sin(row * 41.7 + k * 289.1) * 9371.3);
		color += LAMP * 0.3 * step(0.97, some) * mass * (1.0 - smoothstep(0.5, 1.0, max(abs(f - 0.4 * half_wide) / 24.0, abs(q.y - (row + 0.5) * 260.0) / 40.0)));
	}
}
const float t2 = (-5200.0 - Pos.x) / d.x;                               // the lantern on its rope, 52 m away
const float2 p = Pos.yz + d.yz * t2 - float2(700.0, 0.0);
const float high = 1500.0 - 4200.0 * abs(2.0 * frac(Time / 170.0) - 1.0) * 0.5;
const float2 to = p - float2(0.0, high);
color = lerp(color, AIR * 0.5, 0.8 * smoothstep(5.0 + 0.0016 * t2, 3.0, abs(p.x)) * step(high, p.y));
color += LAMP * (1.6 * smoothstep(1.0, 0.4, length(to / float2(17.0, 25.0))) + 0.10 * exp(-dot(to, to) / 22000.0));
const float t1 = (-900.0 - Pos.x) / d.x;                                // black and near: two pipes and a strut
const float2 s = Pos.yz + d.yz * t1;
const float edge = 0.6 + 0.0016 * t1;
float black = smoothstep(34.0 + edge, 34.0, abs(s.x + 420.0)) + smoothstep(13.0 + edge, 13.0, abs(s.x + 330.0)) + smoothstep(11.0 + edge, 11.0, abs(s.y - 0.42 * s.x - 150.0));
return lerp(color, AIR * 0.35, saturate(black));
'''


def color3(value):
    return 'float3({:.4f}, {:.4f}, {:.4f})'.format(*value)


def view_material(name, code, **colors):
    mat, node = new_material(name, shading_model=UNLIT)
    for key, value in colors.items():
        code = code.replace(key, color3(value))
    turned = node(unreal.MaterialExpressionTransform, -1100, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    linked(node(unreal.MaterialExpressionConstant3Vector, -1300, 300, constant=unreal.LinearColor(1, 0, 0, 0)), '', turned)
    inputs = dict(Pos=passed(node, node(unreal.MaterialExpressionLocalPosition, -1100, 0), 0), Axis=passed(node, turned, 300), Toward=(node(unreal.MaterialExpressionCameraVectorWS, -900, 500), ''),
                  Time=(node(unreal.MaterialExpressionTime, -900, 650), ''))
    return finished(name, mat, custom(node, code, KINDS.CMOT_FLOAT3, **inputs))


def embers_material(name):
    mat, node = new_material(name, shading_model=UNLIT)
    return finished(name, mat, custom(node, EMBERS, KINDS.CMOT_FLOAT3, Pos=passed(node, node(unreal.MaterialExpressionLocalPosition, -1100, 0), 0), Time=(node(unreal.MaterialExpressionTime, -900, 200), '')))


# --- In the room ---------------------------------------------------------------------------------------------------

def stove():
    s = Round()
    s.lathe(0, 0, 0, [(25, 15), (28, 17), (28, 38), (29.5, 39), (29.5, 41), (28, 42), (28, 60), (29.5, 61), (29.5, 63), (28, 64), (28, 78), (0, 78)], sides=20, size=ALWAYS)
    s.box(0, 0, 80, 64, 60, 3.4, size=30, bevel=0.8)                    # the plate to cook on
    for k in range(3):
        a = math.radians(120 * k + 60)
        s.bar((20 * math.cos(a), 20 * math.sin(a), 17), (27 * math.cos(a), 27 * math.sin(a), 0), 4, 4, size=8)
    for y in (-13, 13):                                                 # frame and door, its slits stay open
        s.box(28.5, y, 40, 6, 4, 30, size=8, bevel=0.5)
    for z in (26, 54):
        s.box(28.6, 0, z, 6.4, 30, 4, size=8, bevel=0.5)
    for z in (31, 36, 41, 46, 51):
        s.box(29.4, 0, z, 2, 23, 1.7, size=4)
    s.box(32, 15.6, 40, 3, 3, 6, size=4).tube(35, 10, 40, 1.1, 9, 8, pitch=90, size=4)
    s.box(33, 0, 13, 22, 34, 2, size=8)                                 # tray for the ash
    pipe = [(-14, 0, 80), (-14, 0, 272), (-20, 0, 290), (-40, 0, 298), (-110, 0, 300)]
    s.path(pipe, 7.5, 12, size=ALWAYS)
    for z in (84, 150, 218):
        s.tube(-14, 0, z, 9, 5, 12, size=8)
    s.box(-101, 0, 300, 5, 30, 30, size=10, bevel=0.6)
    s.bar((-14, 0, 236), (-100, 0, 236), 3, 1.6, size=6)
    return s


def stove_glow():
    return Round().sheet(2, 2, lambda u, v: (27.0, 23.0 * (u - 0.5), 28.5 + 24.0 * v), size=ALWAYS, up=(1.0, 0.0, 0.0))


SHELVES = (52, 102, 152)


def shelf():
    r = random.Random(11)
    s = Round(grain=True)
    for y in (-79, 79, 4):
        s.box(3, y, 86, 4, 8, 172, size=12, roll=r.uniform(-0.6, 0.6), bevel=0.4)
        for z in SHELVES:
            s.bar((5, y, z - 22), (24, y, z - 3), 4, 3.4, size=8)
    for z in SHELVES:
        s.box(17, 0, z, 27, 168, 3, size=20, roll=r.uniform(-0.8, 0.8), yaw=r.uniform(-0.5, 0.5), bevel=0.4)
    return s


def tins():
    """In rows, the way somebody does it who has a lot of time."""
    r = random.Random(4)
    s = Round()
    for z, first, last, gap in ((SHELVES[0], -72, 74, 0.1), (SHELVES[1], -74, 30, 0.22), (SHELVES[2], -40, 72, 0.3)):
        y = first
        while y < last:
            q = r.choice((4.2, 5.2, 5.2, 6.4))
            tall = r.choice((9, 11, 14)) if q < 6 else r.choice((8, 17))
            if r.random() > gap:
                x = r.uniform(12, 20)
                s.lathe(x, y + q, z + 1.7, [(q, 0), (q, tall), (q - 0.4, tall), (q - 0.6, tall - 0.6), (0, tall - 0.6)], sides=14, size=8)
                if r.random() < 0.35 and tall < 12:
                    s.lathe(x + 0.4, y + q - 0.3, z + 1.7 + tall, [(q, 0), (q, tall), (q - 0.4, tall), (q - 0.6, tall - 0.6), (0, tall - 0.6)], sides=14, size=8)
            y += 2 * q + r.uniform(0.4, 1.6)
    return s


def boards():
    r = random.Random(31)
    s = Round(grain=True)
    for x in (-110, 0, 108):
        s.box(x, 0, 2.2, 9, 162, 4.4, size=8)
    y = -85.0
    while y < 80:
        wide = r.uniform(15, 23)
        long = r.uniform(236, 272)
        s.box(r.uniform(-6, 6), y + wide / 2, 6.2 + r.uniform(-0.15, 0.15), long, wide - 0.7, 3.4, yaw=r.uniform(-0.35, 0.35), size=20, bevel=0.35)
        y += wide
    return s


# --- Days ----------------------------------------------------------------------------------------------------------

def days(last=False):
    """Groups of five on the flat part of a vault, 148 from its middle. Flat strokes, one sees them from the front only."""
    r = random.Random(77 if last else 70)
    own = random.Random(177 if last else 170)          # how the hand was that day. Its own, so that the places of the strokes stay: the next one is made by the player
    s = Round()
    strokes = []
    rows = 8
    for row in range(rows):
        z = 150 - 13.6 * row
        for side in (-1, 1):
            y = -180 if side < 0 else 14
            end = -14 if side < 0 else 180
            wave = r.uniform(0, 6)
            while y + 11 < end:
                if last and (row > 4 or (row == 4 and side > 0 and y > 60)):
                    break
                base = z + 0.9 * math.sin(y / 31 + wave)
                n = 4 if not (last and row == 4 and side > 0 and y > 48) else 3
                first = len(strokes)
                lean, up, tall, press = own.gauss(0, 0.55), own.gauss(0, 0.55), own.uniform(0.80, 1.16), own.choice((0.55, 0.8, 0.8, 1.0, 1.0, 1.25))
                for k in range(n):
                    x = y + 2.3 * k + r.uniform(-0.3, 0.3)
                    strokes.append((x, base + up - tall * r.uniform(3.6, 4.6), x + r.uniform(-0.6, 0.9) + lean, base + up + tall * r.uniform(3.4, 4.6) + own.gauss(0, 0.35), press * r.uniform(0.8, 1.25)))
                if n == 4:
                    strokes.append((y - 1.6 + r.uniform(-0.4, 0.4), base - r.uniform(1.6, 3.2), y + 8.6 + r.uniform(-0.4, 0.4), base + r.uniform(1.6, 3.2), r.uniform(0.8, 1.25)))
                if y - 2.5 < side * 95.2 + 1.5 and y + 9.5 > side * 95.2 - 1.5:       # nobody writes across the gap between two plates
                    del strokes[first:]
                y += 12.2 + r.uniform(0, 1.6)

    def build(out, error):
        for a, b, c, d, wide in ((-a, b, -c, d, wide) for a, b, c, d, wide in strokes):          # one reads it from the front, where +Y is on the left
            long = math.hypot(c - a, d - b)
            nx, ny = -(d - b) / long * wide / 2, (c - a) / long * wide / 2
            corners = [(0.0, a + nx, b + ny), (0.0, c + nx * 0.6, d + ny * 0.6), (0.0, c - nx * 0.6, d - ny * 0.6), (0.0, a - nx, b - ny)]
            u, v = (corners[1][1] - corners[0][1], corners[1][2] - corners[0][2]), (corners[2][1] - corners[0][1], corners[2][2] - corners[0][2])
            if u[0] * v[1] - u[1] * v[0] < 0:
                corners.reverse()
            out.face(corners, [(1.0, 0.0, 0.0)] * 4)
    return s.part(ALWAYS, build)


# --- The model of the shaft ----------------------------------------------------------------------------------------

POST, TOP = 104.0, 455.0        # its corners and its height
RING = (102.0, 52.0, Z0 + 110)  # as in strata.py, in meters
TANK = (-98.0, 32.0)
WAYS = {                        # x, y, height below or above the first door
    'ledge': [(-97, 5, 0), (-97, 19, 0), (-86, 24, 0), (-84, 36, 0), (-88, 46, 0), (-95, 50, 0)],
    'bridge': [(-95, 62, 3), (-86, 78, 3), (-70, 90, 3), (-50, 97, 3), (-20, 97, -2), (30, 97, -2)],
    'down': [(30, 97, -2), (12, 97, -15), (-14, 97, -24), (-15, 74, -24), (-15, 52, -24)],
    'pillar': [(-15, 52, -24), (-14, 17, -34), (-17, 4, -38), (-13, -12, -40), (-8, -17, -40), (-9, -32, -40), (-6, -58, -40), (-5, -88, -40)],
    'crane': [(-5, -92, -40), (50, -93, -40), (-60, -94, -40), (-97, -93, -40), (-99, -62, -41), (-101, -40, -46)]}


def spot(q):
    return q[0], q[1], Z0 + q[2]


def wall_boards(s, r, along, low, high):
    """One wall of scrap wood on battens. `along(a, out)` gives (x, y) for a place on it from -100 to 100, `out` towards its back."""
    yaw = 90 if along(1, 0)[0] == along(0, 0)[0] else 0
    a = -100.0
    while a < 96:
        wide = min(100 - a, r.uniform(15, 32))
        if 100 - a - wide < 9:
            wide = 100 - a
        z = low + r.uniform(0, 26)
        while z < high - 8:
            tall = min(high - z, r.uniform(24, 72))
            if r.random() > 0.045:
                thick = r.choice((1.2, 2.2, 3.4, 5.4))
                s.box(*along(a + wide / 2, 2 - thick / 2), z + tall / 2, wide - r.uniform(0.2, 0.9), thick, tall - r.uniform(0.2, 1.1), yaw=yaw, size=14, bevel=0.25)
            z += tall
        a += wide
    for z in range(int(low) + 14, int(high), 58):
        s.box(*along(0, 4.4), z, 206, 2.6, 4, yaw=yaw, size=14)


def model_wood():
    r = random.Random(1903)
    s = Round(grain=True)
    for x in (-POST, POST):
        for y in (-POST, POST):
            s.box(x + 3.5 * (1 if x > 0 else -1), y + 3.5 * (1 if y > 0 else -1), TOP / 2, 6, 6, TOP, size=ALWAYS, bevel=0.5)
    for z in (6, 88, TOP - 4):                                          # frames that hold them together
        for q in (-POST - 3.5, POST + 3.5):
            s.box(0, q, z, 214, 4.6, 6.6, size=ALWAYS, bevel=0.4)
            s.box(q, 0, z + 0.3, 4.4, 214, 6.4, size=ALWAYS, bevel=0.4)
    for x in range(-90, 91, 30):                                        # floor of planks
        s.box(x, 0, 11.2, 27, 206, 2.4, yaw=r.uniform(-0.6, 0.6), size=20, bevel=0.3)
    wall_boards(s, r, lambda a, out: (-100 - out, a), 92, TOP - 9)
    wall_boards(s, r, lambda a, out: (a, 100 + out), 92, TOP - 9)
    for a, b in (((-POST, 0), (0, 0)), ((0, POST), (0, 0))):            # not finished down there: only struts
        for side in (-1, 1):
            p = (a[0] + (0 if a[0] else side * 98), a[1] + (0 if a[1] else side * 98), 12)
            q = (a[0], a[1], 86)
            s.bar(p, q, 2.4, 4, size=12)
    for line, wide in (('ledge', 4.4), ('bridge', 4.4), ('down', 3.8)):                 # its ledges and bridges
        points = [spot(q) for q in WAYS[line]]
        for p, q in zip(points, points[1:]):
            s.bar((*p[:2], p[2] - 0.6), (*q[:2], q[2] - 0.6), wide, 0.8, size=20)
    s.bar((96, 70, Z0 - 2), (60, 97, Z0 - 2), 4, 0.9, size=20).box(62, 95, Z0 - 2.4, 40, 7, 0.9, size=20)
    s.box(-5, -95, Z0 - 41, 15, 9, 1, size=20)                          # the gantry on its rails
    for x in (-11, 1):
        s.box(x, -95, Z0 - 36, 1, 1, 9, size=8)
    for z, q in ((Z0 - 150, -96), (Z0 + 62, -96), (Z0 + 118, 62)):      # galleries
        s.box(-96, q * 0.3, z, 5, 90, 0.9, size=20)
    s.box(-107, -40, Z0 - 45, 12, 16, 9, size=20, bevel=0.4)            # the hall of the lift
    return s


def model_metal():
    """Tins, wire and a bent rod."""
    s = Round()
    z = 13.0
    k = 0
    while z < TOP - 14:                                                 # the pillar: tins on tins
        tall = (22, 22, 15, 22, 28)[k % 5]
        if z + tall > TOP - 2:
            break
        q = 12.4 + (0.3 if k % 2 else 0)
        s.lathe(0, 0, z, [(q, 0), (q + 0.8, 0.5), (q, 1.3), (q, tall * 0.36), (q + 0.35, tall * 0.4), (q, tall * 0.44), (q, tall * 0.62), (q + 0.35, tall * 0.66), (q, tall * 0.7), (q, tall - 1.3), (q + 0.8, tall - 0.5), (q, tall)],
                sides=22, smooth=False, size=ALWAYS)
        z += tall
        k += 1
    s.lathe(0, 0, Z0 - 40.8, [(12, 0), (19.5, 0), (19.5, 0.8), (12, 0.8)], sides=26, size=ALWAYS)          # the walk around it, a lid
    s.lathe(0, 0, Z0 + 14, [(12, 0), (15.5, 0), (15.5, 0.7), (12, 0.7)], sides=22, size=ALWAYS)
    with s.at(*RING, pitch=90):                                         # the ring, on wires
        n = 32
        s.path([(23 * math.cos(math.tau * i / n), 23 * math.sin(math.tau * i / n), 0) for i in range(n + 1)], 2.2, 8, size=ALWAYS, closed=False)
        s.path([(27.5 * math.cos(math.tau * i / n), 27.5 * math.sin(math.tau * i / n), 1) for i in range(n + 1)], 0.7, 6, size=ALWAYS, closed=False)
        for i in range(12):
            a = math.tau * i / 12
            s.bar((22 * math.cos(a), 22 * math.sin(a), 0), (28 * math.cos(a), 28 * math.sin(a), 1), 0.8, 0.8, size=6)
    for y, z in ((-POST, TOP - 6), (POST, TOP - 6), (POST, 92), (-POST, 92)):
        a = math.atan2(z - RING[2], y - RING[1])
        s.path([(RING[0], RING[1] + 28 * math.cos(a), RING[2] + 28 * math.sin(a)), (POST + 2, y, z)], 0.22, 4, size=6)
    s.lathe(*TANK, Z0 - 14, [(12.6, 0), (13.3, 0.6), (12.6, 1.4), (12.6, 10), (13, 10.6), (12.6, 11.2), (12.6, 27), (13.3, 27.8), (12.4, 28.4), (6, 33), (0, 34)], sides=20, size=ALWAYS)
    for y in (-91.5, -98.5):                                            # rails of the gantry, on wires
        s.path([(-103, y, Z0 - 31), (103, y, Z0 - 31)], 0.55, 6, size=ALWAYS)
        for x in (-70, -25, 25, 70):
            s.path([(x, y, Z0 - 31), (x, -104, TOP - 6)], 0.16, 4, size=6)
    s.path([(-5, -95, Z0 - 31), (-5, -95, Z0 - 96), (-6.4, -95, Z0 - 100), (-5, -95, Z0 - 103), (-3, -95, Z0 - 100)], 0.3, 5, size=6)
    r = random.Random(6)
    for p, q, sag in (((-98, -60, 95), (0, -12, 118), 26), ((-98, -20, 126), (4, 12, 92), 34), ((-30, 98, 120), (6, 12, 66), 24), ((60, 98, 70), (12, 4, 30), 20), ((-98, 70, -40), (-10, 9, -86), 26), ((40, 98, -60), (10, 8, -120), 30)):
        line = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, Z0 + p[2] + (q[2] - p[2]) * t - 4 * sag * t * (1 - t)) for t in (i / 10 for i in range(11))]
        s.path(line, 0.38, 5, size=ALWAYS)
        s.path([(x + r.uniform(1, 2), y + 1.6, z - 1.5) for x, y, z in line], 0.22, 4, size=6)
    for y, tall in ((3.6, 1.8), (6.0, 1.15)):                           # two of bent wire in front of the first door, one of them small
        s.path([(-95.6, y - 0.18 * tall, Z0), (-95.6, y, Z0 + 0.5 * tall), (-95.6, y + 0.18 * tall, Z0)], 0.09, 4, size=4)
        s.path([(-95.6, y, Z0 + 0.5 * tall), (-95.6, y, Z0 + 0.86 * tall)], 0.12, 4, size=4)
        s.box(-95.6, y, Z0 + 0.92 * tall, 0.34, 0.34, 0.34, size=4)
    s.path([(-95.6, 3.8, Z0 + 1.15), (-95.6, 4.8, Z0 + 0.75), (-95.6, 5.9, Z0 + 0.8)], 0.07, 4, size=4)
    return s


def model_thread():
    """The way somebody has planned: along the ledges, around the pillar, over to the lift, and down to where the model ends."""
    s = Round()
    points = [(-103, 5, Z0 + 0.6)]
    for name in ('ledge', 'bridge', 'down', 'pillar', 'crane'):
        points += [(x, y, z + 0.5) for x, y, z in map(spot, WAYS[name])]
    s.path(points, 0.75, 6, size=ALWAYS)
    s.path([(-101, -40, Z0 - 45.5), (-112.5, -40, Z0 - 47), (-113.5, -40.5, Z0 - 60), (-113, -41, 60), (-113, -42, 7), (-118, -49, 1.2), (-132, -60, 0.8), (-140, -78, 0.8), (-131, -92, 0.8), (-140, -104, 5)], 0.75, 6, size=ALWAYS)
    s.lathe(-141, -109, 0, [(3.4, 1), (4.6, 2.2), (4.8, 5), (4.6, 7.8), (3.4, 9)], sides=14, size=ALWAYS)            # and what is left of it
    for name in WAYS:                                                   # pins
        for q in WAYS[name][::2]:
            x, y, z = spot(q)
            s.path([(x, y, z - 1), (x, y, z + 3.4)], 0.13, 4, size=4).box(x, y, z + 3.8, 1.0, 1.0, 1.0, yaw=20, size=6, bevel=0.3)
    return s


def model_warm():
    s = Round()
    s.box(-99.6, 5, Z0 + 3.0, 1.4, 4.4, 6.0, size=ALWAYS)               # the first door, twice its size, or nobody would find it
    for x, y, z in ((-12.9, 0, -20), (-9, -9.4, -30), (9, 9.4, -26), (2, 98.6, 2), (-60, 98.6, 5), (-98.6, -40, -38), (30, 98.6, -10)):
        s.box(x, y, Z0 + z, 0.9, 0.9, 1.6, yaw=45, size=ALWAYS)
    return s


def model_cold():
    return Round().tube(*RING, 0.9, 1.4, 10, pitch=90, size=ALWAYS, closed=True)


def ladder():
    s = Round(grain=True)
    for x, foot in ((0, 62), (-14, -62)):
        for y in (-1, 1):
            s.bar((foot, y * 27, 0), (x, y * 18, 190), 7, 3, size=ALWAYS)
        for z in ((34, 66, 98, 130, 162) if foot > 0 else (60, 150)):
            t = z / 190
            s.box(foot + (x - foot) * t, 0, z, 9 if foot > 0 else 4, 2 * (27 - 9 * t) - 1, 2.6, size=10)
    s.box(-7, 0, 191, 26, 44, 3, size=ALWAYS, bevel=0.4)
    return s


# --- Drawings ------------------------------------------------------------------------------------------------------

SHEETS = {'ring': (-86, 24, 58, 62, -3.0), 'pillar': (-22, 6, 44, 92, 2.0), 'down': (40, 26, 62, 60, 1.5), 'door': (98, 34, 36, 48, -4.0), 'cage': (96, -28, 34, 58, 3.0), 'wheel': (30, -36, 56, 44, -2.0), 'small': (-84, -38, 40, 32, 5.0)}


def drawings(lines):
    """Paper, and what is on it. `lines`: only the strokes."""
    s = Round()

    def stroke(p, q, wide=0.55):
        s.box(0.55, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0.12, math.dist(p, q) + 0.2, wide, roll=-math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), size=6)

    def circle(radius, y=0.0, z=0.0, n=24, squash=1.0, wide=0.55, first=0, last=360):
        a = [math.radians(first + (last - first) * i / n) for i in range(n + 1)]
        for b, c in zip(a, a[1:]):
            stroke((y + radius * math.cos(b), z + radius * squash * math.sin(b)), (y + radius * math.cos(c), z + radius * squash * math.sin(c)), wide)

    def frame(w, h, y=0.0, z=0.0, wide=0.55):
        c = [(y - w, z - h), (y + w, z - h), (y + w, z + h), (y - w, z + h)]
        for p, q in zip(c, c[1:] + c[:1]):
            stroke(p, q, wide)

    for name, (y, z, wide, tall, turn) in SHEETS.items():
        with s.at(0.4 + 0.1 * list(SHEETS).index(name), y, z, roll=turn):
            if not lines:
                s.box(0, 0, 0, 0.3, wide, tall, size=ALWAYS)
                continue
            if name == 'ring':
                circle(21), circle(17), circle(24.5, wide=0.3)
                for i in range(12):
                    a = math.tau * i / 12
                    stroke((17 * math.cos(a), 17 * math.sin(a)), (24.5 * math.cos(a), 24.5 * math.sin(a)), 0.35)
                stroke((-28, -28), (28, -28)), stroke((-2, -28), (-2, -25), 1.0)
            elif name == 'pillar':
                stroke((-7, -43), (-7, 43)), stroke((7, -43), (7, 43))
                for k in range(9):
                    circle(9, 0, -34 + 8.4 * k, 10, 0.3, 0.45, 180, 360)
                circle(15, 0, 3, 20, 0.28, 0.7), stroke((-15, 3), (-20, 3), 0.7), stroke((15, 3), (20, 8), 0.7)
            elif name == 'down':                                        # the look down into the shaft
                for k in range(5):
                    q = 26 * 0.62 ** k
                    frame(q, q, wide=0.6 - 0.07 * k)
                for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                    stroke((26 * a, 26 * b), (4 * a, 4 * b), 0.4)
                circle(1.6, n=8, wide=1.2)
            elif name == 'door':
                frame(7, 11, 0, -6, 0.7), circle(16, 0, -5, 16, wide=0.4, first=20, last=160)
                for i in range(7):
                    a = math.radians(30 + 20 * i)
                    stroke((11 * math.cos(a), -3 + 13 * math.sin(a)), (15 * math.cos(a), -3 + 20 * math.sin(a)), 0.4)
            elif name == 'cage':                                        # a cage on a rope, and the drum it hangs from
                circle(6, -6, 20, 14, wide=0.8), stroke((0, 20), (0, -10), 0.5), frame(6, 8, 0, -18, 0.7)
                stroke((-6, -26), (0, -10), 0.4), stroke((6, -26), (0, -10), 0.4)
            elif name == 'wheel':
                circle(15), circle(12, wide=0.35), circle(3, n=10)
                for i in range(8):
                    a = math.tau * i / 8
                    stroke((3 * math.cos(a), 3 * math.sin(a)), (12 * math.cos(a), 12 * math.sin(a)), 0.4), stroke((15 * math.cos(a), 15 * math.sin(a)), (17.5 * math.cos(a), 17.5 * math.sin(a)), 1.6)
            else:                                                       # two at a door, somebody small has drawn it
                frame(5, 9, 10, -3, 0.9)
                for y0, tall2 in ((-10, 13), (-1, 8)):
                    stroke((y0, -12 + 0.45 * tall2), (y0, -12 + 0.85 * tall2), 0.9), stroke((y0, -12 + 0.45 * tall2), (y0 - 2, -12), 0.9), stroke((y0, -12 + 0.45 * tall2), (y0 + 2, -12), 0.9)
                    circle(1.7, y0, -12 + tall2, 8, wide=0.8)
                stroke((-10, -4), (-1, -7), 0.7)
    return s


# --- Build ---------------------------------------------------------------------------------------------------------

metal, wood, enamel, paper, black = (existing(f'M_{name}') for name in ('Metal', 'Wood', 'Enamel', 'Paper', 'Cable'))
thread = material('M_Cell_Thread', (0.60, 0.020, 0.014), 0.8)
chalk = material('M_Cell_Chalk', (0.78, 0.76, 0.70), 0.95)


def add(name, shape, mat, **more):
    meshes[name] = static_mesh(name, shape, mat, **{'lod_scale': 1.0, **more})


def add_flat(name, shape, mat, **more):
    """Without coarser levels, and not part of the distance map that darkens edges."""
    add(name, shape, mat, lods=False, **more)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(meshes[name], 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(meshes[name], 0, settings)
    lib.save_loaded_asset(meshes[name])


add('SM_Cell_Stove', stove(), metal, collision=Round().box(0, 0, 42, 62, 60, 84), thin=2.0)
add_flat('SM_Cell_Stove_Glow', stove_glow(), embers_material('M_Cell_Embers'))
add('SM_Cell_Shelf', shelf(), wood, collision=Round().box(16, 0, 86, 30, 168, 172), thin=2.0)
add('SM_Cell_Tins', tins(), enamel)
add('SM_Cell_Boards', boards(), wood, collision=Round().box(0, 0, 4, 256, 166, 7.8))
add_flat('SM_Cell_Days', days(), chalk)
add_flat('SM_Cell_Days_Last', days(True), chalk)
add('SM_Cell_Model', model_wood(), wood, collision=Round().box(0, 0, TOP / 2, 222, 222, TOP), thin=1.0)
add('SM_Cell_Model_Metal', model_metal(), metal, thin=0.3)
add('SM_Cell_Model_Thread', model_thread(), thread, thin=0.5)
add_flat('SM_Cell_Model_Warm', model_warm(), existing('M_Light_Warm'))
add_flat('SM_Cell_Model_Cold', model_cold(), existing('M_Light'))
add('SM_Cell_Ladder', ladder(), wood, collision=Round().box(0, 0, 95, 90, 50, 190), thin=2.0)
add_flat('SM_Cell_Drawings', drawings(False), paper)
add_flat('SM_Cell_Drawings_Lines', drawings(True), black)


# --- The lamp that goes out, and the ones in the shaft -------------------------------------------------------------

def dimmed_material(name, instances):
    """M_Light_Warm that gets darker, and redder first. `instances`: the amount is custom data of the instance, otherwise of the primitive."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True)
    amount = (node(unreal.MaterialExpressionPerInstanceCustomData, -1100, 0, data_index=0, const_default_value=1.0) if instances else
              node(unreal.MaterialExpressionScalarParameter, -1100, 0, parameter_name='Amount', default_value=1.0, use_custom_primitive_data=True, primitive_data_index=0))
    look = custom(node, 'return float3(13.0, 7.4, 3.2) * pow(max(Amount, 0.0001), float3(1.25, 1.7, 2.2)) + 0.0015;', KINDS.CMOT_FLOAT3, Amount=passed(node, amount, 0))
    mel.connect_material_property(node(unreal.MaterialExpressionConstant3Vector, -300, 200, constant=unreal.LinearColor(0.02, 0.018, 0.015, 1)), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(node(unreal.MaterialExpressionConstant, -300, 300, r=0.5), '', unreal.MaterialProperty.MP_ROUGHNESS)
    return finished(name, mat, look)


def cord():
    s = Round()
    s.tube(0, 0, 35, 0.45, 62, 6, size=ALWAYS)
    profile = [(0.0, -4.2)] + [(2.1 * math.sin(math.radians(a)) + 0.25, -4.2 * math.cos(math.radians(a))) for a in range(20, 161, 20)] + [(0.0, 4.2)]
    s.lathe(0, 0, 0, profile, 14, smooth=True)
    return s


def lamp_glass():
    """As in build_kit_round.py."""
    s = Round()
    with s.at(pitch=-90):
        s.lathe(0, 0, 0, [(12.5, 3.5)] + [(12.5 * math.cos(math.radians(a)), 5.5 + 8.6 * math.sin(math.radians(a))) for a in range(0, 91, 10)], 28, smooth=True)
    return s


GLOW = (0.150, 0.089, 0.042)            # as in build_kit_shaft2.py
add_flat('SM_Cell_Cord', cord(), material('M_Cell_Cord', (0.46, 0.36, 0.24), 0.85, highlight=(1.0, 0.45, 0.12)), collision=Round().box(0, 0, 8, 9, 9, 34))         # larger than it looks, a hand finds it
add_flat('SM_Cell_Lamp_Glass', lamp_glass(), dimmed_material('M_Cell_Lamp_Glass', False))
add_flat('SM_Cell_Chalk', Round().tube(0.8, 0, 0, 0.8, 9, 9, size=ALWAYS), material('M_Cell_Chalk_Piece', (0.80, 0.78, 0.72), 0.9, highlight=(1.0, 0.45, 0.12)), collision=Round().box(3, 0, 0, 6, 12, 17))
add_flat('SM_Cell_Stroke', Round().sheet(2, 2, lambda u, v: (0.0, 1.15 * (u - 0.5), v - 0.5), size=ALWAYS, up=(1.0, 0.0, 0.0)), chalk)
add('SM_Shaft_Last', Shape().box(11, 0, 0, 22, 1090, 60, size=60).box(9, 0, -62, 16, 1000, 12, size=12), dimmed_material('M_Shaft_Last', True), lods=False)
add('SM_Shaft_Last_Glow', Shape().sheet(4, 4, lambda u, v: (0, (u - 0.5) * 3400, -1900 + 3000 * v)), kit_lib.wall_light_material('M_Shaft_Last_Glow', GLOW, dims=True), lods=False)

view = view_material('M_Cell_Slit_View', SLIT, AIR=(0.0030, 0.0042, 0.0056), GLOW=(0.026, 0.037, 0.050), LAMP=(2.6, 1.65, 0.85))
add_flat('SM_Cell_Slit_View', Round().sheet(2, 2, lambda u, v: (0.0, 220.0 * (u - 0.5), 170.0 * (v - 0.5)), size=ALWAYS, up=(1.0, 0.0, 0.0)), view)
RESULT = report(meshes)
