"""Plays the tests of a release in a packaged game, many of them at the same time. Plain Python, also for a PC without the engine and without a graphics card (.github/workflows/test-release.yml).
The packaged game starts in a few seconds and needs about 1 GB, the editor 25 seconds and 4 GB. So 12 games fit beside each other, and what is tested is what the players get.

    python Tools/packaged_tests.py <folder with Stratum.exe> <folder for the results> [walks+loops+checks+saves+stray+drawn] [jobs, 12]
    python Tools/packaged_tests.py <unpacked download> <folder for the results> zip [jobs] [folder with saves of older versions]
    --part 2/4      only the second quarter of the tests, for several machines beside each other
    --only <regex>  only tests with such a name
    --blind         nothing is drawn, and what needs a window is left out

walks    all places with both pawns              loops   beside the way, Tools/strata_loops.txt
checks   water, hands, gloves, marks, teleport, the ending                      saves   Tools/strata_save_*, each in two runs
stray    wanders at random from points all along the way, see Tools/make_stray_test.py
drawn    a few places with pictures, for what only goes wrong while drawing. All others draw nothing
zip      what only a PC with a graphics card can test of a download: starts through its .bat file, a few places with pictures, ray tracing, old saves. It leaves saves of its own in <results>/made for the next version

What fails is repeated alone, and the report says so. Exit code 1 if something still fails.
All files of the games go to the folder for the results (-userdir), so the saves and settings of the person at this PC stay as they are. The games run with a low priority.
"""
import argparse
import collections
import concurrent.futures
import ctypes
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
options = argparse.ArgumentParser()
options.add_argument('game', type=pathlib.Path)
options.add_argument('out', type=pathlib.Path)
options.add_argument('groups', nargs='?', default='walks+loops+checks+saves+drawn')
options.add_argument('jobs', nargs='?', type=int, default=12)
options.add_argument('old', nargs='?', type=pathlib.Path)
options.add_argument('--part', default='1/1')
options.add_argument('--only', default='')
options.add_argument('--blind', action='store_true')
options = options.parse_args()
GAME, OUT, GROUPS, JOBS, OLD = options.game.resolve(), options.out.resolve(), options.groups.split('+'), options.jobs, options.old
TIMES = ROOT / 'Saved/Round/times.json'         # how long every test took the last time, so that the longest begin first
LIMIT = 600                                     # seconds for one game
DRAWN = (('cell', 'Flat'), ('rise', 'VR'), ('line', 'VR'), ('mist', 'Flat'))
MOST_REPEATS = 8                                # more than that is no matter of load

NORMAL = re.compile(r'LogAutomationTest|DA_Bounce|HLOD|Failed to create graphics pipeline')
BROKEN = re.compile(r'Fatal|Ensure condition|LogStratum: Error|Script Stack')
WARNING = re.compile(r'LogStratum: Warning|Error:')

Run = collections.namedtuple('Run', 'name pawn file part more', defaults=((),))         # one game: report, body, route file, part of it, more arguments
Test = collections.namedtuple('Test', 'group name runs drawn build bat save', defaults=(False, '', False, None))      # one or more runs after each other, save: what it begins with


def folder(test):
    """Games that draw keep a file with what they have drawn. Two of them must not share it: one crashed while reading what the other was writing."""
    return OUT / 'drawn' / test.name if test.drawn else OUT


def lines(file):
    return (TOOLS / file).read_text(encoding='utf-8').splitlines()


def parts(file, mark):
    """Every part of a route file: number, name, sphere it begins at. mark: how its heading begins, '# place' or '# loop'"""
    number, name, sphere = 0, None, None
    for line in lines(file):
        w = line.split()
        if line.startswith(mark):
            name, sphere = w[2], None
            if mark == '# place':
                sphere = None if w[4] == 'the' else w[4]
                yield number + 1, name, sphere
        elif line.startswith('# from'):
            sphere = w[2]
        elif w and w[0] == 'part':
            number += 1
            if mark == '# loop':
                yield number, name, sphere


def at(sphere):
    return (f'-StratumStart={sphere}',) if sphere and sphere != '-' else ()


NO_SAVE, NO_END = '-StratumNoSave', '-StratumNoEnding'


def make_tests(group):
    def simple(file, mark, pawns, prefix, *more, drawn=False, only=None):
        for number, name, sphere in parts(file, mark):
            for pawn in pawns:
                if only is None or (name, pawn) in only:
                    label = f'{prefix}_{pawn}_{name}'
                    yield Test(group, label, (Run(label, pawn, file, number, (*at(sphere), NO_SAVE, *more)),), drawn)

    both = ('Flat', 'VR')
    if group == 'walks':
        yield from simple('strata_route.txt', '# place', both, 'Walk', NO_END)
    elif group == 'drawn':
        yield from simple('strata_route.txt', '# place', both, 'Drawn', NO_END, drawn=True, only=DRAWN)
    elif group == 'loops':
        yield from simple('strata_loops.txt', '# loop', both, 'Loop', NO_END)
    elif group == 'stray':
        yield from simple('strata_stray.txt', '# place', ('Flat',), 'Stray', NO_END)
    elif group == 'checks':
        yield from simple('strata_water.txt', '# loop', both, 'Water', NO_END)
        if 'Shipping' not in program('').name:         # players have no key for marks
            yield from simple('mark_checks.txt', '# loop', both, 'Mark', NO_END)
        yield from simple('hold_checks.txt', '# loop', ('VR',), 'Hold', NO_END)
        yield from simple('touch_checks.txt', '# loop', ('VR',), 'Touch', NO_END)
        yield Test(group, 'Teleport_VR', (Run('Teleport_VR', 'VR', 'teleport_checks.txt', 1, (NO_SAVE, NO_END)),))
        sphere = next(l.split()[2] for l in lines('strata_ending.txt') if l.startswith('# from'))
        for pawn in both:
            yield Test(group, f'Ending_{pawn}', (Run(f'Ending_{pawn}', pawn, 'strata_ending.txt', 1, (*at(sphere), NO_SAVE)),))
    elif group == 'saves':
        for file in sorted(TOOLS.glob('strata_save_*_1.txt')):
            name = file.stem[len('strata_save_'):-2]
            sphere = next((l.split()[2] for l in lines(file.name) if l.startswith('# from')), None)
            slot = f'-StratumSaveSlot=Save_{name}'
            yield Test(group, f'Save_{name}', (Run(f'Save_{name}_1', 'Flat', file.name, 1, (*at(sphere), slot, '-StratumNewGame', NO_END)),
                                               Run(f'Save_{name}_2', 'Flat', f'strata_save_{name}_2.txt', 0, (slot, NO_END))))
    elif group == 'zip':
        yield from simple('strata_route.txt', '# place', both, 'Zip', NO_END, drawn=True, only=DRAWN)
        yield Test(group, 'Zip_Bat', (Run('Zip_Bat', 'Flat', 'strata_route.txt', 1, (NO_SAVE, NO_END)),), True, bat=True)
        yield Test(group, 'Zip_Rays', (Run('Zip_Rays', 'Flat', 'strata_route.txt', 1, (NO_SAVE, NO_END)),), True, 'RayTracing')
        for name in ('dark', 'deep'):           # the two that begin at the start of the game
            yield Test(group, f'Make_{name}', (Run(f'Make_{name}', 'Flat', f'strata_save_{name}_1.txt', 1, (f'-StratumSaveSlot={name}', '-StratumNewGame', NO_END)),), True)
        for save in sorted(OLD.glob('*/*.sav')) if OLD else ():
            name = f'Old_{save.parent.name}_{save.stem}'
            yield Test(group, name, (Run(name, 'Flat', f'strata_save_{save.stem}_2.txt', 0, (f'-StratumSaveSlot={name}', NO_END)),), True, save=save)
    else:
        sys.exit(f'there is no group {group}')


def program(build):
    place = GAME / build / 'Stratum/Binaries/Win64'
    found = [p for p in (place / 'Stratum-Win64-Shipping.exe', place / 'Stratum.exe') if p.exists()]
    if not found:
        sys.exit(f'there is no game in {place}')
    return found[0]


window_lock, windows = threading.Lock(), set()


def play(test, run):
    """One game. Returns what is wrong with it, and its warnings."""
    saved = folder(test) / 'Saved'
    report, log = saved / f'RouteTests/{run.name}.txt', saved / f'Logs/{run.name}.log'
    if test.save:           # again for every try, a test goes on with the save
        (saved / 'SaveGames').mkdir(parents=True, exist_ok=True)
        shutil.copy2(test.save, saved / f'SaveGames/{test.name}.sav')
    for old in (report, log):
        if old.exists():
            old.replace(old.with_name(old.name + '.before'))
    with window_lock:
        slot = next(i for i in range(99) if i not in windows)
        if test.drawn:
            windows.add(slot)
    look = ('-windowed', f'-WinX={2620 + slot % 2 * 1000 + slot // 4 * 60}', f'-WinY={60 + slot // 2 % 2 * 620 + slot // 4 * 60}', '-ResX=960', '-ResY=540', '-ForceRes') if test.drawn else ('-nullrhi', '-StratumRouteShots=0')
    arguments = ['-nohmd', *look, f'-userdir={folder(test).as_posix()}/', f'-StratumPawn={run.pawn}', f'-StratumRoute={run.name}', f'-StratumRoutePart={run.part}', f'-StratumRouteFile=Tools/{run.file}',
                 *run.more, '-UseFixedTimeStep', '-FPS=60', f'-StratumPlaytestName={run.name}', f'-log={run.name}.log', '-nosound', '-unattended', '-nosplash']
    exe = program(test.build)
    if 'Shipping' not in exe.name:
        arguments.insert(0, '/Game/Stratum/Maps/L_Strata')
    wrong = []
    try:
        if test.bat:
            wrong += play_bat(run, report, arguments)
        else:
            game = subprocess.Popen([str(exe), *arguments], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            try:
                code = game.wait(LIMIT)
                if code:
                    wrong.append(f'exit code {code}')
            except subprocess.TimeoutExpired:
                game.kill()
                game.wait()
                wrong.append(f'not done after {LIMIT} s')
    finally:
        with window_lock:
            if test.drawn:
                windows.discard(slot)
    text = report.read_text(encoding='utf-8', errors='replace') if report.exists() else ''
    result = re.search(r'RESULT.*', text)
    if not result:
        wrong.append('no result')
    elif ' 0 failures' not in result[0] or 'strata_route' in run.file and ', 0 m walked' in result[0]:
        wrong.append(result[0])
    wrong += [l.strip() for l in text.splitlines() if ' FAIL ' in l]
    found = [re.sub(r'^(\[[^]]*\])+', '', l) for l in log.read_text(encoding='utf-8', errors='replace').splitlines()] if log.exists() else []
    found = [l for l in found if not NORMAL.search(l)]
    wrong += list(dict.fromkeys(l for l in found if BROKEN.search(l)))[:5]
    return wrong, [l for l in found if WARNING.search(l) and not BROKEN.search(l)]


def play_bat(run, report, arguments):
    """The way a player starts it. The .bat file ends at once, so the game is known by the name of its report only."""
    # One string: cmd takes the outer quotes away, and both the folder and the arguments have spaces in them
    subprocess.run(f'cmd /s /c ""{GAME / "Stratum on screen.bat"}" {subprocess.list2cmdline(a for a in arguments if a != "-nohmd")}"', check=False)
    query = f"Get-CimInstance Win32_Process -Filter \"Name like 'Stratum%'\" | Where-Object {{ $_.CommandLine -like '*-StratumRoute={run.name} *' }}"
    begin = time.time()
    while time.time() - begin < LIMIT:
        time.sleep(3)
        if report.exists() and 'RESULT' in report.read_text(encoding='utf-8', errors='replace'):
            time.sleep(3)
            return []
    subprocess.run(['powershell', '-NoProfile', '-Command', f'{query} | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}'], check=False)
    return [f'not done after {LIMIT} s']


def carry_out(test):
    begin, wrong, warnings = time.time(), [], []
    for run in test.runs:
        more, said = play(test, run)
        wrong += [f'{run.name}: {w}' for w in more]
        warnings += said
        if more:
            break
    return test, wrong, warnings, time.time() - begin


class Load(threading.Thread):
    """How busy the whole PC is, and how much memory stays free"""
    class Memory(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint32), ('load', ctypes.c_uint32), *((n, ctypes.c_uint64) for n in ('total', 'free', 'a', 'b', 'c', 'd', 'e'))]

    def __init__(self):
        super().__init__(daemon=True)
        self.least, self.total, self.begin = None, 0, self.clock()

    @staticmethod
    def clock():
        idle, kernel, user = (ctypes.c_uint64() for _ in range(3))
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        return idle.value, kernel.value + user.value         # the kernel's time has the idle time in it

    def run(self):
        while True:
            memory = self.Memory()
            memory.size = ctypes.sizeof(memory)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
            self.total = memory.total
            self.least = min(memory.free, self.least or memory.free)
            time.sleep(1)

    def __str__(self):
        idle, everything = (b - a for a, b in zip(self.begin, self.clock()))
        return f'{os.cpu_count()} threads, {100 - 100 * idle / max(everything, 1):.0f} % busy, {self.least / 2**30:.1f} of {self.total / 2**30:.0f} GB memory free at the tightest moment'


def main():
    begin, load = time.time(), Load()
    load.start()
    for place in (GAME / 'Stratum', GAME / 'RayTracing/Stratum'):
        if place.is_dir():
            (place / 'Tools').mkdir(exist_ok=True)
            for file in TOOLS.glob('*.txt'):
                shutil.copy2(file, place / 'Tools')
    OUT.mkdir(parents=True, exist_ok=True)
    TIMES.parent.mkdir(parents=True, exist_ok=True)
    times = json.loads(TIMES.read_text()) if TIMES.exists() else {}
    tests = [t for group in GROUPS for t in make_tests(group)]
    if options.blind:
        tests = [t._replace(drawn=False) for t in tests if not t.bat and not t.build]
    tests = [t for t in tests if re.search(options.only, t.name)]
    tests.sort(key=lambda t: -times.get(t.name, 60))
    part, of = map(int, options.part.split('/'))
    tests = tests[part - 1::of]

    bad, second, warnings, good, took = [], [], collections.Counter(), collections.Counter(), collections.Counter()
    with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
        for done in concurrent.futures.as_completed([pool.submit(carry_out, t) for t in tests]):
            test, wrong, said, seconds = done.result()
            warnings.update(said)
            times[test.name] = took[test.name] = round(seconds)
            if wrong:
                bad.append((test, wrong))
                print(f'  {test.name} failed: {wrong[0][:200]}', flush=True)
            else:
                good[test.group] += 1
    if len(bad) <= MOST_REPEATS:
        for test, before in bad[:]:
            _, wrong, _, _ = carry_out(test)
            if not wrong:
                bad.remove((test, before))
                good[test.group] += 1
                second.append((test, before))
    TIMES.write_text(json.dumps(times, indent=0, sort_keys=True))

    strayed = ''
    if any(t.group == 'stray' for t in tests):          # somebody who can't get back to the way is no failure for the game itself
        strayed = subprocess.run([sys.executable, str(TOOLS / 'stray_report.py'), 'Stray', str(OUT / 'Saved')], capture_output=True, text=True, encoding='utf-8').stdout

    everything = collections.Counter(t.group for t in tests)
    for group in everything:
        print(f'{group}: {good[group]} of {everything[group]} ok')
    for test, before in second:
        print(f'only passed when repeated alone: {before[0][:240]}')
    for test, wrong in bad:
        print(f'FAILED {test.name}')
        for w in wrong[:6]:
            print(f'    {w[:260]}')
    if strayed:
        print('wandering: ' + (strayed if ' 0 failures, 0 spots' not in strayed else strayed.splitlines()[0]))
    for text, count in warnings.most_common(10):
        print(f'warning, {count} times: {text[:200]}')
    print(f'{len(tests)} tests in {time.time() - begin:.0f} s, {JOBS} at the same time, {sum(took.values()):.0f} s one after the other. The longest: ' + ', '.join(f'{n} {s:.0f} s' for n, s in took.most_common(3)))
    print(load)
    for test in tests if not bad else ():
        if test.name.startswith('Make_'):
            (OUT / 'made').mkdir(exist_ok=True)
            shutil.copy2(folder(test) / f'Saved/SaveGames/{test.name[5:]}.sav', OUT / 'made')
    sys.exit(1 if bad or strayed and ' 0 failures, 0 spots' not in strayed else 0)


main()
