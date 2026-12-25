"""Do two surfaces of a mesh lie in one plane, in any of its versions for the distance? They flicker. Changes nothing. Tools/run_scripts.sh check_lods [-Meshes=SM_Wall_In_60_Water_D+SM_Loft_Shutter]
Without -Meshes: all of the kits, only what is shown up close, written to Saved/lods_all.txt, the largest first.
Between two meshes of the map: check_coplanar.py."""
import collections
import math
import re
import time

import unreal

CLOSE = 0.25                                # cm between the planes. Further apart they only flicker from far away
asked = re.search(r'-Meshes=([\w+]+)', unreal.SystemLibrary.get_command_line())
everything = not asked
names = asked[1].split('+') if asked else sorted(str(a.asset_name) for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/Stratum/Greybox') if str(a.asset_class_path.asset_name) == 'StaticMesh')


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
            if least <= 1.0:
                return least
    return least


RESULT, worst = {}, []
for name in names:
    mesh = unreal.load_asset(f'/Game/Stratum/Greybox/{name}')
    for lod in range(1 if everything else mesh.get_num_lods()):
        d = mesh.get_static_mesh_description(lod)
        if not d:
            continue
        if d.get_triangle_count() > 9000:                    # minutes in Python
            RESULT[f'{name} LOD {lod}'] = f'{d.get_triangle_count()} triangles, too many'
            continue
        start = time.time()
        spot, groups, pairs = {}, collections.defaultdict(list), []
        for i in range(d.get_triangle_count()):
            q = []
            for v in list(d.get_triangle_vertices(unreal.TriangleID(i)))[-3:]:        # UE 5.9 puts three broken ones before them
                if v.id_value not in spot:
                    p = d.get_vertex_position(v)
                    spot[v.id_value] = (p.x, p.y, p.z)
                q.append(spot[v.id_value])
            pl = plane(q)
            if pl and pl[2] > 20:
                groups[tuple(round(e, 2) + 0.0 for e in pl[0])].append((pl[1], q))
        for n, g in groups.items():
            axes = [k for k in range(3) if k != max(range(3), key=lambda k: abs(n[k]))]
            flat = sorted((min(v[axes[0]] for v in q), max(v[axes[0]] for v in q), min(v[axes[1]] for v in q), max(v[axes[1]] for v in q), far, q) for far, q in g)
            for x, (a0, a1, b0, b1, far, q) in enumerate(flat):
                for k in range(x + 1, len(flat)):
                    c0, c1, d0, d1, other, w = flat[k]
                    if c0 > a1 - 1:
                        break
                    if abs(other - far) > CLOSE or d0 > b1 - 1 or d1 < b0 + 1:
                        continue
                    deep = overlap([[v[k] for k in axes] for v in q], [[v[k] for k in axes] for v in w])
                    if deep > 1.5:
                        pairs.append((round(deep, 1), n, round(other - far, 2), tuple(round(v) for v in q[0]), tuple(round(v) for v in w[0])))
        if not everything:
            unreal.log(f'REBUILD {name} LOD {lod}: {d.get_triangle_count()} triangles, {time.time() - start:.0f} s, {len(pairs)} pairs')
        if pairs:
            pairs.sort(reverse=True)
            RESULT[f'{name} LOD {lod}'] = (len(pairs), pairs[:3])
            worst.append((pairs[0][0], len(pairs), name, pairs[:3]))
if everything:
    worst.sort(key=lambda e: -e[0])
    with open(f'{unreal.Paths.project_saved_dir()}lods_all.txt', 'w', encoding='utf-8') as f:
        f.writelines(f'{e}\n' for e in worst)
    RESULT = {'meshes': len(names), 'with two surfaces in one plane': len(worst)}
