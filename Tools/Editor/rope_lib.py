"""Ropes that run: along which way they lie, their meshes, and what sets them in motion (AStratumFollower). Used by build_kit_fine.py, which makes the meshes, and by the places.
Units are cm. The upper part also runs outside of the editor: `python Tools/Editor/rope_lib.py` prints the points of all ropes.

A rope is one tube that follows its way: off its drum, around its wheels, through its openings. The tube stands still. Its material M_Rope_Run draws the strands, the grease and the
marks of paint at the place that the steel has reached by now, in the direction in which the points of the way follow each other.

  SM_Rope_Winch_*   the rope of the long lift, in cm of the map: 0 from the drum to the first wheel, 1 up the wall of the hall, 2 across the shaft, 3 down in front of the lobby,
                    4 below the ceiling of the lobby, 5 into the shaft of the lift and up through its ceiling
  SM_Crane_Drum_Rope  a full drum that stands still
  SM_Rope_Rise_0, 1 one rope of the drums of `rise`: 13 turns on the first or the second of them, up, over a wheel and through the wall. Around the X axis of the drum, 0 is where it leaves
  SM_Rope_Ring_A, B from the drum of `ring` down to its bridge, those that lie on it further out and further in. In the same way
  SM_Rope_Loft      hangs in SM_Loft_Wheel of `crane`, SM_Rope_Weights runs over the pulley of `weights`, both in cm of their place
"""
import math

THICK = 20.0                                        # radius of the rope of the winch
GROOVE = 100.0                                      # radius of SM_Rope_Wheel at the bottom of its groove
PERIOD = 440.0                                      # the pattern comes back after so many radii of the rope, see StratumFollower.cpp


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def add(a, b, k=1.0):
    return tuple(p + q * k for p, q in zip(a, b))


def unit(a):
    long = math.sqrt(dot(a, a))
    return tuple(v / long for v in a)


def turned(v, axis, angle):
    c, s = math.cos(angle), math.sin(angle)
    side, up = cross(axis, v), dot(axis, v) * (1 - c)
    return tuple(v[i] * c + side[i] * s + axis[i] * up for i in range(3))


class Way:
    """Points of a rope with their direction. cut() ends one mesh and begins the next at the same point, so the strands go on over the joint."""

    def __init__(self, start, along, radius):
        self.radius, self.gone = radius, 0.0
        t = unit(along)
        side = unit(cross(t, (0.0, 0.0, 1.0) if abs(t[2]) < 0.9 else (1.0, 0.0, 0.0)))
        self.parts = [[(tuple(start), t, side, 0.0, True)]]          # place, direction, where the seam of the tube is, cm from the start, whether every LOD needs it

    @property
    def end(self):
        return self.parts[-1][-1]

    def put(self, p, t, far=True):
        old = self.end
        self.gone += math.dist(old[0], p)
        side = add(old[2], t, -dot(old[2], t))       # turned as little as possible
        self.parts[-1].append((tuple(p), t, unit(side), self.gone, far))
        return self

    def line(self, p):
        return self.put(p, unit(add(p, self.end[0], -1)))

    def around(self, middle, angle, step=9.0):
        """An arc around a wheel, in the direction in which the rope goes."""
        p, t = self.end[:2]
        arm = add(p, middle, -1)
        axis = unit(cross(arm, t))
        n = max(2, 2 * math.ceil(angle / step / 2))
        for i in range(1, n + 1):
            a = math.radians(angle) * i / n
            self.put(add(middle, turned(arm, axis, a)), turned(t, axis, a), i % 2 == 0)
        return self

    def cut(self):
        self.parts.append([self.end])
        return self


def winch():
    """From the drum to the shaft of the lift. Returns the way and where its wheels are: (middle, yaw, scale, radius of the rope on it, which way it turns)."""
    r = THICK
    reach = GROOVE + r
    # The drum turns around X, its upper side comes towards the lift. The rope leaves it there and passes the first wheel below
    drum, on = (5000.0, -11650.0, -3900.0), 277.5
    first = (5000.0, -9860.0, -3190.0)
    dy, dz = first[1] - drum[1], first[2] - drum[2]
    up = math.atan2(dz, dy) - math.pi / 2 + math.acos((on + reach) / math.hypot(dy, dz))
    pitch, turns = 39.4, 11
    points = []
    steps = 40
    for i in range(turns * steps + 1):
        left = turns * steps - i                    # until it leaves
        a = -up - math.tau * left / steps           # from the top of the drum towards the lift
        x = drum[0] + pitch * left / steps + 26 * max(0.0, 1 - i / (0.3 * steps)) ** 2          # its other end goes into the disc of the drum
        points.append((x, drum[1] + on * math.sin(a), drum[2] + on * math.cos(a)))
    way = Way(points[0], add(points[1], points[0], -1), r)
    for k, p in enumerate(points[1:], 1):
        after = points[min(k + 1, len(points) - 1)]
        way.put(p, unit(add(after, points[k - 1], -1)) if k < len(points) - 1 else (0.0, math.cos(up), math.sin(up)), k % 2 == 0)
    way.line((first[0], first[1] + reach * math.sin(up), first[2] - reach * math.cos(up))).cut()
    way.around(first, 90 - math.degrees(up))
    # Up the wall, and over the second wheel across the shaft, 160 m wide
    low, far = (first[0], first[1] + reach), (-9860.0, -4060.0)
    out = unit((far[0] - low[0], far[1] - low[1], 0.0))
    second, third = add((*low, -2270.0), out, reach), add((*far, -2470.0), out, -reach)
    way.line((*low, second[2]))
    wide = math.dist(second[:2], third[:2])
    down = math.atan2(second[2] - third[2], wide)
    way.around(second, 90 + math.degrees(down)).cut()
    way.line(add(third, (out[0] * math.sin(down), out[1] * math.sin(down), math.cos(down)), reach)).cut()
    way.around(third, 90 - math.degrees(down))
    # Down to the lobby, below its ceiling to the lift, over the cabin and up
    small = SMALL
    near = GROOVE * small + r
    high = -4344.0
    fourth = (far[0] - near, far[1], high + near)
    way.line((*far, fourth[2])).around(fourth, 90).cut()
    last = (-11200.0 - 375.0, far[1], high + near)
    way.line((-11190.0, far[1], high)).cut()
    way.line((last[0], far[1], high)).around(last, 90).line((last[0] - near, far[1], -4020.0))
    yaw = math.degrees(math.atan2(out[1], out[0]))
    wheels = [(first, 90.0, 1.0, reach, -1), (second, yaw, 1.0, reach, 1), (third, yaw, 1.0, reach, 1), (fourth, 180.0, small, near, -1), (last, 180.0, small, near, -1)]
    return way, wheels


def drum():
    """The full drum, around its own Z axis. For drums that nobody starts, see SM_Crane_Drum_Rope."""
    on, pitch, steps = 277.5, 39.4, 40
    points = [(on * math.cos(a), on * math.sin(a), -433.4 + pitch * k / steps) for k in range(15 * steps + 1) for a in (math.tau * k / steps,)]
    way = Way(points[0], add(points[1], points[0], -1), THICK)
    for k, p in enumerate(points[1:], 1):
        way.put(p, unit(add(points[min(k + 1, len(points) - 1)], points[k - 1], -1)), k % 2 == 0)
    return way


LOFT = (-6550.0, -10780.0 - 35.0, -4062.0)          # middle of the groove of the wheel there


def loft(top=-2490.0):
    """Down on the side of +X, around below the wheel and up again."""
    reach, r = 386.0, 7.0
    way = Way((LOFT[0] + reach, LOFT[1], top), (0, 0, -1), r)
    return way.line((LOFT[0] + reach, LOFT[1], LOFT[2])).around(LOFT, 180).line((LOFT[0] - reach, LOFT[1], top))


PULLEY, SMALL = (2360.0, -6595.0, 2650.0), 0.75     # of `weights`, and the scale of its wheel
CLAMP = (2000.0, -10500.0, 1000.0)                  # the lowest point of the wheel in the next hall


def weights(wall, top):
    """From the wall to the next hall (y) around the pulley and up."""
    reach = GROOVE * SMALL + THICK
    rise = math.atan2(PULLEY[2] - CLAMP[2], -6600 - CLAMP[1])
    old = PULLEY[0], -6600 + 100 * math.sin(rise), PULLEY[2] - 100 * math.cos(rise)
    part = (old[1] - wall) / (old[1] - CLAMP[1])
    first = tuple(old[k] + (CLAMP[k] - old[k]) * part for k in range(3))            # place_wheel.py goes on from here, see rope0 there
    dy, dz = PULLEY[1] - first[1], PULLEY[2] - first[2]
    rise = math.atan2(dz, dy) - math.asin(reach / math.hypot(dy, dz))
    touch = PULLEY[0], PULLEY[1] + reach * math.sin(rise), PULLEY[2] - reach * math.cos(rise)
    way = Way(first, add(touch, first, -1), THICK).line(touch)
    way.parts[-1][-1] = (touch, (0.0, math.cos(rise), math.sin(rise)), *way.end[2:])
    return way.around(PULLEY, 90 - math.degrees(rise)).line((PULLEY[0], PULLEY[1] + reach, top))


def wound(on, turns, pitch, way_x, way_y, way_z, radius, aside=0.0, steps=32):
    """Begins in a drum around the X axis and lies on it for so many turns. Leaves it at x 0 on the side `way_y`, up if `way_z` is -1. The turns lie towards `way_x`, `aside` more from a quarter turn on."""
    points = []
    for i in range(round(turns * steps) + 1):
        left = turns - i / steps
        a, r = math.tau * left, on - 2.2 * radius * max(0.0, 1 - i / (0.12 * steps)) ** 2           # its other end goes into the drum
        points.append((way_x * (pitch * left + aside * min(4 * left, 1.0)), way_y * r * math.cos(a), way_z * r * math.sin(a)))
    way = Way(points[0], add(points[1], points[0], -1), radius)
    for k, p in enumerate(points[1:], 1):
        way.put(p, unit(add(points[k + 1], points[k - 1], -1)) if k < len(points) - 1 else (0.0, 0.0, -float(way_z)), k % 2 == 0)
    return way


RISE = dict(on=334.4, turns=13, pitch=13.25, thick=6.6, wheel=72.0, up=470.0, wall=2290.0, drums=(3230.0, 4900.0), apart=(355.0, 165.0, -25.0, -215.0))        # `apart`: the four ropes of a drum
RING = dict(on=262.0, turns=4.75, pitch=7.3, thick=3.6, long=2930.0, apart=116.0)


def rise(i):
    q = RISE
    way = wound(q['on'], q['turns'], q['pitch'], (1, -1)[i], -1, -1, q['thick'])
    middle = (0.0, -q['on'] - q['wheel'], q['up'])
    return way.line((0.0, -q['on'], q['up'])).around(middle, 90, 10.0).line((0.0, q['wall'] - q['drums'][i], q['up'] + q['wheel']))


def ring(outer):
    q = RING
    side = 1 if outer else -1
    return wound(q['on'], q['turns'], q['pitch'], side, side, 1, q['thick'], 3.8).line((0.0, side * q['on'], -q['long']))


# --- In the editor ----------------------------------------------------------------------------------------------------

def run(p, label, source, ropes, wheels=(), thick=THICK, **more):
    """Lets `ropes` run and `wheels` turn with `source`, a label of a drifter or a mover. `ropes`: actors, `wheels`: (actor, radius). All of them are always loaded then, like the source."""
    import unreal
    from place_lib import L
    a = p.spawn(unreal.StratumFollower, label, f'{p.tag}/Mechanisms')
    p.put(a, rope_radius=float(thick), **more)
    for part in [*ropes, *(w for w, _ in wheels)]:
        part.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        if part in p.scenery:
            p.scenery.remove(part)
    p.link(a, source=L(source), ropes=[L(r.get_actor_label()) for r in ropes], wheels=[{'struct': 'StratumFollowerWheel', 'wheel': L(w.get_actor_label()), 'radius': float(k)} for w, k in wheels])
    return a


if __name__ == '__main__':
    way, found = winch()
    for i, part in enumerate(way.parts):
        turns = [math.degrees(math.acos(min(1.0, dot(a[1], b[1])))) for a, b in zip(part, part[1:])]
        off = [math.degrees(math.acos(min(1.0, dot(a[1], unit(add(b[0], a[0], -1)))))) for a, b in zip(part, part[1:])]
        print(i, len(part), 'from', [round(v, 1) for v in part[0][0]], 'to', [round(v, 1) for v in part[-1][0]], f'{part[-1][3]:.0f} cm, sharpest {max(turns):.1f}, most beside its direction {max(off):.1f}')
    for w in found:
        print('wheel', [[round(v, 1) for v in w[0]], *w[1:]])
    print('loft', [[round(v, 1) for v in s[0]] for s in loft().parts[0]][::5])
    for label, other in (('rise 0', rise(0)), ('rise 1', rise(1)), ('ring A', ring(True)), ('ring B', ring(False))):
        part = other.parts[0]
        off = [math.degrees(math.acos(min(1.0, dot(a[1], unit(add(b[0], a[0], -1)))))) for a, b in zip(part, part[1:])]
        print(label, len(part), [[round(v, 1) for v in s[0]] for s in (part[0], part[1], *part[-3:])], f'most beside its direction {max(off):.1f}')
    print('weights', [[round(v, 1) for v in s[0]] for s in weights(-6800, 5630).parts[0]])
