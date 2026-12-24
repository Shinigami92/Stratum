"""Compares benchmarks view by view: python Tools/compare_benchmarks.py World0_Stereo_1+World0_Stereo_2 S3a [more]
The first one is the baseline. A + takes the mean of several runs. Marks views that are more than 0.5 ms slower."""
import csv
import pathlib
import sys


def read(names):
    runs = [{r['view']: r for r in csv.DictReader(pathlib.Path(f'Saved/Benchmarks/{n}.csv').open())} for n in names.split('+')]
    return {v: [sum(float(run[v][key]) for run in runs if v in run) / sum(v in run for run in runs) for key in ('frame_avg', 'gpu_avg', 'frame_p99')] for v in runs[0]}


base, *others = [read(n) for n in sys.argv[1:]]
print(f'{"frame ms":16}' + ''.join(f'{n[:22]:>24}' for n in sys.argv[1:]))
for view, (frame, _, p99) in base.items():
    line = f'{view:16}{frame:16.2f} p99{p99:5.1f}'
    for other in others:
        if view in other:
            now, _, p = other[view]
            line += f'{now:10.2f} {now - frame:+.2f}{"!" if now - frame > 0.5 else " "} {p:5.1f}'
        else:
            line += ' ' * 24
    print(line)
