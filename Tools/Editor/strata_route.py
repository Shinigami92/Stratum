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


class Trail:
    """Which lamps along the way (StratumTrail) have come on when somebody walks the route. Without looking for walls between, so it can be a few too many."""
    ABOVE, BELOW, BODY = 480, 260, 90               # as in StratumTrail.cpp

    def __init__(self, actors):
        self.on, self.at, self.left = [], None, {}
        for a in actors:
            if a.get_editor_property('needs_power'):        # for the way back at the end, behind the last sphere
                continue
            where = a.get_actor_transform()
            for lamp in a.get_editor_property('lamps'):
                p = where.transform_location(lamp.get_editor_property('glass').translation)
                self.left[str(lamp.get_editor_property('name'))] = (p.x, p.y, p.z), lamp.get_editor_property('reach')

    def follow(self, word, rest):
        """One line of the route."""
        if word in ('walk', 'sprint', 'part', 'at', 'place'):
            goals = [rest[:3]]
        elif word in ('jump', 'drop'):
            goals = [[*rest[:2], self.at[2] if self.at else rest[4]], [*rest[2:4], rest[4]]]
        elif word == 'climb':
            goals = [rest[:3], [*rest[:2], rest[3]]]
        else:
            return
        for goal in goals:
            to = tuple(float(v) for v in goal)
            if len(to) < 3:
                to = (*to, self.at[2] if self.at else 0.0)
            start = self.at if self.at and word not in ('part', 'at', 'place') else to
            n = max(1, round(math.dist(start, to) / 100))
            for i in range(n + 1):
                x, y, z = (start[k] + (to[k] - start[k]) * i / n for k in range(3))
                for name, (lamp, reach) in list(self.left.items()):
                    if math.dist(lamp, (x, y, z + self.BODY)) < reach and -self.BELOW < lamp[2] - z - self.BODY < self.ABOVE:
                        self.on.append(name)
                        del self.left[name]
            self.at = to


if __name__ == '__main__':
    trouble = []
    there = [n for n in strata.ORDER if os.path.exists(f'{HERE}/links/{n}.json')]
    made = write(there, trouble)
    print(meters(made), trouble)
