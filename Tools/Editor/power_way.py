"""The passage around the well of `power` and the three strands of cables that lead through it. Used by build_kit_power.py, which makes the strands, and by place_power.py. Units are cm, x and y as in the
place, heights from the floor of the passage. Also runs outside of the editor: `python Tools/Editor/power_way.py` checks that no strand touches a wall or another strand."""
import math

EXIT = 240.0                                        # angle at which the passage leaves the pillar
BEND = 360.0                                        # radius of the middle line of its bends, CORRIDOR[''] in round_place.py
STRANDS = ((46.0, 0.86), (59.0, 0.72), (71.0, 0.80))     # height along the wall, and thickness: 1 is a radius of 6
SIDE = 106.0                                        # they lie on the left, so far from the middle. The wall stands at 120
DOOR = 88.9                                         # half of the opening in the wall of the well, which is 85 thick
UNDER = 246.0                                       # height of their middle below its upper edge


def d(angle, reach=1.0):
    return reach * math.cos(math.radians(angle)), reach * math.sin(math.radians(angle))


def corners():
    """The way, for round_place.curve()."""
    points = [(0, -508), (0, -880), (570, -880), (880, -343), (880, 343), (645, 750), (238, 985), (-262, 985), (-747, 705), (-897, 445), (-897, -255)]
    heads = [-90, 0, 60, 90, 120, 150, 180, 210, 240, 270, 300]
    way = [(0.0, -508.0)]
    for h, a, b in zip(heads, points, points[1:]):  # exact angles, and lengths close to the points above
        long = math.dist(a, b)
        way.append((way[-1][0] + d(h, long)[0], way[-1][1] + d(h, long)[1]))
    x, y = way[-1]
    hx, hy = d(300)
    tx, ty = -math.sin(math.radians(EXIT)), math.cos(math.radians(EXIT))           # the last corner lies exactly inside the exit
    t = -(x * tx + y * ty) / (hx * tx + hy * ty)
    way.append((x + hx * t, y + hy * t))
    way.append(d(EXIT, math.hypot(*way[-1]) + BEND * math.tan(math.radians(30))))       # it ends with its last bend, inside the frame of the exit. The bridge goes on from there
    return way


def legs():
    """Straight parts and bends in turn: (where it begins, heading, length of its middle line, angle to the left or 0)."""
    way, found, at = corners(), [], corners()[0]
    heads = [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(way, way[1:])]
    for i, (h, b) in enumerate(zip(heads, way[1:])):
        turn = (heads[i + 1] - h + 180) % 360 - 180 if i + 1 < len(heads) else 0.0
        cut = BEND * math.tan(math.radians(abs(turn) / 2))
        long = math.dist(at, b) - cut
        if long > 0.5:
            found.append((at, h, long, 0.0))
        at = tuple(b[k] - d(h, cut)[k] for k in (0, 1))
        if turn:
            found.append((at, h, BEND * math.radians(abs(turn)), turn))
            at = tuple(b[k] + d(h + turn, cut)[k] for k in (0, 1))
    return found


LEGS = legs()
LONG = sum(leg[2] for leg in LEGS)


def at(s, off=0.0):
    """x, y and heading so far along the middle line, `off` to the left of it."""
    for (x, y), h, long, turn in LEGS:
        if s <= long or (x, y) == LEGS[-1][0]:
            break
        s -= long
    if not turn:
        return x + d(h, s)[0] + d(h + 90, off)[0], y + d(h, s)[1] + d(h + 90, off)[1], h
    side = math.copysign(1.0, turn)
    now = h + side * math.degrees(s / BEND)
    mx, my = x + d(h + 90, side * BEND)[0], y + d(h + 90, side * BEND)[1]
    return mx - d(now + 90, side * BEND - off)[0], my - d(now + 90, side * BEND - off)[1], now


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def curve(knots, step=11.0):
    """Points through the knots, without corners."""
    out = []
    for a, b, c, e in zip([knots[0], *knots], knots, knots[1:], [*knots[2:], knots[-1]]):
        n = max(1, round(math.dist(b, c) / step))
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - e[k]) * t ** 2 + (3 * b[k] - a[k] - 3 * c[k] + e[k]) * t ** 3) for k in range(3)))
    return out + [knots[-1]]


def even(points, step=8.0, rounds=10):
    """The same way in steps of one length, with every bend spread out."""
    out, left = [points[0]], step
    for a, b in zip(points, points[1:]):
        long, gone = math.dist(a, b), 0.0
        while long - gone > left:
            gone += left
            out.append(tuple(a[k] + (b[k] - a[k]) * gone / long for k in range(3)))
            left = step
        left -= long - gone
    out.append(points[-1])
    for _ in range(rounds):
        out = [out[0], *(tuple(0.25 * a[k] + 0.5 * b[k] + 0.25 * c[k] for k in range(3)) for a, b, c in zip(out, out[1:], out[2:])), out[-1]]
    return out


DOWN = 366.0                                        # so far along the middle line all three lie on their brackets
INTO = 74.0                                         # and so far from the end they go into the wall


def strand(i):
    """The points of one of them: out of the bundle, below the upper edge of the opening, behind it to the wall and down, along the whole passage, into the wall in front of the exit."""
    z, thick = STRANDS[i]
    x = 78.0 - 13.0 * i                             # in the opening they lie side by side
    points = curve([(26 - 7 * i, -26, 418), (40 - 8 * i, -64, 392 - 4 * i), (58 - 10 * i, -170, 330 - 3 * i), (x - 4, -330, 270), (x, -462, UNDER), (x, -508, UNDER)])[:-1]
    begin, fall = 102.0 + 14.0 * i, 212.0 + 4.0 * i          # behind the end of the wall
    s = 0.0
    while s < DOWN:
        points.append((*at(s, x + (SIDE - x) * smooth((s - begin + 12) / 62.0))[:2], UNDER + (z - UNDER) * smooth((s - begin) / fall)))
        s += 8.0
    points = even([*points, (*at(DOWN, SIDE)[:2], z)])
    points = [p for p in points if math.dist(p, points[-1]) > 5]
    ends = []
    for leg in LEGS:
        ends.append((ends[-1][1] if ends else 0.0, (ends[-1][1] if ends else 0.0) + leg[2], leg[3]))
    last = LONG - INTO
    for a, b, turn in ends:
        a, b = max(a, DOWN), min(b, last)
        if a < b:
            n = max(1, math.ceil((b - a) / (42.0 if turn else 400.0)))
            points += [(*at(a + (b - a) * k / n, SIDE)[:2], z) for k in range(n)]
    for k in range(9):                              # a quarter turn into the wall
        q = math.radians(80 * k / 8)
        points.append((*at(last + 26 * math.sin(q), SIDE + 26 * (1 - math.cos(q)))[:2], z))
    points.append((*at(last + 29, SIDE + 42)[:2], z))
    return points


def brackets():
    """Where a clamp holds them: x, y, heading. Not at the ribs, which stand at both ends of a bend and in the middle of a long straight part."""
    found, s = [], 0.0
    for _, _, long, turn in LEGS:
        a, b = max(s, DOWN) + 26, min(s + long, LONG - INTO - 6) - 26
        if b - a > 20:
            n = max(1, round((b - a) / 190))
            if not turn and long > 345:
                n = max(2, n + n % 2)
            found += [at(a + (b - a) * (k + 0.5) / n, SIDE) for k in range(n)]
        s += long
    return found


if __name__ == '__main__':
    lines = [strand(i) for i in range(3)]
    for i, line in enumerate(lines):
        parts = [math.dist(a, b) for a, b in zip(line, line[1:])]
        turns = []
        for a, b, c in zip(line, line[1:], line[2:]):
            u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(b, c)]
            turns.append(math.degrees(math.acos(min(1.0, sum(p * q for p, q in zip(u, v)) / math.dist(a, b) / math.dist(b, c)))))
        print(i, len(line), f'{sum(parts):.0f} cm, shortest {min(parts):.1f}, sharpest {max(turns):.1f} at {[round(v) for v in line[turns.index(max(turns)) + 1]]}')

    def dense(line):
        return [tuple(a[k] + (b[k] - a[k]) * j / 6 for k in range(3)) for a, b in zip(line, line[1:]) for j in range(6)]
    full = [dense(line[:90]) for line in lines]
    for i in range(3):
        for j in range(i):
            near = min(((math.dist(p, q), p) for p in full[i] for q in full[j]), key=lambda v: v[0])
            print(f'{i} and {j}: {near[0]:.1f} apart, they touch at {6 * (STRANDS[i][1] + STRANDS[j][1]):.1f}, at {[round(v) for v in near[1]]}')
        for p in full[i]:
            r, a = math.hypot(p[0], p[1]), math.degrees(math.atan2(p[1], p[0]))
            if 505 < r < 600 and not (-100 + 0.5 < a < -80 - math.degrees(6 * STRANDS[i][1] / r)):
                print('  in the wall beside the opening', [round(v) for v in p], f'{a:.1f}')
                break
    print('brackets', len(brackets()), 'way', [tuple(round(v) for v in p) for p in corners()], f'{LONG:.0f} cm')
