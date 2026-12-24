"""Checks the logs of the route test in L_Streaming: was each place loaded only when it was needed, and was it ready before its door opened?

    python Tools/streaming_check.py Saved/Logs/Route_Streaming_Flat_0.log Saved/Logs/Route_Streaming_VR_0.log [--limit 30]

--limit: longest frame in ms that is accepted while something is loaded, unloaded or seen for the first time.
Ends with exit code 1 if something is wrong.
"""
import argparse
import re
import sys

LINE = re.compile(r'LogStratum: Loading (\w+): (.*)')
KINDS = ('at the start', 'ready', 'unloaded')


def read(path):
    """All lines of the areas and the lock, in order: (who, what, text)"""
    events = []
    for line in open(path, encoding='utf-8', errors='replace'):
        if not (m := LINE.search(line)):
            continue
        who, text = m[1], m[2].strip()
        if door := re.match(r'(\w+) opens', text):
            events.append((door[1], 'opens', text))
        elif kind := next((k for k in KINDS if text.startswith(k)), None):
            events.append((who, kind, text))
        elif text.startswith('since the door'):
            events.append((who, 'first sight', text))
    return events


def cells(text):
    m = re.search(r'(\d+) of (\d+) cells', text)
    return (int(m[1]), int(m[2])) if m else (-1, -1)


def count(text, place):
    m = re.search(rf'Place_{place} (\d+)', text)
    return int(m[1]) if m else -1


def check(path, limit):
    events, failed = read(path), []

    def expect(ok, text):
        print(f'  {"ok  " if ok else "FAIL"} {text}')
        if not ok:
            failed.append(text)

    def of(who, *kinds):
        return [(i, what, text) for i, (name, what, text) in enumerate(events) if name == who and (not kinds or what in kinds)]

    print(path)
    a, b = of('LoadArea_A', *KINDS), of('LoadArea_B', *KINDS)
    expect([what for _, what, _ in a] == ['ready', 'unloaded', 'ready'], f'A is loaded, unloaded and loaded again: {[what for _, what, _ in a]}')
    expect([what for _, what, _ in b] == ['at the start', 'ready', 'unloaded'], f'B is not there, loaded and unloaded: {[what for _, what, _ in b]}')
    for place, found in (('A', a), ('B', b)):
        for _, what, text in found:
            (loaded, total), actors = cells(text), count(text, place)
            if what == 'ready':
                expect(0 < total == loaded and actors > 0, f'{place} {what}: {loaded} of {total} cells, {actors} actors')
            else:
                expect(total > 0 and loaded == 0 and actors == 0, f'{place} {what}: {loaded} of {total} cells, {actors} actors')

    doors = [who for who, what, _ in events if what == 'opens']
    expect(doors == ['Door_A', 'Door_B', 'Door_B', 'Door_A'], f'doors open in this order: {doors}')
    for place, found in (('A', a), ('B', b)):
        opened, ready = [i for i, _, _ in of(f'Door_{place}', 'opens')], [i for i, what, _ in found if what == 'ready']
        # A opens on the way out and again on the way back, after it was loaded for the second time
        pairs = list(zip(ready, (opened[0], opened[-1]) if place == 'A' else opened[:1])) if opened else []
        expect(bool(pairs) and all(r < o for r, o in pairs), f'{place} is ready before its door opens')

    for who, what, text in events:
        if m := re.search(r'longest ([\d.]+) ms', text):
            short = text.split('. ')[0] if what != 'first sight' else text
            if limit and float(m[1]) > limit:
                expect(False, f'{who}: {short}')
            else:
                print(f'       {who}: {short}')
        elif what == 'opens':
            print(f'       {text}')
    return not failed


sys.stdout.reconfigure(encoding='utf-8')
parser = argparse.ArgumentParser()
parser.add_argument('logs', nargs='+')
parser.add_argument('--limit', type=float, default=0.0)
options = parser.parse_args()
results = [check(path, options.limit) for path in options.logs]
print('PASS' if all(results) else 'FAIL')
sys.exit(0 if all(results) else 1)
