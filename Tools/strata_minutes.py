"""How long the way through L_Strata takes a player. Plain Python:  python Tools/strata_minutes.py

Meters: what the automatic player really walked in its newest run of each place (Saved/RouteTests/*_Flat_<place>.txt), with everything it does on the way.
Rides and the time to find out what to do come from the table in docs/spoilers/WORLD_PLAN.md. The formula was calibrated with a real player, see there:
    (meters / 3.3 + rides) / 0.75 + finding out
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / 'Tools' / 'Editor'))
import strata

plan = {}
for line in (ROOT / 'docs' / 'spoilers' / 'WORLD_PLAN.md').read_text(encoding='utf-8').splitlines():
    cells = [c.strip() for c in line.split('|')]
    for i in range(1, len(cells) - 3):
        if cells[i] in strata.PLACES and all(re.fullmatch(r'\d+', c) for c in cells[i + 1:i + 4]) and cells[i] not in plan:
            plan[cells[i]] = [int(c) for c in cells[i + 1:i + 4]]


def minutes(meters, rides, thinking):
    return ((meters / 3.3 + rides) / 0.75 + thinking) / 60


def newest_run(name):
    """Seconds, failures and meters of the newest walk of the automatic player through this place."""
    runs = sorted((ROOT / 'Saved' / 'RouteTests').glob(f'[A-Z][0-9]*_Flat_{name}.txt'), key=lambda p: p.stat().st_mtime)
    found = re.search(r'([\d.]+) s\s+RESULT \S+ (\d+) failures, (\d+) m walked', runs[-1].read_text(encoding='utf-8', errors='replace')) if runs else None
    return (float(found[1]), int(found[2]), int(found[3])) if found else None


def expected(name):
    """Minutes a player should need."""
    m, rides, thinking = plan[name]
    run = newest_run(name)
    return minutes(run[2] if run else m, rides, thinking)


if __name__ == '__main__':
    total = planned = walker = 0.0
    print(f'{"place":10}{"planned m":>10}{"walked m":>10}{"planned min":>12}{"min now":>9}{"automatic s":>12}')
    for name in strata.PLACES:
        if name not in plan:
            continue
        m, rides, thinking = plan[name]
        planned += minutes(m, rides, thinking)
        found = newest_run(name)
        if not found:
            print(f'{name:10}{m:10}{"-":>10}{minutes(m, rides, thinking):12.1f}')
            continue
        seconds, failures, walked = found
        now = minutes(walked, rides, thinking)
        total += now
        walker += seconds
        print(f'{name:10}{m:10}{walked:10}{minutes(m, rides, thinking):12.1f}{now:9.1f}{seconds:12.0f}' + (f'   {failures} failures' if failures else ''))
    print(f'{"":10}{"":10}{"":10}{planned:12.1f}{total:9.1f}{walker:12.0f}')
