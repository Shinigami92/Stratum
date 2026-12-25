"""Writes Tools/strata_stray.txt: from points all along the way of the automatic player somebody wanders at random.
Every light sphere begins a new part, so gates, water and lifts are as they are when a player gets there. Plain Python, called by Tools/run_stray.sh.

    python Tools/make_stray_test.py [meters between two starts, 30] [seconds each, 25] [seed, 1]
"""
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
STEP = float(sys.argv[1]) * 100 if len(sys.argv) > 1 else 3000.0
SECONDS = sys.argv[2] if len(sys.argv) > 2 else '25'
seed = int(sys.argv[3]) * 1000 if len(sys.argv) > 3 else 1000

rows = ['# written by Tools/make_stray_test.py, do not edit']
# Spots behind a mechanism are only there once it was used, below the water of a lake for example. They are tried with the state of the world after the next sphere
later, used = [], False
last, since, first, name = None, 0.0, False, None


def begin(header):
    """A new part. What waited for it comes first, and under the name of its own place."""
    global first, later, used
    place, sphere = header.split()[2], header.split(' after ')[1]
    if later and name and not place.startswith(name):
        rows.extend([f'# place {name}-end after {sphere}', *later])
        later = []
    rows.append(header)
    rows.extend(later)
    first, later, used = not later, [], False


for line in (ROOT / 'strata_route.txt').read_text(encoding='utf-8').splitlines():
    w = line.split()
    if line.startswith('# place'):
        begin(line)
        name = w[2]
    elif w and w[0] == 'expect' and name:                         # from here on with the state of the world after this sphere
        begin(f'# place {name}-{w[1]} after {w[1]}')
    elif w and w[0] in ('use', 'wait', 'crank', 'turn', 'open', 'power') and len(w) > 1:
        used = True
    elif w and w[0] in ('part', 'place', 'walk', 'sprint') and len(w) > 3:
        x, y, z = map(float, w[1:4])
        to = later if used else rows
        if first or used and not later:
            to.append(f'part {x:.0f} {y:.0f} {z:.0f}')
            since, first = STEP, False
        elif last:
            since += min(math.dist(last, (x, y, z)), 2000.0)       # rides are no way to walk
        last = x, y, z
        if since >= STEP:
            seed, since = seed + 1, 0.0
            to.append(f'stray {x:.0f} {y:.0f} {z:.0f} {SECONDS} {seed}')
(ROOT / 'strata_stray.txt').write_text('\n'.join(rows + ['done', '']), encoding='utf-8', newline='\n')
print(sum(r.startswith('stray') for r in rows), 'starts', f'({len(later)} without a sphere behind them left out)' if later else '')
