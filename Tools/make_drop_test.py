"""Writes Tools/strata_drops.txt: every part of the way between two light spheres, with all points of the way around it, for the command `drops`. Plain Python, called by Tools/run_drops.sh."""
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
NEAR = 12000.0          # points of other parts count as well up to this far away

parts, points = [], []          # (header, first, last length), (x, y, z, length)
length, last = 0.0, None
place = None
for line in (ROOT / 'strata_route.txt').read_text(encoding='utf-8').splitlines():
    w = line.split()
    if line.startswith('# place'):
        place = w[2]
        parts.append([line, []])
    elif w and w[0] == 'expect' and place:
        parts.append([f'# place {place}-{w[1]} after {w[1]}', []])
    elif w and w[0] in ('part', 'place', 'walk', 'sprint', 'jump', 'drop') and len(w) > 3:
        for q in ([w[1:4]] if w[0] not in ('jump', 'drop') else [w[3:6]]):
            p = tuple(map(float, q))
            length += min(math.dist(last, p), 2000.0) / 100 if last else 0.0      # rides are no way to walk
            last = p
            points.append((*p, length))
            if parts:
                parts[-1][1].append(points[-1])

rows = ['# written by Tools/make_drop_test.py, do not edit']
for header, own in parts:
    if not own:
        continue
    rows += [header, 'part {:.0f} {:.0f} {:.0f}'.format(*own[0]), 'sleep 1.5']
    rows += ['seed {:.0f} {:.0f} {:.0f} {:.1f}'.format(*p) for p in points if any(math.dist(p[:3], q[:3]) < NEAR for q in own)]
    rows.append(f'drops {own[0][3]:.1f} {own[-1][3]:.1f}')
(ROOT / 'strata_drops.txt').write_text('\n'.join(rows + ['done', '']), encoding='utf-8', newline='\n')
print(len(parts), 'parts')
