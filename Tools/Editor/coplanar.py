"""Finds surfaces that would flicker (z-fighting): faces of two boxes that lie in one plane, look the same way and overlap.

Boxes may be turned by any angle. `separate` moves the smaller face of a plain block back by some millimeters, which nobody can see,
and returns what it could not fix. Plain Python, so it can be tried without the engine.
"""
import math

PLANE = 0.25        # cm. Faces closer than this count as one plane
AREA = 3.0          # cm2. Smaller overlaps don't matter
STEPS = (0.6, 0.9, 1.3, 1.7, 2.2, 2.7)


def axes(yaw, pitch):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return (cp * cy, cp * sy, sp), (-sy, cy, 0.0), (-sp * cy, -sp * sy, cp)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class Box:
    """`low` and `high` are the corners in the box's own directions, relative to `origin`."""

    def __init__(self, origin, yaw, pitch, low, high, fixed, name, source=None):
        self.origin, self.low, self.high, self.fixed, self.name, self.source = origin, list(low), list(high), fixed, name, source
        self.axes = axes(yaw, pitch)
        self.straight = abs(pitch) < 1e-6 and abs(yaw / 90 - round(yaw / 90)) < 1e-6
        self.bounds()

    def bounds(self):
        center = [self.origin[k] + sum(self.axes[i][k] * (self.low[i] + self.high[i]) / 2 for i in range(3)) for k in range(3)]
        half = [sum(abs(self.axes[i][k]) * (self.high[i] - self.low[i]) / 2 for i in range(3)) for k in range(3)]
        self.min = [center[k] - half[k] - PLANE for k in range(3)]
        self.max = [center[k] + half[k] + PLANE for k in range(3)]

    def face(self, axis, sign):
        """Normal, distance of the plane from the world origin, and the four corners."""
        n = tuple(sign * v for v in self.axes[axis])
        at = self.high[axis] if sign > 0 else self.low[axis]
        u, v = (axis + 1) % 3, (axis + 2) % 3
        corners = []
        for a, b in ((self.low[u], self.low[v]), (self.high[u], self.low[v]), (self.high[u], self.high[v]), (self.low[u], self.high[v])):
            corners.append(tuple(self.origin[k] + self.axes[axis][k] * at + self.axes[u][k] * a + self.axes[v][k] * b for k in range(3)))
        return n, dot(n, corners[0]), corners

    def face_area(self, axis):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        return (self.high[u] - self.low[u]) * (self.high[v] - self.low[v])


def overlap(a, b, normal):
    """Area shared by two convex polygons in one plane."""
    helper = (0, 0, 1) if abs(normal[2]) < 0.9 else (1, 0, 0)
    e1 = (normal[1] * helper[2] - normal[2] * helper[1], normal[2] * helper[0] - normal[0] * helper[2], normal[0] * helper[1] - normal[1] * helper[0])
    size = math.sqrt(dot(e1, e1))
    e1 = tuple(v / size for v in e1)
    e2 = (normal[1] * e1[2] - normal[2] * e1[1], normal[2] * e1[0] - normal[0] * e1[2], normal[0] * e1[1] - normal[1] * e1[0])

    def flat(points):
        out = [(dot(p, e1), dot(p, e2)) for p in points]
        area = sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1] for i in range(len(out)))
        return out if area > 0 else out[::-1]

    poly, clip = flat(a), flat(b)
    for i in range(len(clip)):
        (x0, y0), (x1, y1) = clip[i], clip[(i + 1) % len(clip)]
        side = [(x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) for x, y in poly]
        out = []
        for j in range(len(poly)):
            k = (j + 1) % len(poly)
            if side[j] >= 0:
                out.append(poly[j])
            if (side[j] > 0) != (side[k] > 0) and side[j] != side[k]:
                t = side[j] / (side[j] - side[k])
                out.append((poly[j][0] + (poly[k][0] - poly[j][0]) * t, poly[j][1] + (poly[k][1] - poly[j][1]) * t))
        poly = out
        if len(poly) < 3:
            return 0.0
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2


def pairs(boxes, moved=None):
    """Boxes whose bounds touch. With `moved`, only pairs with one of those."""
    order = sorted(range(len(boxes)), key=lambda i: boxes[i].min[0])
    active = []
    for i in order:
        b = boxes[i]
        active = [j for j in active if boxes[j].max[0] >= b.min[0]]
        for j in active:
            a = boxes[j]
            if a.fixed and b.fixed or moved is not None and i not in moved and j not in moved:
                continue
            if a.min[1] <= b.max[1] and b.min[1] <= a.max[1] and a.min[2] <= b.max[2] and b.min[2] <= a.max[2]:
                yield j, i
        active.append(i)


def conflicts(boxes, moved=None):
    for i, j in pairs(boxes, moved):
        a, b = boxes[i], boxes[j]
        for axis_a in range(3):
            for axis_b in range(3):
                d = dot(a.axes[axis_a], b.axes[axis_b])
                if abs(d) < 0.99999:
                    continue
                for sign in (1, -1):
                    na, da, ca = a.face(axis_a, sign)
                    nb, db, cb = b.face(axis_b, sign if d > 0 else -sign)
                    if abs(da - db) < PLANE:
                        area = overlap(ca, cb, na)
                        if area > AREA:
                            yield i, axis_a, sign, j, axis_b, sign if d > 0 else -sign, area


def separate(boxes):
    """Returns (number of faces moved, list of remaining conflicts as text)."""
    count, moved = 0, None
    for step in STEPS:
        changed = {}
        for i, axis_a, sign_a, j, axis_b, sign_b, area in list(conflicts(boxes, moved)):
            if (i, axis_a, sign_a) in changed or (j, axis_b, sign_b) in changed:
                continue
            options = [(boxes[k].face_area(axis), k, axis, sign) for k, axis, sign in ((i, axis_a, sign_a), (j, axis_b, sign_b)) if not boxes[k].fixed]
            _, k, axis, sign = min(options)
            changed[(k, axis, sign)] = step
        if not changed:
            return count, []
        for (k, axis, sign), by in changed.items():
            box = boxes[k]
            by = min(by, (box.high[axis] - box.low[axis]) * 0.2)
            if sign > 0:
                box.high[axis] -= by
            else:
                box.low[axis] += by
            box.bounds()
        count += len(changed)
        moved = {k for k, _, _ in changed}
    rest = [f'{boxes[i].name} / {boxes[j].name}: {area:.0f} cm2 at {[round(v) for v in boxes[i].face(axis, sign)[2][0]]}'
            for i, axis, sign, j, _, _, area in conflicts(boxes)]
    return count, rest


if __name__ == '__main__':
    def test(*rest):
        return Box(*rest)
    boxes = [test((0, 0, 0), 0, 0, (0, 0, -10), (100, 100, 0), False, 'a'), test((50, 50, 0), 30, 0, (0, 0, -20), (100, 100, 0), False, 'turned'),
             test((0, 0, 0), 90, 0, (0, -100, -5), (100, 0, 0), False, 'yaw 90'), test((500, 0, 0), 0, 0, (0, 0, -10), (100, 100, 0), False, 'far away')]
    print('conflicts before:', len(list(conflicts(boxes))))
    print('after:', separate(boxes), 'conflicts left:', len(list(conflicts(boxes))))
