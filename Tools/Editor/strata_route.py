"""Tools/strata_route.txt from the routes of the places, in the order of the way. Also runs outside the editor: python strata_route.py

A part of the test begins at every place, so places can be tested side by side. Tools/run_strata.sh starts each one at the sphere before it.
"""
import json
import math
import os
import re

import strata

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, '..', 'strata_route.txt')


def write(places, problems):
    lines, last = [f'# written by strata_finish.py, do not edit. Places: {" ".join(places)}'], None
    for name in places:
        with open(f'{HERE}/links/{name}.json', encoding='utf-8') as f:
            route = json.load(f)['route']
        if not route:
            problems.append(f'{name} has no route')
            continue
        first = next((r.split() for r in route if r.split()[0] in ('walk', 'sprint', 'at')), None)
        lines.append(f'# place {name} after {last or "the start"}')
        if first:
            lines.append('part ' + ' '.join(first[1:4]))
        lines += route
        for r in route:
            if r.startswith('expect '):
                last = r.split()[1]
    lines.append('done')
    with open(FILE, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    return lines


def meters(lines):
    """Way on foot for each place. Lifts and trains not counted, ladders by their height."""
    found, name, at = {}, None, None
    for line in lines:
        words = line.split()
        if line.startswith('# place'):
            name = words[2]
            found[name] = 0.0
        elif words[0] in ('walk', 'sprint', 'part', 'at', 'place'):
            to = [float(v) for v in words[1:3]]
            if at and words[0] in ('walk', 'sprint'):
                found[name] += math.dist(at, to)
            at = to
        elif words[0] == 'jump':
            a, b = [float(v) for v in words[1:3]], [float(v) for v in words[3:5]]
            found[name] += (math.dist(at, a) if at else 0) + math.dist(a, b)
            at = b
        elif words[0] == 'climb':
            found[name] += float(words[4]) - float(words[3])
        elif words[0] in ('arrive', 'wait', 'train', 'carrier'):
            pass        # the ride itself moves the player, the next walk begins somewhere else
    return {k: round(v / 100) for k, v in found.items()}


if __name__ == '__main__':
    trouble = []
    there = [n for n in strata.ORDER if os.path.exists(f'{HERE}/links/{n}.json')]
    made = write(there, trouble)
    print(meters(made), trouble)
