"""What came out of Tools/run_stray.sh <label>: failures, and spots away from the way that nobody came back from by themselves. Plain Python."""
import collections
import csv
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
label = sys.argv[1]
SAVED = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'Saved'          # another one for a packaged game, see Tools/packaged_tests.py
NEAR, CELL = 450.0, 400.0       # cm that still count as on the way, and the size of a spot

way = set()
last = None
for line in (ROOT / 'Tools/strata_route.txt').read_text(encoding='utf-8').splitlines():
    w = line.split()
    if w and w[0] in ('part', 'place', 'walk', 'sprint', 'jump', 'drop') and len(w) > 3:
        for point in ([w[1:4]] if w[0] not in ('jump', 'drop') else [w[1:3] + w[5:6], w[3:6]]):
            p = tuple(map(float, point))
            n = max(1, int(math.dist(last, p) / 200)) if last and math.dist(last, p) < 6000 else 1
            for i in range(1, n + 1):
                q = tuple(a + (b - a) * i / n for a, b in zip(last or p, p))
                way.add(tuple(round(v / NEAR) for v in q))
            last = p


def on_way(x, y, z):
    c = [round(v / NEAR) for v in (x, y, z)]
    return any((c[0] + i, c[1] + j, c[2] + k) in way for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1))


spots = collections.defaultdict(lambda: [0, 0, 0.0, set()])     # visits, came back, seconds, zones
seconds = 0.0
for path in sorted((SAVED / 'Playtests').glob(f'*_{label}_*.csv')):
    rows = [r for r in csv.DictReader(path.open(encoding='utf-8')) if not r['event']]
    seconds += float(rows[-1]['time']) if rows else 0
    trip, before = {}, None
    for r in rows:
        p = float(r['x']), float(r['y']), float(r['z']) - 90          # the feet
        if before and math.dist(p, before) > 700:               # put somewhere else
            for cell in trip:
                spots[cell][0] += 1
            trip = {}
        elif on_way(*p):
            for cell in trip:
                spots[cell][0] += 1
                spots[cell][1] += 1
            trip = {}
        elif before and abs(p[2] - before[2]) < 25:             # stands on something
            cell = tuple(round(v / CELL) for v in p)
            trip[cell] = True
            spots[cell][2] += 0.2
            spots[cell][3].add(r['zone'])
        before = p
fails = []
for path in sorted((SAVED / 'RouteTests').glob(f'{label}_*.txt')):
    fails += [f'{path.stem}: {l.strip()}' for l in path.read_text(encoding='utf-8').splitlines() if 'FAIL' in l]

lost = {c: s for c, s in spots.items() if s[0] >= 2 and s[1] == 0 and s[2] >= 6}
groups, seen = [], set()
for cell in lost:
    if cell in seen:
        continue
    group, open_ = [], [cell]
    seen.add(cell)
    while open_:
        c = open_.pop()
        group.append(c)
        for n in lost:
            if n not in seen and max(abs(a - b) for a, b in zip(n, c)) <= 1:
                seen.add(n)
                open_.append(n)
    groups.append(group)
out = [f'{label}: {seconds:.0f} s of wandering, {len(fails)} failures, {len(groups)} spots away from the way without a way back']
out += fails
for group in sorted(groups, key=lambda g: -sum(lost[c][2] for c in g)):
    middle = [sum(c[i] for c in group) / len(group) * CELL for i in range(3)]
    out.append(f"no way back seen: around {middle[0]:.0f} {middle[1]:.0f} {middle[2]:.0f}, {len(group)} spots of 4 m, {sum(lost[c][2] for c in group):.0f} s, "
               f"up to {max(lost[c][0] for c in group)} visits, zones {', '.join(sorted(set().union(*(lost[c][3] for c in group))))}")
(ROOT / 'Saved/Stray').mkdir(exist_ok=True)
(ROOT / f'Saved/Stray/{label}.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
print('\n'.join(l[:230] for l in out[:45]))
