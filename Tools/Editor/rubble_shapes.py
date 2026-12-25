"""Shapes of broken concrete, for build_kit_things.py and build_kit_shaft3.py. Plain Python, units are cm.

What makes it concrete and not rock: every piece was a part of a slab, so it has two flat faces and a rough edge between them. All faces are flat, nothing is round.
"""
import math

from kit_lib import cross, dot, sub, unit


def turned(point, yaw, pitch, roll):
    x, y, z = point
    for a, (i, j) in ((roll, (1, 2)), (pitch, (0, 2)), (yaw, (0, 1))):
        c, s, q = math.cos(math.radians(a)), math.sin(math.radians(a)), [x, y, z]
        q[i], q[j] = c * q[i] - s * q[j], s * q[i] + c * q[j]
        x, y, z = q
    return x, y, z


def outline(r, wide, long, corners, rough=0.25):
    """Corners of a broken plate, once around. Between two of them the edge is broken once more."""
    first = r.uniform(0, 360)
    points = []
    for i in range(corners):
        a = math.radians(first + 360 / corners * (i + r.uniform(-0.28, 0.28)))
        k = 1 - rough * r.random()
        points.append((wide / 2 * k * math.cos(a), long / 2 * k * math.sin(a)))
    edge = []
    for a, b in zip(points, points[1:] + points[:1]):
        t, k = r.uniform(0.3, 0.7), r.uniform(0.86, 1.03)
        edge += [a, ((a[0] + (b[0] - a[0]) * t) * k, (a[1] + (b[1] - a[1]) * t) * k)]
    return edge


def plate(r, edge, high, rough=0.16):
    """Triangles, each with three points: two flat faces and a rough edge that sticks out somewhere in between."""
    n = len(edge)
    top = [(x * (1 - rough * r.random()), y * (1 - rough * r.random()), high / 2) for x, y in edge]
    low = [(x * (1 - rough * r.random()), y * (1 - rough * r.random()), -high / 2) for x, y in edge]
    middle = [(x * r.uniform(0.97, 1.05), y * r.uniform(0.97, 1.05), high * r.uniform(-0.28, 0.28)) for x, y in edge]
    found = []
    for ring, z in ((top, high / 2), (low, -high / 2)):
        found += [(ring[i], ring[(i + 1) % n], (0.0, 0.0, z)) for i in range(n)]
    for a, b in ((low, middle), (middle, top)):
        for i in range(n):
            j = (i + 1) % n
            found += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    return found


def crumb(r, size):
    """A small piece: a box with every corner somewhere else."""
    p = {(i, j, k): tuple(size * (v - 0.5 + r.uniform(-0.2, 0.2)) * s for v, s in zip((i, j, k), (1.0, 0.8, 0.6))) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    found = []
    for axis in range(3):
        for side in (0, 1):
            q = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                at = [0, 0, 0]
                at[axis], at[(axis + 1) % 3], at[(axis + 2) % 3] = side, u, v
                q.append(p[tuple(at)])
            found += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return found


def laid(triangles, x, y, yaw=0.0, pitch=0.0, roll=0.0, z=None, sunk=0.8):
    """Turns a piece and puts it down: its lowest point lies `sunk` below the floor. `z`: the height of its middle instead, for a piece that leans on others."""
    made = [[turned(p, yaw, pitch, roll) for p in t] for t in triangles]
    up = z if z is not None else -min(p[2] for t in made for p in t) - sunk
    return [[(p[0] + x, p[1] + y, p[2] + up) for p in t] for t in made]


def faces(out, triangles):
    """Adds triangles to Faces of round_lib.py, each with its own flat normal, away from the middle of the piece."""
    points = [p for t in triangles for p in t]
    middle = tuple(sum(p[k] for p in points) / len(points) for k in range(3))
    for t in triangles:
        n = unit(cross(sub(t[1], t[0]), sub(t[2], t[0])))
        if dot(n, sub(tuple(sum(p[k] for p in t) / 3 for k in range(3)), middle)) < 0:
            n = tuple(-v for v in n)
        out.add(list(t), [n] * 3, [(0, 1, 2)])


def mound(shape, r, reach, high, sides=16, rings=4):
    """The dust and grit below the pieces: a very flat hill that ends just under the floor."""
    points = [(0.0, 0.0, high)]
    for i in range(1, rings + 1):
        t = i / rings
        for k in range(sides):
            a, away = math.tau * (k + r.uniform(-0.2, 0.2)) / sides, reach * t * (r.uniform(0.82, 1.08) if i > 1 else 1.0)
            points.append((away * math.cos(a), away * math.sin(a), high * (1 - t * t) * r.uniform(0.7, 1.15) if i < rings else -0.7))
    triangles = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
    for i in range(1, rings):
        a, b = 1 + (i - 1) * sides, 1 + i * sides
        for k in range(sides):
            n = (k + 1) % sides
            triangles += [(a + k, b + k, b + n), (a + k, b + n, a + n)]
    normals = [unit((x / reach * high / reach * 2, y / reach * high / reach * 2, 1.0)) for x, y, _ in points]
    return shape.part(5000.0, lambda out, error: out.add(points, normals, triangles))


def torn(r, wide, long, step=26.0, deep=11.0, bite=30.0):
    """A plate that kept something of its straight sides: once around a rectangle, every point a bit further in, and one corner is gone."""
    points, gone = [], r.randrange(4)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        n = max(2, round((wide if a[1] == b[1] else long) / step))
        for k in range(n):
            t = (k + r.uniform(-0.25, 0.25) * (k > 0)) / n
            inside = r.uniform(0, deep) + (bite * r.uniform(0.7, 1.2) if (i == gone and t < 0.3) or ((i + 1) % 4 == gone and t > 0.7) else 0.0)
            x, y = ((a[j] + (b[j] - a[j]) * t) for j in (0, 1))
            points.append((x * (wide / 2 - inside), y * (long / 2 - inside)))
    return points


def heap(shape, r, reach, large, small, thick=(9.0, 13.0), high=0.0):
    """Spread flat over a circle of `reach`. `large`: sizes of the plates, the biggest first. The first ones lie on the floor, every third one on top of them at an angle.
    `small`: how many crumbs lie between and around them. `high`: how high the middle of the heap is without the pieces that one sees.
    `shape`: a Round, every piece becomes a part of it and disappears at its own distance."""
    def add(triangles, size):
        shape.part(size, lambda out, error, t=triangles: faces(out, t))

    def ground(away):
        return high * max(0.0, 1 - (away / reach) ** 2)

    for i, size in enumerate(large):
        t = ((i + 0.6) / len(large)) ** 0.62
        a, away = 137.5 * i + r.uniform(-25, 25), reach * t * r.uniform(0.86, 1.06)
        deep, on_top = min(r.uniform(*thick), size * 0.55), i % 3 == 1
        if on_top:
            away *= 0.62
        piece = plate(r, outline(r, size, size * r.uniform(0.62, 1.0), r.choice((3, 4, 4, 5)), 0.3), deep)
        lean = r.uniform(24, 46) if on_top else r.uniform(-15, 15)
        made = laid(piece, away * math.cos(math.radians(a)), away * math.sin(math.radians(a)), r.uniform(0, 360), lean, r.uniform(-14, 14), sunk=1.5)
        up = ground(away) + (thick[0] * 0.55 if on_top else 0.0)
        add([[(x, y, z + up) for x, y, z in q] for q in made], deep)
    for i in range(small):
        a, away = r.uniform(0, 360), reach * math.sqrt(r.uniform(0.04, 1.5))
        size = r.uniform(0.25, 0.85) * thick[0] * (1.2 - 0.4 * away / reach)
        made = laid(crumb(r, size), away * math.cos(math.radians(a)), away * math.sin(math.radians(a)), r.uniform(0, 360), r.uniform(-25, 25), r.uniform(-25, 25), sunk=0.4)
        add([[(x, y, z + ground(away) * 0.9) for x, y, z in q] for q in made], size * 0.6)
    return shape
