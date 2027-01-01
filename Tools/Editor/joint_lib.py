"""What is only known when everything else stands in its place. hold_pipes(): brackets between pipes and walls. lay(): where walls meet floors: finds the joints along the way through a place and lays strips of dark and dirt on them (SM_Contact_Joint of build_kit_contact.py). Used by finish() in place_lib.py.

Without them walls stand on floors as if they had been pushed together today. Rays start every meter of the way that the automatic player takes, in all directions. Where one hits a wall that
comes up out of the same floor, the joint is followed to both sides in steps of half a meter, so it may be curved. Only scenery counts: a strip at a door would stay behind when it opens.
"""
import math

STEP = 50.0
FADE = 45.0             # of an open end
REACH = 1600.0          # so far from the way
LONGEST = 900.0         # of one piece


def hold_pipes(p, pipes):
    """Brackets for pipes (SM_Pipe): each one reaches exactly from the pipe to what is behind it, and where nothing is behind it there is none. `pipes`: their rows.
    Behind is the side -X of a pipe, as for its elbow. Returns how many it made."""
    import unreal
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    labels = {a.get_path_name(): str(a.get_actor_label()) for a in p.scenery}
    unseen = [a for a in p.scenery if labels[a.get_path_name()].startswith(('Clip', 'Contact', 'Fixed'))]
    query, none = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, unreal.DrawDebugTrace.NONE
    made = 0
    for x, y, z, yaw, pitch, roll, (sx, sy, sz) in pipes:
        k, long = abs(sx), abs(sz) * 1000
        if sx * sy * sz <= 0 or long < 100:
            continue
        place = unreal.Transform(location=[x, y, z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))

        def at(u, along):
            """(distance, actor, normal) of what is behind the pipe, `u` beside the middle of the bracket"""
            a, b = (unreal.MathLibrary.transform_location(place, unreal.Vector(d, 0, along + u)) for d in (-61 * k - 0.3, -61 * k - max(112 * k, 20.0)))
            a, b = (unreal.Vector(*p.to_map(q.x, q.y, q.z)) for q in (a, b))
            hit = unreal.SystemLibrary.line_trace_single(world, a, b, query, True, unseen, none, True)
            if not hit:
                return None
            q = hit.to_tuple()
            label = labels.get(q[9].get_path_name() if q[9] else '', '')
            way = (b - a).normal()
            return (q[3], q[3] + 61 * k + 0.3) if label and 'SM_Pipe' not in label and 'Elbow' not in label and q[7].dot(way) < -0.6 else None

        n = max(1, round(long / (330 if k > 0.25 else 220)))
        for i in range(n):
            along = long * (i + 0.5) / n
            found = [at(u, along) for u in (-16 * k, 0.0, 16 * k)]
            if None in found or max(found)[0] < 2.5 or max(found)[0] - min(found)[0] > max(14 * k, 3.0):        # nothing there, or it lies against it
                continue
            far = max(found)[1]
            foot = unreal.MathLibrary.transform_location(place, unreal.Vector(-far, 0, along))
            p.add('Brackets', 'SM_Pipe_Bracket', foot.x, foot.y, foot.z, yaw=yaw, pitch=pitch, roll=roll, scale=((far - 58 * k) / 100, k, k))
            made += 1
    return made


def lay(p):
    """`p`: a Place whose meshes have a collision for rays. Returns how many meters of joints it found."""
    import unreal
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    labels = {a: str(a.get_actor_label()) for a in p.scenery}
    ours = {a.get_path_name() for a, label in labels.items() if 'Contact' not in label}
    unseen = [a for a, label in labels.items() if label.startswith(('Clip', 'Contact', 'Fixed_Contact'))]           # what keeps the player from falling through railings
    turn = math.radians(-p.yaw)
    ct, st = math.cos(turn), math.sin(turn)
    query, none = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, unreal.DrawDebugTrace.NONE
    known = {}

    def ray(a, b):
        """(distance, normal in the coordinates of the place), or None if it hits nothing or something that moves."""
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*p.to_map(*a)), unreal.Vector(*p.to_map(*b)), query, True, unseen, none, True)
        if not hit:
            return None
        q = hit.to_tuple()
        path = q[9].get_path_name() if q[9] else ''
        if known.setdefault(path, path in ours) is False:
            return None
        n = q[7]
        return q[3], (n.x * ct - n.y * st, n.x * st + n.y * ct, n.z)

    def foot(x, y, z, out):
        """The joint next to a place on a wall that looks to `out`: (x, y, z, out), or None."""
        nx, ny = math.cos(out), math.sin(out)
        hit = ray((x + nx * 40, y + ny * 40, z + 30), (x - nx * 40, y - ny * 40, z + 30))
        if not hit or hit[0] < 1 or abs(hit[1][2]) > 0.05 or hit[1][0] * nx + hit[1][1] * ny < 0.9:
            return None
        x, y = x + nx * (40 - hit[0]), y + ny * (40 - hit[0])
        out = math.atan2(hit[1][1], hit[1][0])
        nx, ny = math.cos(out), math.sin(out)
        down = ray((x + nx * 8, y + ny * 8, z + 30), (x + nx * 8, y + ny * 8, z - 12))
        if not down or down[0] < 18 or down[1][2] < 0.97:
            return None
        z += 30 - down[0]
        away = ray((x + nx * 45, y + ny * 45, z + 30), (x + nx * 45, y + ny * 45, z - 6))        # and it is a floor, not the edge of one
        low = ray((x + nx * 30, y + ny * 30, z + 5), (x - nx * 6, y - ny * 6, z + 5))
        if not away or abs(away[0] - 30) > 3 or not low or not 16 < low[0] < 34:          # up to 14 cm: a skirting
            return None
        off = 30 - low[0]
        return x + nx * off, y + ny * off, z, out

    def cell(q):
        return round(q[0] / 40), round(q[1] / 40), round(q[2] / 30), round(q[3] / (math.pi / 4)) % 8

    seen, meters = set(), 0.0

    def follow(q, side):
        """The joints next to `q` along the wall. side 1: to the right as seen from the wall, the X of the mesh"""
        line = []
        while len(line) < 400:
            step, new = STEP, None
            while step > 10 and not new:
                x, y = q[0] + side * math.sin(q[3]) * step, q[1] - side * math.cos(q[3]) * step
                new = foot(x, y, q[2], q[3])
                step /= 2
            if not new or abs(math.remainder(new[3] - q[3], 2 * math.pi)) > 0.4 or cell(new) in seen and math.dist(new[:2], q[:2]) > 30:
                break
            line.append(new)
            seen.add(cell(new))
            if step < STEP / 2:         # the last bit up to an end
                break
            q = new
        return line

    def piece(a, b, kind=0):
        """kind 0: from a to b, 1 fades out towards b, -1 comes up from a"""
        long = math.dist(a, b)
        if long < 1:
            return
        x = [(b[k] - a[k]) / long for k in range(3)]
        yaw, pitch = math.degrees(math.atan2(x[1], x[0])), math.degrees(math.asin(x[2]))
        if kind:
            at = [(a if kind > 0 else b)[k] - kind * x[k] * 2 * long for k in range(3)]
        else:
            at = [(a[k] + b[k]) / 2 for k in range(3)]
        p.add('Contact', ('SM_Contact_Joint', 'SM_Contact_Joint_Out', 'SM_Contact_Joint_In')[kind], *at, yaw=yaw, pitch=pitch, scale=(long / 100, 1, 1))

    def corner(q, side):
        """Where the wall ends at another one, within 70 cm, or None. What is lower than that is no wall: at a bench the strip would end as if it were cut off."""
        s = side * math.sin(q[3]), -side * math.cos(q[3])
        a = q[0] + 10 * math.cos(q[3]), q[1] + 10 * math.sin(q[3])
        hit, high = (ray((*a, q[2] + up), (a[0] + 70 * s[0], a[1] + 70 * s[1], q[2] + up)) for up in (30, 120))
        return (q[0] + s[0] * hit[0], q[1] + s[1] * hit[0], q[2]) if hit and high and abs(hit[0] - high[0]) < 15 else None

    def put(line):
        nonlocal meters
        ends = corner(line[0], -1), corner(line[-1], 1)
        points = [q[:3] for q in line]
        points = ([ends[0]] if ends[0] else []) + points + ([ends[1]] if ends[1] else [])
        long = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        if long < 60:
            return
        meters += long / 100
        # Straight parts become one piece
        parts, start = [], 0
        for i in range(2, len(points) + 1):
            straight = i < len(points) and math.dist(points[start], points[i]) < LONGEST
            if straight:
                a, b = points[start], points[i]
                far = math.dist(a, b) or 1
                for q in points[start + 1:i]:
                    t = sum((q[k] - a[k]) * (b[k] - a[k]) for k in range(3)) / far ** 2
                    if math.dist(q, [a[k] + t * (b[k] - a[k]) for k in range(3)]) > 1.2:
                        straight = False
                        break
            if not straight:
                parts.append([points[start], points[i - 1]])
                start = i - 1
        for n, first in ((0, True), (-1, False)):
            if ends[n]:
                continue
            a, b = parts[n]
            size = math.dist(a, b)
            cut = min(FADE, size / 2 if len(parts) == 1 else size)
            t = cut / size if first else 1 - cut / size
            m = [a[k] + t * (b[k] - a[k]) for k in range(3)]
            piece(a if first else m, m if first else b, -1 if first else 1)
            parts[n] = [m, b] if first else [a, m]
        for a, b in parts:
            piece(a, b)

    before = None
    for q in p.walked:
        if q is None:
            before = None
            continue
        n = max(1, math.ceil(math.dist(q[:2], before[:2]) / 100)) if before else 1
        for i in range(n):
            t = (i + 1) / n
            x, y, z = (before[k] + (q[k] - before[k]) * t for k in range(3)) if before else q
            down = ray((x, y, z + 120), (x, y, z - 80))
            if not down:
                continue
            z += 120 - down[0]
            for k in range(20):
                a = math.radians(18 * k + 9 * (i % 2))
                c, s = math.cos(a), math.sin(a)
                hit = ray((x, y, z + 30), (x + c * REACH, y + s * REACH, z + 30))
                if not hit or abs(hit[1][2]) > 0.05:
                    continue
                out = math.atan2(hit[1][1], hit[1][0])
                spot = x + c * hit[0], y + s * hit[0], z, out
                if cell(spot) in seen:
                    continue
                seen.add(cell(spot))
                found = foot(*spot)
                if found:
                    seen.add(cell(found))
                    put(follow(found, -1)[::-1] + [found] + follow(found, 1))
        before = q
    return round(meters)
