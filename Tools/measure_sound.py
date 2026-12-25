"""Measures sounds. Plain Python, no packages.

    python Tools/measure_sound.py <volume they were recorded at> <folder> [more folders]    loudness and brightness of recordings from the game
    python Tools/measure_sound.py check [folder] [names]                                    what the generators wrote, Saved/SoundSource without a folder

The check knows what nobody hears in a table: clicks at the seam of a loop, cut tails, a wave that is off center, sounds that are
almost only below 40 Hz, and members of a family that are much louder than the others. The last column says what is wrong.
Loudness is LUFS (ITU-R BS.1770), `most` is the loudest 0.4 s. `small` is how many dB of it a headset without deep tones leaves out.
"""
import array
import math
import multiprocessing
import os
import pathlib
import re
import sys
import wave

SOURCE = pathlib.Path(__file__).resolve().parent.parent / 'Saved' / 'SoundSource'


def db(value):
    return 20 * math.log10(max(value, 1e-6))


def rms(values):
    return math.sqrt(sum(v * v for v in values) / max(1, len(values)))


def read(path):
    """(rate, channels), values from -1 to 1"""
    with wave.open(str(path)) as f:
        rate, channels = f.getframerate(), f.getnchannels()
        data = array.array('h', f.readframes(f.getnframes()))
    return rate, [[v / 32768 for v in data[c::channels]] for c in range(channels)]


# --- Recordings ------------------------------------------------------------------

def recordings(volume, folders):
    print(f"{'recording':28} {'loud dB':>8} {'peak dB':>8} {'<300 Hz':>8} {'>2 kHz':>8} {'L-R dB':>7}   loudness every 0.5 s")
    for path in sorted(p for folder in folders for p in pathlib.Path(folder).glob('*.wav')):
        rate, sides = read(path)
        left = [v / volume for v in sides[0]]
        right = [v / volume for v in sides[1]] if len(sides) > 1 else left
        mono = [(a + b) / 2 for a, b in zip(left, right)]
        low, high, a, b, x, y = [], [], 1 - math.exp(-math.tau * 300 / rate), 1 - math.exp(-math.tau * 2000 / rate), 0.0, 0.0
        for v in mono:
            x += a * (v - x)
            y += b * (v - y)
            low.append(x)
            high.append(v - y)
        step = rate // 2
        parts = ' '.join(f'{db(rms(mono[i:i + step])):4.0f}' for i in range(0, len(mono) - step + 1, step))
        print(f'{path.stem:28} {db(rms(mono)):8.1f} {db(max(map(abs, mono), default=0)):8.1f} {db(rms(low)):8.1f} {db(rms(high)):8.1f} {db(rms(left)) - db(rms(right)):7.1f}   {parts}')


# --- What the generators wrote -----------------------------------------------------

def filtered(x, b, a):
    out, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
    for v in x:
        y = b[0] * v + b[1] * x1 + b[2] * x2 - a[0] * y1 - a[1] * y2
        x2, x1, y2, y1 = x1, v, y1, y
        out.append(y)
    return out


def cut(x, kind, frequency, rate):
    """24 dB per octave, 'low' keeps what is below, 'high' what is above."""
    for q in (0.5412, 1.3066):
        w = math.tau * frequency / rate
        s, c = math.sin(w) / (2 * q), math.cos(w)
        n, m = 1 + s, 1 - c if kind == 'low' else 1 + c
        x = filtered(x, (m / 2 / n, (m if kind == 'low' else -m) / n, m / 2 / n), (-2 * c / n, (1 - s) / n))
    return x


def loudness(sides, rate):
    """(all of it, loudest 0.4 s) in LUFS. The filter values are those of the standard for 48 kHz."""
    heard = [filtered(filtered(x, (1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, 0.73248077421585)), (1.0, -2.0, 1.0), (-1.99004745483398, 0.99007225036621)) for x in sides]
    size, n = len(heard[0]), int(0.4 * rate)
    blocks = [sum(math.sumprod(x[i:i + n], x[i:i + n]) / min(n, size) for x in heard) for i in range(0, max(size - n, 0) + 1, rate // 10)]

    def lufs(power):
        return 10 * math.log10(max(power, 1e-12)) - 0.691

    loud = [b for b in blocks if lufs(b) > -70] or blocks
    gate = lufs(sum(loud) / len(loud)) - 10
    loud = [b for b in loud if lufs(b) > gate] or loud
    return lufs(sum(loud) / len(loud)), lufs(max(blocks))


def check(path):
    rate, sides = read(path)
    x = sides[0]
    name, n, peak = path.stem, len(x), max(max(map(abs, s)) for s in sides)
    whole, most = loudness(sides, rate)
    power = math.sumprod(x, x)
    row = dict(name=name, seconds=n / rate, peak=db(peak), lufs=whole, most=most, dc=100 * abs(sum(x) / n), small=most - loudness([cut(s, 'high', 130, rate) for s in sides], rate)[1],
               low=100 * rms(cut(x, 'low', 40, rate)) ** 2 * n / power, high=100 * rms(cut(x, 'high', 8000, rate)) ** 2 * n / power, wrong=[])
    if name.endswith('_Loop'):
        steps = sorted(abs(b - a) for a, b in zip(x, x[1:]))
        half = rate // 2
        row['a'] = abs(x[0] - x[-1]) / max(steps[int(0.999 * n)], 1e-9)
        row['b'] = db(rms(x[:half])) - db(rms(x[-half:]))
        if row['a'] > 1.5:
            row['wrong'].append('click at the seam')
    else:
        tail = x[-int(0.06 * rate):-int(0.03 * rate)]
        row['a'], row['b'] = 100 * abs(x[0]) / peak, db(rms(tail))
        if row['a'] > 3:
            row['wrong'].append('click at the start')
        # What is shorter than 0.6 s is dry and may end sooner
        if row['b'] > (-30 if n < 0.6 * rate else -36):
            row['wrong'].append('tail cut off')
    for found, text in ((row['dc'] > 0.08, 'off center'), (row['low'] > 40, 'almost only below 40 Hz'), (row['small'] > 11, 'gone without deep tones'), (peak > 0.98, 'too loud')):
        if found:
            row['wrong'].append(text)
    return row


def checks(folder, names):
    files = [p for p in sorted(folder.glob('*.wav')) if not names or p.stem in names]
    if not files:
        sys.exit(f'No such sounds in {folder}')
    with multiprocessing.Pool(max(1, min(len(files), (os.cpu_count() or 2) - 2))) as pool:
        rows = pool.map(check, files, chunksize=1)
    families = {}
    for row in rows:
        families.setdefault(re.sub(r'_\d+$', '', row['name']), []).append(row)
    for family in families.values():
        middle = sorted(r['most'] for r in family)[len(family) // 2]
        for row in family:
            if abs(row['most'] - middle) > 3:
                row['wrong'].append(f'{row["most"] - middle:+.0f} dB from its family')
    for loops, title in ((True, f"{'loops':20} {'s':>6} {'peak':>6} {'LUFS':>6} {'most':>6} {'DC %':>6} {'small':>6} {'<40 %':>6} {'>8k %':>6} {'seam':>6} {'dB':>6}"),
                         (False, f"{'single':20} {'s':>6} {'peak':>6} {'LUFS':>6} {'most':>6} {'DC %':>6} {'small':>6} {'<40 %':>6} {'>8k %':>6} {'start':>6} {'tail':>6}")):
        print(title)
        for r in rows:
            if r['name'].endswith('_Loop') == loops:
                print(f"{r['name']:20} {r['seconds']:6.1f} {r['peak']:6.1f} {r['lufs']:6.1f} {r['most']:6.1f} {r['dc']:6.2f} {r['small']:6.1f} {r['low']:6.1f} {r['high']:6.2f} {r['a']:6.2f} {r['b']:6.1f}   {', '.join(r['wrong'])}")


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        given = sys.argv[2:]
        folder = pathlib.Path(given.pop(0)) if given and os.path.isdir(given[0]) else SOURCE
        checks(folder, given)
    elif len(sys.argv) > 2:
        recordings(float(sys.argv[1]), sys.argv[2:])
    else:
        sys.exit(__doc__)
