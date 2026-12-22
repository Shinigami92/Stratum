"""Prints the most expensive GPU passes from a benchmark log made with run_benchmark.ps1 -Profile.

    python Tools/summarize_profile.py Saved/Logs/Bench_<Label>.log [minimum ms]
"""
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
minimum = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    if 'LogRHI' not in line or '┃' not in line:
        continue
    cells = [c.strip(' \n') for c in re.split('[┃│┊]', line.split('Display:', 1)[1])]
    times = [float(m.group(1)) for c in cells if (m := re.fullmatch(r'([\d.]+) ms', c))]
    if len(times) < 2:
        if 'Draws' in line or 'Prims' in line:
            print('columns:', ' | '.join(c for c in cells if c))
        continue
    if times[1] >= minimum:
        name = re.split('[┃]', line.rstrip('\n '))[-2] if line.rstrip().endswith('┃') else cells[-1]
        numbers = [c for c in cells if re.fullmatch(r'[\d,.]+[KM]?', c)]
        print(f'{times[1]:7.2f} ms incl {times[0]:7.2f} ms excl | {" ".join(numbers):60} | {name.rstrip()[:110]}')
