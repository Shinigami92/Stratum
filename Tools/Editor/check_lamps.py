"""Which lamps are blocked where they stand, and which views get dark once every lamp throws a shadow (the version with ray tracing). Changes nothing. The editor has to be closed.

    Tools/run_scripts.sh check_lamps -Place=weights+wheel        without -Place: every place     -> Saved/Lamps/<place>.txt, coordinates of the world
    Tools/run_scripts.sh check_lamps -Search=Wheel_Below_Near:400+Dawn_Hall:100     better places for these lamps, up to two steps of this many cm away     -> Saved/Lamps/search.txt
                                                                 With `:05_ScreensWake,04_Hall` behind it only these views count

1. Lamps: rays all around each lamp. How much of its light gets farther than 1 m and 3 m, and what stops the rest.
2. Views of the route: rays through the picture, and from each point to every lamp in reach. How bright the view is without and with shadows, which lamps lose the most and what is in
   their way. Doors, lifts and machines stand where they are in the editor, and lamps that need power count as lit. Light that bounces is not in it.
"""
import importlib
import math
import os
import re
import sys
import time

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

THROUGH = ('Steam', 'Dust', 'Sparks', 'Drops', 'Far_', 'Haze', 'Backdrop', 'Sphere', 'Splash', 'Wind', 'Mark_', 'Water_', 'SM_Lamp', 'Lamp_Case', 'LightStrip', 'Glow', 'Glass')     # meshes that throw no shadow
ELSEWHERE = ('Clip_', 'Past_', 'Horizon_', 'Ahead_', 'Far_', 'Line_B_Land_')         # not solid, or only shown while one looks out of a certain window. In the editor it is always there
EYE = 165.0
ACROSS, DOWN = 22, 12           # rays through a picture
WIDE = math.tan(math.radians(45))
AROUND = 160                    # rays around a lamp

line = unreal.SystemLibrary.get_command_line()
wanted = re.search(r'-Place=(\S+)', line)
wanted = wanted.group(1).split('+') if wanted else list(strata.PLACES)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
out = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Lamps')
os.makedirs(out, exist_ok=True)


def place_of(a):
    return next((str(t)[2:] for t in a.tags if str(t).startswith('P_')), '')


def xyz(v):
    return v.x, v.y, v.z


# --- Lamps, and everything else solid --------------------------------------------

lamps = []


def add_lamp(a, at, c, candela, reach, shadows, cone=None):
    if candela > 0 and reach > 0:
        lamps.append(dict(label=a.get_actor_label(), place=place_of(a), at=at, candela=candela, reach=reach, shadows=shadows, cone=cone, actor=a))


meshes = set()
for a in actors:
    label = a.get_actor_label()
    if isinstance(a, unreal.StratumLightRow):
        n = len(a.get_editor_property('lamps'))
        share = a.get_editor_property('every_lamp_with_rays')
        most = n if share else a.get_editor_property('max_lights')
        for k in range(min(n, most)):                   # spread evenly, as in StratumLightRow.cpp
            t = a.get_editor_property('lamps')[int((k + 0.5) * n / min(n, most))]
            add_lamp(a, xyz(a.get_actor_transform().transform_location(t.translation)), None, a.get_editor_property('light_intensity') * (share or 1), a.get_editor_property('light_radius'), False)
    elif isinstance(a, unreal.Light):
        for c in a.get_components_by_class(unreal.LocalLightComponent):
            if not c.get_editor_property('visible'):
                continue
            cone = None
            if isinstance(c, unreal.SpotLightComponent):
                cone = xyz(c.get_forward_vector()), math.cos(math.radians(min(c.get_editor_property('outer_cone_angle'), 89)))
            power, unit = c.get_editor_property('intensity'), str(c.get_editor_property('intensity_units'))
            power *= 1 if 'CANDELAS' in unit else 1 / (4 * math.pi) if 'LUMENS' in unit else 16 / 10000
            add_lamp(a, xyz(c.get_world_location()), c, power, c.get_editor_property('attenuation_radius'), c.get_editor_property('cast_shadows'), cone)
    if not hasattr(a, 'get_components_by_class') or isinstance(a, unreal.CameraActor):
        continue
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh:
            continue
        if label.startswith(ELSEWHERE) or 'Haze' in label or any(n in mesh.get_name() for n in THROUGH) or not c.get_editor_property('cast_shadow') or not c.get_editor_property('visible'):
            c.set_collision_profile_name('NoCollision')
            continue
        meshes.add(mesh)
        a.set_actor_enable_collision(True)
        c.set_collision_profile_name('NoCollision')         # instances keep the collision they were made with
        c.set_collision_profile_name('BlockAll')
for m in meshes:                # they have no collision until they are compiled, asking for their size waits for it
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_number_verts(m, 0)

rays = 0


def trace(a, b):
    global rays
    rays += 1
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple() if hit else None          # [3] distance, [4] location, [7] normal, [9] actor, [10] component


def name(hit):
    mesh = getattr(hit[10], 'static_mesh', None) if hit[10] else None
    return f"{hit[9].get_actor_label() if hit[9] else '?'}/{mesh.get_name() if mesh else '?'}"


def most(counted, n=2):
    return ', '.join(f'{k} {v:.0%}' for k, v in sorted(counted.items(), key=lambda t: -t[1])[:n])


# --- 1. Every lamp ----------------------------------------------------------------

golden = math.pi * (3 - math.sqrt(5))
BALL = [(math.cos(golden * i) * math.sqrt(1 - z * z), math.sin(golden * i) * math.sqrt(1 - z * z), z) for i in range(AROUND) for z in [1 - (2 * i + 1) / AROUND]]


def around(l):
    ways = [d for d in BALL if not l['cone'] or sum(p * q for p, q in zip(d, l['cone'][0])) >= l['cone'][1]]
    ways = ways or [l['cone'][0]]
    near, mid, stops = 0, 0, {}
    for d in ways:
        hit = trace(l['at'], [l['at'][k] + d[k] * 300 for k in range(3)])
        far = hit[3] if hit else 300
        near += far >= 100
        mid += far >= 300
        if far < 100:
            stops[name(hit)] = stops.get(name(hit), 0) + 1 / len(ways)
    return near / len(ways), mid / len(ways), stops


# --- 2. The views of the route ------------------------------------------------------

def views():
    """place, name, eye, yaw, pitch. Where somebody rides, the picture is taken on the way, so there is none here."""
    place, at, found = '', None, []
    for text in open(os.path.join(HERE, '..', 'strata_route.txt'), encoding='utf-8'):
        w = text.split()
        if not w:
            continue
        if w[:2] == ['#', 'place']:
            place = w[2]
        elif w[0] in ('part', 'place', 'walk', 'sprint') and len(w) >= 3:
            at = float(w[1]), float(w[2]), float(w[3]) if len(w) > 3 else at[2]
        elif w[0] in ('jump', 'drop'):
            at = tuple(float(v) for v in w[3:6])
        elif w[0] == 'climb':
            at = float(w[1]), float(w[2]), float(w[4])
        elif w[0] in ('ride', 'train', 'carrier'):
            at = at[0], at[1], None             # on something that moves, until the next step with a height
        elif w[0] == 'shot' and at and at[2] is not None:
            found.append((place, w[1], (at[0], at[1], at[2] + EYE), float(w[2]), float(w[3])))
    return found


def light(l, at, normal):
    d = [l['at'][k] - at[k] for k in range(3)]
    far = math.sqrt(sum(v * v for v in d))
    if far >= l['reach'] or far < 1:
        return 0
    d = [v / far for v in d]
    cos = sum(p * q for p, q in zip(d, normal))
    if cos <= 0 or l['cone'] and -sum(p * q for p, q in zip(d, l['cone'][0])) < l['cone'][1]:
        return 0
    return l['candela'] * cos * (1 - (far / l['reach']) ** 4) ** 2 / max(far / 100, 0.3) ** 2


def points(eye, yaw, pitch):
    """What is in a picture: places a little in front of the surfaces, and where these look."""
    a, b = math.radians(yaw), math.radians(pitch)
    f = math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)
    r = -math.sin(a), math.cos(a), 0
    u = -math.cos(a) * math.sin(b), -math.sin(a) * math.sin(b), math.cos(b)
    for i in range(ACROSS):
        for j in range(DOWN):
            x, y = WIDE * (2 * (i + 0.5) / ACROSS - 1), WIDE * 9 / 16 * (1 - 2 * (j + 0.5) / DOWN)
            hit = trace(eye, [eye[k] + (f[k] + x * r[k] + y * u[k]) * 12000 for k in range(3)])
            if not hit or hit[3] < 5:
                continue
            at, n = xyz(hit[4]), xyz(hit[7])
            yield [at[k] + n[k] * 2 for k in range(3)], n


def look(eye, yaw, pitch):
    before = after = 0
    lost = {}
    for at, n in points(eye, yaw, pitch):
        for k, l in enumerate(lamps):
            e = light(l, at, n)
            if e < 0.002:
                continue
            e = min(e, 6.0)                       # a spot right beside a lamp must not count for the whole picture
            block = trace(l['at'], at)
            if block:
                if not l['shadows']:
                    before += e
                    gone = lost.setdefault(k, [0, 0, {}])
                    gone[0] += e
                    gone[1] += e * block[3]
                    gone[2][name(block)] = gone[2].get(name(block), 0) + e
            else:
                before += e
                after += e
    return before, after, lost


def search(l, step, only):
    """Light in every view of its place from places around it. The direction of a spot stays."""
    seen = {}
    for place, title, eye, yaw, pitch in views():
        if place == l['place'] and (not only or title in only):
            lit = [q for q in points(eye, yaw, pitch) if light(l, *q) > 0.002]
            if lit:
                seen[title] = lit
    found = []
    for dx, dy, dz in ((x * step, y * step, z * step) for x in range(-2, 3) for y in range(-2, 3) for z in range(-2, 3)):
        there = {**l, 'at': [l['at'][0] + dx, l['at'][1] + dy, l['at'][2] + dz]}
        if (dx or dy or dz) and trace(l['at'], there['at']):
            continue                                # behind something
        sums = {t: sum(e for at, n in lit for e in [min(light(there, at, n), 6.0)] if e > 0.002 and not trace(there['at'], at)) for t, lit in seen.items()}
        # Three views with twice the light are worth more than one with six times as much
        found.append((sum(math.sqrt(v) for v in sums.values()), (dx, dy, dz), sums))
    now = next(f for f in found if f[1] == (0, 0, 0))
    text = [f"# {l['label']} at {l['at'][0]:.0f} {l['at'][1]:.0f} {l['at'][2]:.0f}, offsets in the world, light per view"]
    for score, off, sums in [now] + sorted(found, key=lambda f: -f[0])[:6]:
        text.append(f"{score:6.1f}  {off[0]:+} {off[1]:+} {off[2]:+}   " + ', '.join(f'{t[:16]} {v:.0f}' for t, v in sorted(sums.items(), key=lambda t: -t[1])[:9]))
    return text


start = time.time()
result = {}
tries = re.search(r'-Search=(\S+)', line)
if tries:
    wanted, text = [], []
    for one in tries.group(1).split('+'):
        label, step, only = (one + '::').split(':')[:3]
        for l in [l for l in lamps if l['label'] == label][:1]:
            text += search(l, float(step or 100), [v for v in only.split(',') if v])
    with open(os.path.join(out, 'search.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(text) + '\n')
for p in wanted:
    text = [f'# {p}: lamps (light that gets farther than 1 m, 3 m)']
    rows = []
    for l in lamps:
        if l['place'] == p:
            near, mid, stops = around(l)
            rows.append((near, f"{near:4.0%} {mid:4.0%} {l['label']:34} at {l['at'][0]:.0f} {l['at'][1]:.0f} {l['at'][2]:.0f}  {l['candela']:.1f} cd, {l['reach'] / 100:.0f} m{', shadows' if l['shadows'] else ''}  | {most(stops, 3)}"))
    text += [r for _, r in sorted(rows, key=lambda t: t[0])]
    text.append('\n# views: light without and with shadows of every lamp')
    seen = []
    for place, title, eye, yaw, pitch in views():
        if place != p:
            continue
        before, after, lost = look(eye, yaw, pitch)
        part = [f'{after / before if before else 1:4.0%} {title}  {before:.0f} -> {after:.0f}   eye {eye[0]:.0f} {eye[1]:.0f} {eye[2]:.0f} yaw {yaw:.0f} pitch {pitch:.0f}']
        for k, (e, way, by) in sorted(lost.items(), key=lambda t: -t[1][0])[:5]:
            if e > before * 0.04:
                l = lamps[k]
                part.append(f"        -{e / before:.0%} {l['label']} ({l['place']}) at {l['at'][0]:.0f} {l['at'][1]:.0f} {l['at'][2]:.0f}, blocked after {way / e / 100:.1f} m by {most({n: v / e for n, v in by.items()})}")
        seen.append((after / before if before else 1, part))
    for _, part in sorted(seen, key=lambda t: t[0]):
        text += part
    with open(os.path.join(out, f'{p}.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(text) + '\n')
    result[p] = f'{len(rows)} lamps, {sum(n < 0.5 for n, _ in rows)} blocked within 1 m, {len(seen)} views, {sum(s < 0.6 for s, _ in seen)} lose more than 40 %'
RESULT = {**result, 'lamps': len(lamps), 'rays': rays, 'seconds': round(time.time() - start)}
