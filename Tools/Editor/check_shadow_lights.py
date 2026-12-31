"""Where the way comes near more lights with shadows than the renderer has channels for. Changes nothing. The editor has to be closed.

    Tools/run_scripts.sh check_shadow_lights        -> Saved/Lamps/shadow_lights.txt, coordinates of the world

The forward renderer has four channels for the shadows of all lights that reach the same place, walls don't count. A light that finds no free one shines without a shadow, through walls too.
1. Way: steps of 5 m along the route. How many lights with shadows reach into the cone of the player's own lamp, in the worst of 26 directions. From four on the lamp may be without a shadow
   there. That it never goes dark is the work of UStratumLampLink.
2. Lights: which of them overlap with four or more others, so that one may lose its shadow, whether the player has a lamp or not.
3. Lights with shadows that move: they keep their channel as well, and can go dark in the shadow of a light they are carried to.
Everything counts as lit, also what needs power or only shines from some zones (marked with *), so this is the worst case.
"""
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.append(HERE)
import strata
importlib.reload(strata)

CHANNELS = 4
REACH, HALF = 4000.0, 36.0          # of the lamp, see StratumCharacterBase.cpp
STEP, EYE = 500.0, 120.0
ROOT = os.path.join(HERE, '..', '..')


def cone_ball(at, way, reach, half):
    """The ball the renderer puts around a cone of light (FMath::ComputeBoundingSphereForCone)"""
    a = math.radians(half)
    if a > math.pi / 4:
        return [p + d * reach * math.cos(a) for p, d in zip(at, way)], reach * math.sin(a)
    k = reach / (2 * math.cos(a))
    return [p + d * k for p, d in zip(at, way)], k


def reaches(light, ball):
    """Like FLocalLightSceneProxy::AffectsBounds and FSpotLightSceneProxy::AffectsBounds"""
    (at, way, reach, half), (middle, r) = light, ball
    d = [m - p for m, p in zip(middle, at)]
    if sum(v * v for v in d) > (reach + r) ** 2:
        return False
    if way is None:
        return True
    s, c = math.sin(math.radians(half)), math.cos(math.radians(half))
    u = [v + r / s * w for v, w in zip(d, way)]
    e, q = sum(a * b for a, b in zip(way, u)), sum(v * v for v in u)
    if not (e > 0 and e * e >= q * c * c):
        return False
    e, q = -sum(a * b for a, b in zip(way, d)), sum(v * v for v in d)
    return q <= r * r if e > 0 and e * e >= q * s * s else True


def ball_of(light):
    at, way, reach, half = light
    return (at, reach) if way is None else cone_ball(at, way, reach, half)


unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{strata.MAP}')
lights, moving = {}, []
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    label = a.get_actor_label()
    some = '*' if any(str(t).startswith('Light_') for t in a.tags) else ''
    for c in a.get_components_by_class(unreal.LocalLightComponent):
        if not (c.get_editor_property('cast_shadows') and c.get_editor_property('cast_dynamic_shadows')):
            continue
        at, spot = c.get_world_location(), isinstance(c, unreal.SpotLightComponent)
        way = c.get_forward_vector() if spot else None
        name = f'{label}{some}' if f'{label}{some}' not in lights else f'{label}{some}.{c.get_name()}'
        lights[name] = ((at.x, at.y, at.z), (way.x, way.y, way.z) if spot else None, c.get_editor_property('attenuation_radius'), max(c.get_editor_property('outer_cone_angle'), 1.0) if spot else 0.0)
        if a.get_attach_parent_actor():
            moving.append(f'{name} on {a.get_attach_parent_actor().get_actor_label()}')
    if isinstance(a, unreal.StratumTrail):
        for lamp in a.get_editor_property('lamps'):
            if lamp.get_editor_property('shadows') and lamp.get_editor_property('intensity') > 0:
                at = a.get_actor_transform().transform_location(lamp.get_editor_property('light'))
                lights[f'{label}.{lamp.get_editor_property("name")}{some}'] = ((at.x, at.y, at.z), None, lamp.get_editor_property('radius'), 0.0)

WAYS = [[v / math.sqrt(x * x + y * y + z * z) for v in (x, y, z)] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z]
place, last, spots = '', None, []
with open(os.path.join(ROOT, 'Tools', 'strata_route.txt'), encoding='utf-8') as f:
    for line in f:
        w = line.split()
        if line.startswith('# place'):
            place = w[2]
        elif w and w[0] in ('part', 'walk', 'sprint', 'jump', 'drop') and len(w) > 3:
            q = [float(v) for v in (w[4:7] if w[0] in ('jump', 'drop') and len(w) > 5 else w[1:4])]
            if len(q) < 3:
                continue
            far = math.dist(q, last) if last and w[0] != 'part' else 0.0
            n = max(1, math.ceil(far / STEP)) if far < 20000 else 1
            spots += [(place, [b + (e - b) * i / n for b, e in zip(last or q, q)] if n > 1 else q) for i in range(1, n + 1)]
            last = q

way = {}
for place, (x, y, z) in spots:
    near = {n: l for n, l in lights.items() if math.dist(l[0], (x, y, z)) < l[2] + 2 * REACH}
    worst = max(([n for n, l in near.items() if reaches(l, cone_ball((x, y, z + EYE), d, REACH, HALF))] for d in WAYS), key=len)
    row = way.setdefault(place, dict(steps=0, most=0, crowded=[]))
    row['steps'] += 1
    row['most'] = max(row['most'], len(worst))
    if len(worst) >= CHANNELS:
        row['crowded'].append((round(x), round(y), round(z), len(worst), sorted(worst)))
crowds = {}
for n, l in lights.items():
    others = sorted(m for m, k in lights.items() if m != n and reaches(k, ball_of(l)))
    if len(others) >= CHANNELS:
        crowds[n] = others
rows = [f'{len(lights)} lights with shadows, {len(spots)} steps of the way', '', '1. Way: place, steps, most lights in the cone of the own lamp, steps with four or more']
for p, r in way.items():
    rows.append(f'{p:10s} {r["steps"]:5d} {r["most"]:3d} {len(r["crowded"]):5d}')
    seen = set()
    for x, y, z, n, names in r['crowded']:
        if tuple(names) not in seen:
            seen.add(tuple(names))
            rows.append(f'      {n} at {x} {y} {z}: {", ".join(names)}')
rows += ['', '2. Lights that overlap with four or more others'] + [f'{n}: {len(o)}: {", ".join(o)}' for n, o in crowds.items()]
rows += ['', '3. Lights with shadows that hang on something'] + moving
rows += ['', 'All of them: place, direction, reach, half cone'] + [f'{n}: {[round(v) for v in l[0]]} {[round(v, 2) for v in l[1]] if l[1] else "-"} {l[2]:.0f} {l[3]:.0f}' for n, l in sorted(lights.items())]
out = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Lamps')
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, 'shadow_lights.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(rows) + '\n')
RESULT = {'lights with shadows': len(lights), 'most in the own lamp': {p: r['most'] for p, r in way.items()}, 'steps with four or more': {p: len(r['crowded']) for p, r in way.items() if r['crowded']},
          'lights that overlap with four or more': list(crowds), 'moving': moving}
