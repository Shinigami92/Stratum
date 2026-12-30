"""Summarizes a playtest file and draws the path as SVG next to it.

    python Tools/summarize_playtest.py [Saved/Playtests/<file>.csv ...] [--all]     default: the newest file. Several files count as one playthrough

For the 2-hour world it shows first how long each place took compared with the estimate (Tools/strata_minutes.py), and where the player stood still for long.
The list of events then only has what the player did, all of it with --all.
"""
import csv
import math
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

# Planned minutes per zone, from docs/spoilers/DEMO_ROUTE.md. Names as in Tools/Editor/build_demo.py.
PLANNED = {
    'Corridor': 1.0,
    'Ledge': 1.0,
    'Drops': 0.5,
    'First bridge': 0.5,
    'Ring': 0.2,
    'Second bridge': 0.8,
    'Gallery': 0.5,
    'Jumping part': 1.0,
    'Power station': 0.5,
    'Point of no return': 0.2,
    'North ledge': 0.8,
    'Lift lobby': 0.2,
    'Lift': 0.9,
    'Edge': 0.7,
    'Far platform': 0.5,
    'Gondola': 0.65,
    'Shortcut': 0.2,
}

JUMP_ZONES = ('jump',)          # a zone with one of these in its name counts as a jumping part
FALL_EVENTS = ('fall', 'fell')  # event names start with one of these
JUMP_EVENTS = ('jump',)
WALK_SPEED = 50.0               # cm/s, slower counts as standing
RIDE_SPEED = 100.0              # cm/s of the body without own movement: a lift
LOOK_RATE = 15.0                # degrees/s while standing: looking around
CELL = (200.0, 200.0, 300.0)    # cm, for ground walked twice
REVISIT = 20.0                  # s until a cell counts as walked again
JUMP_CUT = 400.0                # cm in one sample: put back after a fall, or a VR teleport
STAND_SHOWN = 3.0               # s in one place until it is drawn
OUTSIDE = '(no zone)'
WORLD = 'L_Strata'              # its plan comes from Tools/strata_minutes.py
PLACE_OF = {'yard': 'line', 'station': 'line', 'vault': 'line', 'ride': 'line'}     # zones there that don't begin with the name of their place
PLAYER_EVENTS = ('Start', 'Load', 'Sphere', 'Control', 'LampFound', 'Fall', 'Return', 'Maglev', 'Ending', 'Quit', 'Mark')
LONG_STAND = 25.0               # s in one spot that are worth a look: a view, a riddle or a problem
COLORS = ['#4e79a7', '#f28e2b', '#59a14f', '#b07aa1', '#9c755f', '#76b7b2', '#edc948', '#ff9da7', '#86bcb6', '#d37295']


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return 0.0


def load(path):
    samples, events = [], []
    with open(path, encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            entry = {key: number(row.get(key)) for key in ('time', 'x', 'y', 'z', 'yaw', 'pitch', 'speed', 'frame_ms')}
            entry['zone'] = row.get('zone') or OUTSIDE
            entry['event'] = row.get('event') or ''
            entry['detail'] = row.get('detail') or ''
            (events if entry['event'] else samples).append(entry)
    return samples, events


def view_change(a, b):
    yaw = abs((b['yaw'] - a['yaw'] + 180.0) % 360.0 - 180.0) * math.cos(math.radians(b['pitch']))
    return math.hypot(yaw, b['pitch'] - a['pitch'])


def edge_of_fall(samples, time):
    """The last place before the fall. The event itself comes several meters further down."""
    index = max((i for i, s in enumerate(samples) if s['time'] <= time), default=None)
    if index is None:
        return None
    while index > 0 and 20.0 < samples[index - 1]['z'] - samples[index]['z'] < 1000.0:
        index -= 1
    return samples[index]


class Zone:
    def __init__(self):
        self.time = self.walk = self.look = self.stand = self.ride = 0.0
        self.distance = self.again = 0.0
        self.falls = self.jumps = 0
        self.frames = []


def analyse(samples, events):
    zones = defaultdict(Zone)
    order, standing, last_seen = [], defaultdict(float), {}
    cell, again = None, False
    for a, b in zip(samples, samples[1:]):
        dt = b['time'] - a['time']
        if dt <= 0.0:
            continue
        zone = zones[b['zone']]
        if b['zone'] not in order:
            order.append(b['zone'])
        zone.time += dt
        if b['frame_ms'] > 0.0:
            zone.frames.append(b['frame_ms'])

        step = math.dist((a['x'], a['y'], a['z']), (b['x'], b['y'], b['z']))
        here = tuple(math.floor(b[axis] / size) for axis, size in zip('xyz', CELL))
        if here != cell:
            again = here in last_seen and b['time'] - last_seen[here] > REVISIT
            cell = here
        last_seen[here] = b['time']

        if b['speed'] > WALK_SPEED:
            zone.walk += dt
            if step < JUMP_CUT:
                zone.distance += step
                zone.again += step if again else 0.0
        elif step / dt > RIDE_SPEED:
            zone.ride += dt
        else:
            if view_change(a, b) / dt > LOOK_RATE:
                zone.look += dt
            else:
                zone.stand += dt
            standing[tuple(round(b[axis] / 200.0) for axis in 'xyz')] += dt

    falls = []
    for event in events:
        name = event['event'].lower()
        if name.startswith(FALL_EVENTS):
            place = edge_of_fall(samples, event['time']) or event
            falls.append(place)
            zones[place['zone']].falls += 1
        elif name.startswith(JUMP_EVENTS):
            zones[event['zone']].jumps += 1
    order += [name for name in zones if name not in order]
    return zones, order, standing, falls


def percentile(values, share):
    return sorted(values)[min(int(len(values) * share), len(values) - 1)] if values else 0.0


def clock(seconds):
    return f'{int(seconds // 60)}:{int(seconds % 60):02d}'


def report_places(samples, events):
    """Minutes per place against the estimate, and where the player stood for long."""
    import strata_minutes
    time, meters, falls = defaultdict(float), defaultdict(float), defaultdict(int)
    order, place, stands, spot = [], None, [], None
    at = []                                                         # (time, place), to find the place of an event
    for a, b in zip(samples, samples[1:]):
        dt = b['time'] - a['time']
        first = b['zone'].split(' ')[0].lower()      # `mist`, `chain` and `descent` have a zone with the title of the place
        place = PLACE_OF.get(first, first) if PLACE_OF.get(first, first) in strata_minutes.plan else place
        if dt <= 0.0 or place is None:
            continue
        if place not in order:
            order.append(place)
        at.append((b['time'], place))
        time[place] += dt
        step = math.dist((a['x'], a['y'], a['z']), (b['x'], b['y'], b['z']))
        if b['speed'] > WALK_SPEED and step < JUMP_CUT:
            meters[place] += step
        here = (b['x'], b['y'], b['z'])
        if spot and math.dist(spot[0], here) < 150.0:
            spot[2] += dt
        else:
            if spot and spot[2] >= LONG_STAND:
                stands.append(spot)
            spot = [here, b['time'], 0.0, place, b['yaw']]
    for event in events:
        if event['event'].lower().startswith(FALL_EVENTS) and at:
            falls[min(at, key=lambda entry: abs(entry[0] - event['time']))[1]] += 1
    print(f'{"Place":10} {"time":>6} {"expected":>9} {"diff":>7} | {"meters":>6} {"falls":>5}')
    plan = 0.0
    for name in order:
        expected = strata_minutes.expected(name)
        plan += expected
        print(f'{name:10} {clock(time[name]):>6} {clock(expected * 60):>9} {time[name] / 60 - expected:+6.1f}m | {meters[name] / 100:6.0f} {falls[name]:5}')
    print(f'{"":10} {clock(sum(time.values())):>6} {clock(plan * 60):>9} {sum(time.values()) / 60 - plan:+6.1f}m | {sum(meters.values()) / 100:6.0f} {sum(falls.values()):5}')
    left = [name for name in strata_minutes.plan if name not in order]
    if left:
        print('Not reached:', ', '.join(left))
    if stands:
        print(f'\nStood longer than {LONG_STAND:.0f} s (view, riddle or problem?):')
        for (x, y, z), start, long, name, yaw in sorted(stands, key=lambda s: -s[2])[:15]:
            print(f'  {clock(start):>6}  {long:4.0f} s  {name:10} at {x:.0f} {y:.0f} {z:.0f}, looking to {yaw:.0f}')
    print()


def report(path, samples, events, zones, order, everything=False):
    total = samples[-1]['time'] - samples[0]['time']
    frames = [s['frame_ms'] for s in samples if s['frame_ms'] > 0.0]
    print(f'{path.name}: {clock(total)} min, {sum(z.distance for z in zones.values()) / 100:.0f} m walked, '
          f'{sum(z.falls for z in zones.values())} falls, {sum(z.jumps for z in zones.values())} jumps')
    if frames:
        print(f'Frame time: {sum(frames) / len(frames):.1f} ms on average, {percentile(frames, 0.99):.1f} ms in the slowest 1% of samples')
    print()
    world = any(e['event'] == 'Start' and WORLD in e['detail'] for e in events)
    if world:
        report_places(samples, events)
    print(f'{"Zone":20} {"time":>6} {"plan":>6} {"diff":>7} | {"walk":>5} {"stand":>5} {"look":>5} {"ride":>5} | '
          f'{"falls":>5} {"jumps":>5} | {"meters":>6} {"twice":>6} | {"ms":>5}')
    for name in order:
        zone = zones[name]
        plan = PLANNED.get(name)
        share = lambda part: f'{100 * part / zone.time:4.0f}%' if zone.time else '    -'
        diff = f'{zone.time / 60 - plan:+6.1f}m' if plan is not None else '      -'
        ms = sum(zone.frames) / len(zone.frames) if zone.frames else 0.0
        print(f'{name[:20]:20} {clock(zone.time):>6} {clock(plan * 60) if plan is not None else "-":>6} {diff} | '
              f'{share(zone.walk)} {share(zone.stand)} {share(zone.look)} {share(zone.ride)} | {zone.falls:5} {zone.jumps:5} | '
              f'{zone.distance / 100:6.0f} {zone.again / 100:6.0f} | {ms:5.1f}')
    missed = [name for name in PLANNED if name not in zones and not world]
    if missed:
        print('Never entered:', ', '.join(missed))

    parts = [name for name in order if any(word in name.lower() for word in JUMP_ZONES)]
    if parts:
        print('\nTries per jumping part:')
        for name in parts:
            # Every fall ends one try. The last one is the one that got through, or the point where the player gave up.
            print(f'  {name}: {zones[name].falls + 1} ({zones[name].falls} falls, {zones[name].jumps} jumps)')

    marks = [event for event in events if event['event'] == 'Mark']
    if marks:
        print('\nMarks (X, D-pad down, or a press on the right stick in VR):')
        for event in marks:
            print(f'  {clock(event["time"]):>6}  {event["detail"]}  ({event["zone"]})')
        print(f'  a picture and everything about the moment: {path.with_suffix("")}_mark01.png and .txt, and so on')
        times = ','.join(f'{event["time"]:.1f}' for event in marks)
        print(f'  drawn again: MAP={WORLD if world else "L_Test"} Tools/check_views.sh Marks {path.name} "" -StratumViewsAt={times}')

    loose = [event for event in events if event['event'] in ('TakeThing', 'PassThing', 'DropThing', 'LostThing')]
    if loose:
        taken = [event for event in loose if event['event'] == 'TakeThing']
        thrown = [event for event in loose if event['event'] == 'DropThing' and float(event['detail'].rsplit(' ', 1)[-1]) >= 3.0]
        print(f'\nLoose things: {len(taken)} times taken ({len({event["detail"] for event in taken})} different ones), {len(thrown)} thrown, '
              f'{sum(event["event"] == "PassThing" for event in loose)} passed to the other hand, {sum(event["event"] == "LostThing" for event in loose)} lost in the deep')
        for event in loose if everything else taken[:1] + taken[-1:] if len(taken) > 1 else taken:
            print(f'  {clock(event["time"]):>6}  {event["event"]:10} {event["detail"]}  ({event["zone"]})')

    print('\nEvents:')
    for event in events:
        if world and not everything and event['event'] not in PLAYER_EVENTS:
            continue
        print(f'  {clock(event["time"]):>6}  {event["event"]:14} {event["detail"]:32} {event["zone"]}')


def draw(path, samples, standing, falls, order):
    xs, ys, zs = ([s[axis] for s in samples] for axis in 'xyz')
    # From the side: along the longer of the two horizontal axes.
    side = 'x' if max(xs) - min(xs) >= max(ys) - min(ys) else 'y'
    color = {name: COLORS[i % len(COLORS)] for i, name in enumerate(order)}
    color[OUTSIDE] = '#999999'
    scale = 900.0 / max(max(xs) - min(xs), max(ys) - min(ys), 1000.0)
    margin, title = 50, 30
    out, top = [], 0.0

    def panel(name, u_axis, v_axis, v_sign):
        """Draws one view below the last one. v_sign -1 puts large values at the top."""
        nonlocal top
        us, vs = [s[u_axis] for s in samples], [v_sign * s[v_axis] for s in samples]
        left, up = min(us), min(vs)
        base = top + margin + title
        place = lambda s: (margin + (s[u_axis] - left) * scale, base + (v_sign * s[v_axis] - up) * scale)

        out.append(f'<text x="{margin}" y="{top + margin}" class="title">{escape(name)}</text>')
        points, last = [], None
        for sample in samples + [None]:
            cut = sample is None or (last and (sample['zone'] != last['zone'] or math.dist([sample[a] for a in 'xyz'], [last[a] for a in 'xyz']) > JUMP_CUT))
            if cut and points:
                if sample is not None and sample['zone'] != last['zone'] and math.dist([sample[a] for a in 'xyz'], [last[a] for a in 'xyz']) <= JUMP_CUT:
                    points.append(place(sample))
                coords = ' '.join(f'{x:.1f},{y:.1f}' for x, y in points)
                out.append(f'<polyline points="{coords}" stroke="{color.get(last["zone"], "#999999")}" class="path"/>')
                points = []
            if sample is not None:
                points.append(place(sample))
                last = sample

        for spot, seconds in standing.items():
            if seconds >= STAND_SHOWN:
                x, y = place(dict(zip('xyz', (c * 200.0 for c in spot))))
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{min(3 + math.sqrt(seconds) * 1.6, 22):.1f}" class="stand"><title>{seconds:.0f} s</title></circle>')
        for fall in falls:
            x, y = place(fall)
            out.append(f'<path d="M{x - 6:.1f} {y - 6:.1f}l12 12m0 -12l-12 12" class="fall"><title>Fall at {clock(fall["time"])}</title></path>')

        named = set()
        for sample in samples:
            if sample['zone'] not in named and sample['zone'] != OUTSIDE:
                named.add(sample['zone'])
                x, y = place(sample)
                out.append(f'<text x="{x + 8:.1f}" y="{y - 8:.1f}">{escape(sample["zone"])}</text>')
        top = base + (max(vs) - up) * scale
        return margin * 2 + (max(us) - left) * scale

    # Seen from above, X points right and Y down.
    width = max(panel('From above', 'x', 'y', 1), panel(f'From the side, along {side.upper()}', side, 'z', -1), 460) + 140
    legend = top + margin
    bar = 5000 * scale
    out.append(f'<path d="M{margin} {legend}h{bar:.1f}" stroke="#222" stroke-width="3"/><text x="{margin + bar + 8:.1f}" y="{legend + 4}">50 m</text>')
    out.append(f'<circle cx="{margin + 200 + bar:.1f}" cy="{legend}" r="8" class="stand"/><text x="{margin + 214 + bar:.1f}" y="{legend + 4}">stood here, larger is longer</text>')
    out.append(f'<path d="M{margin + 394 + bar:.1f} {legend - 6}l12 12m0 -12l-12 12" class="fall"/><text x="{margin + 412 + bar:.1f}" y="{legend + 4}">fell here</text>')
    height = legend + margin
    width = max(width, margin + 500 + bar)
    style = ('text{font:12px sans-serif;fill:#222;paint-order:stroke;stroke:#fff;stroke-width:3px}.title{font-size:16px;font-weight:bold}'
             '.path{fill:none;stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round}'
             '.stand{fill:#2b6cb0;fill-opacity:.25;stroke:#2b6cb0}.fall{fill:none;stroke:#c62828;stroke-width:3}')
    file = path.with_suffix('.svg')
    file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" viewBox="0 0 {width:.0f} {height:.0f}">'
                    f'<style>{style}</style><rect width="100%" height="100%" fill="#fff"/>\n' + '\n'.join(out) + '\n</svg>\n', encoding='utf-8')
    print(f'\nMap: {file}')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    names = [a for a in sys.argv[1:] if a != '--all']
    if names:
        path = Path(names[0])
    else:
        folder = Path(__file__).resolve().parent.parent / 'Saved' / 'Playtests'
        path = max(folder.glob('*.csv'), key=lambda f: f.stat().st_mtime, default=None)
        if not path:
            sys.exit(f'No playtest files in {folder}')
    samples, events = load(path)
    for more in names[1:]:                      # played on another time
        later = load(Path(more))
        ended = samples[-1]['time'] if samples else 0.0
        for old, new in zip((samples, events), later):
            for entry in new:
                entry['time'] += ended
            old += new
    if len(samples) < 2:
        sys.exit(f'{path} has no samples')
    zones, order, standing, falls = analyse(samples, events)
    report(path, samples, events, zones, order, '--all' in sys.argv)
    draw(path, samples, standing, falls, order)


if __name__ == '__main__':
    main()
