"""Which surfaces lie in one plane where Tools/check_views.sh found z-fighting? Changes nothing. About a minute: Tools/run_scripts.sh check_coplanar -Fighters=Z2 [-Most=12]
Reads Saved/ViewChecks/<label>_<part>_fighters.csv, takes the worst parts, and looks at all triangles within SIZE around them: two that face the same way, overlap and are less than CLOSE apart
are the pair that flickers."""
import collections
import csv
import glob
import itertools
import math
import re
import time

import unreal

SIZE = 130.0            # cm around the point
CLOSE = 1.2             # cm between the planes
LARGE = 30000           # triangles: backdrops and far things, they would take minutes
line = unreal.SystemLibrary.get_command_line()
label = (re.search(r'-Fighters=(\w+)', line) or [0, 'Z2'])[1]
most = int((re.search(r'-Most=(\d+)', line) or [0, 12])[1])
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Stratum/Maps/L_Strata')
rows = [r for f in glob.glob(f'{unreal.Paths.project_saved_dir()}ViewChecks/{label}_*_fighters.csv') for r in csv.DictReader(open(f, encoding='utf-8')) if r['mesh'] != '-']
rows.sort(key=lambda r: -int(r['cells']))
points = []
for r in rows:
    p = tuple(float(r[k]) for k in 'xyz')
    if all(math.dist(p, q[0]) > 600 for q in points):
        points.append((p, r))
    if len(points) == most:
        break

triangles = {}


def shape(mesh):
    """Every triangle: corners in the space of the mesh."""
    name = mesh.get_path_name()
    if name not in triangles:
        d, out = mesh.get_static_mesh_description(0), []
        if d:
            corners = {}
            for i in range(d.get_triangle_count()):
                ids = list(d.get_triangle_vertices(unreal.TriangleID(i)))[-3:]        # UE 5.9 puts three broken ones before them
                for v in ids:
                    if v.id_value not in corners:
                        q = d.get_vertex_position(v)
                        corners[v.id_value] = (q.x, q.y, q.z)
                out.append(tuple(corners[v.id_value] for v in ids))
        triangles[name] = out
    return triangles[name]


left_out = set()
start = time.time()
near = [[] for _ in points]                         # (label, mesh, number, corners in the world)
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh or 'Haze' in a.get_actor_label() or not c.is_visible():
            continue
        middle, half, _ = unreal.SystemLibrary.get_component_bounds(c)
        # Without a picture instances have no bounds yet
        here = [k for k, (p, _) in enumerate(points) if isinstance(c, unreal.InstancedStaticMeshComponent) or all(abs(p[n] - getattr(middle, e)) < getattr(half, e) + SIZE for n, e in enumerate('xyz'))]
        if not here:
            continue
        box = mesh.get_bounding_box()
        reach = math.sqrt(sum(max(abs(getattr(box.min, e)), abs(getattr(box.max, e))) ** 2 for e in 'xyz'))
        many = isinstance(c, unreal.InstancedStaticMeshComponent)
        for i in range(c.get_instance_count() if many else 1):
            t = c.get_instance_transform(i, True) if many else c.get_world_transform()
            at, s = t.translation, max(abs(t.scale3d.x), abs(t.scale3d.y), abs(t.scale3d.z))
            for k in here:
                p = points[k][0]
                if math.dist((at.x, at.y, at.z), p) > reach * s + SIZE:
                    continue
                if mesh.get_num_triangles(0) > LARGE:
                    left_out.add(mesh.get_name())
                    continue
                o, *axes = [t.transform_location(unreal.Vector(*v)) for v in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))]
                o = (o.x, o.y, o.z)
                m = [(v.x - o[0], v.y - o[1], v.z - o[2]) for v in axes]
                flip = t.scale3d.x * t.scale3d.y * t.scale3d.z < 0
                for corners in shape(mesh):
                    q = [tuple(o[e] + v[0] * m[0][e] + v[1] * m[1][e] + v[2] * m[2][e] for e in range(3)) for v in corners]
                    if all(min(v[e] for v in q) < p[e] + SIZE and max(v[e] for v in q) > p[e] - SIZE for e in range(3)):
                        near[k].append((a.get_actor_label(), mesh.get_name(), i, q[::-1] if flip else q))

unreal.log(f'REBUILD collected {[len(n) for n in near]} triangles in {time.time() - start:.0f} s, left out {sorted(left_out)}')


def plane(q):
    u, v = [q[1][k] - q[0][k] for k in range(3)], [q[2][k] - q[0][k] for k in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    long = math.sqrt(sum(e * e for e in n))
    return (tuple(e / long for e in n), sum(n[k] * q[0][k] for k in range(3)) / long, long / 2) if long > 1e-6 else None



def overlap(a, b):
    """How deep two triangles of one plane lie in each other, in cm. 0 or less: not at all."""
    least = 1e9
    for tri in (a, b):
        for i in range(3):
            (x0, y0), (x1, y1) = tri[i], tri[(i + 1) % 3]
            n = math.hypot(x1 - x0, y1 - y0)
            if n < 1e-6:
                return 0.0
            u, v = (y1 - y0) / n, (x0 - x1) / n
            p, q = [u * x + v * y for x, y in a], [u * x + v * y for x, y in b]
            least = min(least, max(p) - min(q), max(q) - min(p))
    return least


found = {}
for (p, r), tris in zip(points, near):
    count = collections.Counter(q[:3] for q in tris)
    many = {q for q, n in count.items() if n > 2500}         # dust and drops: thousands of small things in one place
    tris = [q for q in tris if q[:3] not in many]
    unreal.log(f'REBUILD {len(tris)} triangles without {sorted(many)}, after {time.time() - start:.0f} s')
    flat = [(a, m, i, q, *pl) for a, m, i, q in tris if (pl := plane(q)) and pl[2] > 40 and abs(sum(pl[0][k] * p[k] for k in range(3)) - pl[1]) < 90]          # planes close to the point. It lies on the collision, a recess is deeper
    groups, pairs = {}, {}
    for one in flat:
        groups.setdefault(tuple(round(e, 2) for e in one[4]), []).append(one)
    for one, two in ((g[x], two) for g in groups.values() if not g.sort(key=lambda t: t[5]) for x in range(len(g)) for two in itertools.takewhile(lambda t: t[5] - g[x][5] <= CLOSE, itertools.islice(g, x + 1, None))):
        axes = [k for k in range(3) if k != max(range(3), key=lambda k: abs(one[4][k]))]
        deep = overlap([[v[k] for k in axes] for v in one[3]], [[v[k] for k in axes] for v in two[3]])
        if deep > 1.5:
            same = ' (the same one)' if one[:3] == two[:3] else ''
            key = f'{one[1]} + {two[1]}{same}, facing {tuple(round(e, 1) for e in one[4])}'
            e = pairs.setdefault(key, [0, 0.0, None])
            e[0] += 1
            if deep > e[1]:
                e[1], e[2] = deep, f'{two[5] - one[5]:.2f} cm apart, {deep:.0f} cm wide at {tuple(round(v) for v in one[3][0])}'
    found[f"{r['mesh']} {r['cells']} cells at {tuple(round(v) for v in p)}, {r['time']} s, {len(tris)} triangles"] = [f'{k}: {v[2]}' for k, v in sorted(pairs.items(), key=lambda e: -e[1][1])[:4]]
RESULT = found
