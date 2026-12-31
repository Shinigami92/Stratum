"""How far is it from the last light sphere to every fall zone of L_Strata? Changes nothing. In the editor: Tools/run_scripts.sh check_returns (about a minute), afterwards the same numbers with
plain Python: python Tools/Editor/check_returns.py. A fall leads back to the last sphere the player visited, unless its zone keeps a place of its own (place_lib.py, fall_zone).
Meters are those of Tools/strata_route.txt: on foot, from the last sphere on the way before the place of the zone. "ride": something moves the player in between, or a control is used there."""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILE = ROOT / 'Saved/RouteTests/fall_zones.json'
RIDES = ('ride', 'arrive', 'carrier', 'train', 'turn', 'gone', 'wait')
NEAR = 1200.0           # so far from the way a zone may put somebody


def export():
    import unreal
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Stratum/Maps/L_Strata')
    zones, spheres = {}, {}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        at = a.get_actor_location()
        if isinstance(a, unreal.StratumFallZone):
            back, e = a.get_editor_property('return_location'), a.get_editor_property('extent')
            zones[a.get_actor_label()] = {'place': next((str(t)[2:] for t in a.tags if str(t).startswith('P_')), ''), 'back': [back.x, back.y, back.z], 'at': [at.x, at.y, at.z],
                                          'extent': [e.x, e.y, e.z], 'later': len(a.get_editor_property('later_views'))}
        elif isinstance(a, unreal.StratumLightSphere):
            spheres[a.get_actor_label()] = [at.x, at.y, at.z]
    FILE.write_text(json.dumps({'zones': zones, 'spheres': spheres}, indent=1), encoding='utf-8')


def way():
    """Every point of the way: place, meters on foot since its beginning, last sphere, meters at that sphere, and what was ridden or used since then."""
    points, length, last, sphere, start, since = [], 0.0, None, None, 0.0, []
    for line in (ROOT / 'Tools/strata_route.txt').read_text(encoding='utf-8').splitlines():
        w = line.split()
        if not w or w[0].startswith('#'):
            continue
        if w[0] == 'expect':
            sphere, start, since = w[1], length, []
        elif w[0] in ('part', 'place', 'walk', 'sprint', 'jump', 'drop') and len(w) > 3:
            p = tuple(map(float, w[3:6] if w[0] in ('jump', 'drop') else w[1:4]))
            step = math.dist(last, p) if last else 0.0
            if step > 2000.0:
                since.append('far')
            length += min(step, 2000.0) / 100
            last = p
            points.append((p, length, sphere, start, tuple(since)))
        elif w[0] == 'climb':
            since.append('climb')
        elif w[0] in RIDES or w[0] in ('use', 'crank', 'pull'):
            since.append(w[0] + ':' + (w[1] if len(w) > 1 else ''))
    return points


def table():
    data, points = json.loads(FILE.read_text(encoding='utf-8')), way()
    rows = []
    for name, zone in data['zones'].items():
        near = sorted(points, key=lambda q: math.dist(q[0], zone['back']) + 3 * abs(q[0][2] - zone['back'][2]))[:1]
        (p, length, sphere, start, since), = near
        away = math.dist(p, zone['back'])
        rides = [s for s in since if s.split(':')[0] in RIDES or s == 'far']
        rows.append((zone['place'], name, sphere or '-', round(length - start + away / 100), round(away / 100, 1), rides, [s for s in since if s not in rides and s != 'climb'], zone))
    return sorted(rows, key=lambda r: (r[0], r[3]))


try:
    import unreal
except ImportError:
    unreal = None
if unreal:
    export()
    RESULT = {'zones': len(table())}
elif __name__ == '__main__':
    for place, name, sphere, meters, away, rides, used, zone in table():
        print(f'{place:9} {name:26} {sphere:16} {meters:4} m  {away:5} off  rides {" ".join(rides) or "-"}   used {" ".join(used) or "-"}')
