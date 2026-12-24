"""Keeps decoration away from the player: the way through the demo, the rides, and the views that must stay open.

The way comes from the waypoints of the route test (ROUTE in build_demo.py), so it is always up to date. Units are cm.
Plain Python, so it can be tried without the engine.
"""
import math


def _steps(a, b, step):
    n = max(1, math.ceil(math.dist(a, b) / step))
    return [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(n + 1)]


class KeepOut:
    def __init__(self, route, rides=(), sights=(), step=150):
        """`route`: lines of the route test. `rides`: (from, to). `sights`: (name, from, to, radius), views that have to stay open."""
        self.points = []
        at = None
        for line in route:
            command, *values = line.split()
            if command not in ('walk', 'jump', 'climb', 'place', 'part'):
                continue
            v = [float(n) for n in values]
            if command == 'jump':
                x0, y0, x1, y1, z = v
                start = at[2] if at else z
                stops = [(x0, y0, start), (x1, y1, z)]
            elif command == 'climb':
                stops = [(v[0], v[1], v[2]), (v[0], v[1], v[3])]
            else:
                stops = [(v[0], v[1], v[2] if len(v) > 2 else at[2])]
            for stop in stops:
                self.points += [stop] if at is None or command in ('place', 'part') else _steps(at, stop, step)
                at = stop
        for a, b in rides:
            self.points += _steps(a, b, step)
        self.sights = [(name, _steps(a, b, step * 2), radius) for name, a, b, radius in sights]

    def distance(self, low, high):
        """Free space in cm between a box, given by two corners, and the player's way (feet to head)."""
        best = 1e12
        for x, y, z in self.points:
            dx, dy = max(low[0] - x, 0, x - high[0]), max(low[1] - y, 0, y - high[1])
            dz = max(low[2] - (z + 200), 0, z - high[2])
            best = min(best, dx * dx + dy * dy + dz * dz)
        return math.sqrt(best)

    def hides(self, low, high):
        """Name of a view that the box would cover, or None."""
        for name, points, radius in self.sights:
            for x, y, z in points:
                dx, dy, dz = max(low[0] - x, 0, x - high[0]), max(low[1] - y, 0, y - high[1]), max(low[2] - z, 0, z - high[2])
                if dx * dx + dy * dy + dz * dz < radius * radius:
                    return name
        return None

    def free(self, low, high, space=600.0, views=True):
        """True if the box keeps `space` cm away from the player and covers no view."""
        return self.distance(low, high) >= space and not (views and self.hides(low, high))

    def free_path(self, points, radius, space=600.0, views=True, step=200):
        """The same for a tube along a list of points."""
        for a, b in zip(points, points[1:]):
            for x, y, z in _steps(a, b, step):
                if not self.free((x - radius, y - radius, z - radius), (x + radius, y + radius, z + radius), space, views):
                    return False
        return True


def turned_box(x, y, z, yaw, low, high, pitch=0.0, roll=0.0):
    """Corners in the world of a box that belongs to a turned object at x/y/z."""
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    ax = (cp * cy, cp * sy, sp)
    ay = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    az = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    corners = [tuple(o + ax[k] * a + ay[k] * b + az[k] * c for k, o in enumerate((x, y, z)))
               for a in (low[0], high[0]) for b in (low[1], high[1]) for c in (low[2], high[2])]
    return tuple(min(c[k] for c in corners) for k in range(3)), tuple(max(c[k] for c in corners) for k in range(3))


if __name__ == '__main__':
    import pathlib
    lines = [line for line in (pathlib.Path(__file__).parents[1] / 'demo_route.txt').read_text().splitlines() if line and line[0] != '#']
    keep = KeepOut(lines, rides=[((9650, -7500, -4500), (9650, -7500, 10500))], sights=[('gate', (-9750, 500, 315), (9700, 3500, 12000), 900)])
    print(len(keep.points), 'points,', keep.distance((-100, -100, 5000), (100, 100, 5200)), keep.hides((-100, 1000, 4000), (100, 3000, 8000)))
