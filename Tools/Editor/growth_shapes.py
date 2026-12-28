"""Outlines of the grown layers SM_Layer_*. Used to build the meshes and to find the old wall panels that they hide completely."""
import math
import random

CELL = 400
LAYERS = {'SM_Layer_A': (501, 11, 2), 'SM_Layer_B': (502, 11, 3), 'SM_Layer_C': (507, 11, 2), 'SM_Layer_D': (511, 11, 3)}      # name: (seed, cells, holes)

# How far each of them reaches: x, y, z. place_shaft.py decides by these boxes what fits where, so they stay, however the shape changes
REACH = {'SM_Layer_A': (-69.5, 768.5, -2562.7, 2525.0, -1081.8, 4347.4), 'SM_Layer_B': (-69.8, 481.9, -3015.8, 2924.6, -1029.3, 4414.6),
         'SM_Layer_C': (-65.2, 743.2, -2379.6, 2608.3, -1122.0, 5226.0), 'SM_Layer_D': (-68.2, 479.9, -3017.3, 2606.0, -74.8, 5115.7)}


def covered(r, cells=11, holes=2):
    """The cells of a layer that are filled. `r` goes on being used by the mesh."""
    half = (cells - 1) / 2
    # What is there: a blob with an uneven outline, minus the holes
    bumps = [(r.uniform(0, math.tau), r.randint(2, 6), r.uniform(0.08, 0.22)) for _ in range(5)]
    gaps = [(r.uniform(-0.5, 0.5) * cells * 0.6, r.uniform(-0.5, 0.5) * cells * 0.6, r.uniform(0.9, 1.7), r.uniform(0.9, 2.2)) for _ in range(holes)]
    there = set()
    for i in range(cells):
        for j in range(cells):
            u, v = i - half, j - half
            angle = math.atan2(v, u)
            reach = half * (0.92 + sum(a * math.sin(n * angle + p) for p, n, a in bumps))
            # Closer to a square than to a circle, or the patches look like islands
            size = (abs(u) ** 3.2 + abs(v) ** 3.2) ** (1 / 3.2)
            if size <= reach and not any(abs(u - gu) < gw and abs(v - gv) < gh for gu, gv, gw, gh in gaps):
                there.add((i, j))
    return there


def cells_of(name):
    seed, cells, holes = LAYERS[name]
    return covered(random.Random(seed), cells, holes), cells


class Cover:
    """Parts of a wall plane that layers hide. Works with what add() in build_demo.py stores: position, axes and scale of each layer."""

    def __init__(self):
        self.layers = []
        self.known = {name: cells_of(name) for name in LAYERS}

    def add(self, name, origin, forward, right, up, scale):
        self.layers.append((*self.known[name], origin, forward, right, up, scale))

    def hides(self, corner, along, size=1040, step=95):
        """Whether a square on the wall is covered completely. `corner`: its lowest point, `along`: direction of its lower edge."""
        n = math.ceil(size / step)
        near = [a for a in self.layers if math.dist(a[2], corner) < 5000 * a[6] + 1500]
        for i in range(n + 1):
            for k in range(n + 1):
                p = [corner[q] + along[q] * size * i / n + (size * k / n if q == 2 else 0) for q in range(3)]
                for there, cells, origin, forward, right, up, s in near:
                    d = [p[q] - origin[q] for q in range(3)]
                    if abs(sum(a * b for a, b in zip(d, forward))) > 300:
                        continue
                    y, z = (sum(a * b for a, b in zip(d, axis)) / s for axis in (right, up))
                    if (math.floor(y / CELL + cells / 2), math.floor(z / CELL)) in there:
                        break
                else:
                    return False
        return True
