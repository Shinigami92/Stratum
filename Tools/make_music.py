"""Generates the music of the game as 16-bit stereo 48 kHz files in Saved/SoundSource. Plain Python, no packages.

    python Tools/make_music.py                  all pieces, one to two minutes
    python Tools/make_music.py Music_Ring       only this one

All pieces are our own and share one motif of four notes: up a third, back down a step, then a long fall of a fourth or fifth.
Music_Planet has it in D minor with low brass and turns to major only at the very end. Music_Ring has it in D major, high and quiet.
Music_Name has it once, for the 11 seconds in which the name of the game stands in the dark, and stays open at the end.
A piece is a list of bars with their chords and a list of notes, see PIECES. Then run Tools/Editor/build_sounds.py in the editor.
"""
import array
import math
import multiprocessing
import os
import random
import sys
import time
import wave

import make_sounds
from make_sounds import drift, smooth
from make_sounds_strata import hall

PROCESSES = 4
RATE = 24000            # everything is made at half the rate: there is nothing above 9 kHz, and it takes half the time
STEP = 128              # samples between two updates of loudness and pitch
RAMP = [k / STEP for k in range(STEP)]
SIZE = 8192             # samples of one wave in its table
TURN = 1 << 26          # one wave in steps of the phase. Small enough that Python counts fast

NAMES = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'Bb': 10, 'B': 11}


def hertz(note):
    return 440.0 * 2.0 ** ((NAMES[note[:-1]] + 12 * int(note[-1]) - 57) / 12.0)


# --- Instruments ---------------------------------------------------------------

# How loud a partial is: (number of the partial, its frequency in Hz)
COLORS = {
    'bass': lambda h, f: h ** -1.2 / (1.0 + (f / 210.0) ** 2),
    'pad': lambda h, f: h ** -1.0 / (1.0 + (f / 950.0) ** 2),
    'light': lambda h, f: h ** -1.1 / (1.0 + (f / 1900.0) ** 2),
    'brass': lambda h, f: h ** -0.7 / (1.0 + (f / 430.0) ** 2.4),
    # What a brass tone gets on top when it is played louder
    'blare': lambda h, f: h ** -0.3 * math.exp(-(math.log(f / 950.0) / 0.62) ** 2) if h > 1 else 0.0,
    'lead': lambda h, f: h ** -2.0 / (1.0 + (f / 2600.0) ** 2),
}
WAVES = {}


def wave_of(color, note):
    """One wave as a table, average loudness 1."""
    key = color, note
    if key not in WAVES:
        f, r = hertz(note), random.Random(f'{color} {note}')
        table = [0.0] * SIZE
        aligned = color in ('brass', 'blare')       # the partials of a brass tone start together, those of many strings do not
        for h in range(1, min(28, int(8500.0 / f)) + 1):
            amount, phase = COLORS[color](h, h * f), r.uniform(-0.5, 0.5) if aligned else r.uniform(0.0, math.tau)
            if amount > 0.0003:
                step = math.tau * h / SIZE
                table = [v + amount * math.sin(phase + step * i) for i, v in enumerate(table)]
        gain = 1.0 / math.sqrt(math.sumprod(table, table) / len(table))
        WAVES[key] = [v * gain for v in table]
    return WAVES[key]


def sing(out, start, seconds, note, color, level, pan, r, cents=4.0, vibrato=0.0, scoop=0.0):
    """One voice. `level` is a function of the time in this note, `pan` goes from -1 to 1, `cents` is how far the pitch wanders."""
    table, f = wave_of(color, note), hertz(note)
    left, right = out
    first = max(int(start * RATE), 0)
    count = min(int(seconds * RATE), len(left) - first) // STEP
    wander, offset = drift(seconds, r, 0.4, -cents, cents), r.uniform(-cents, cents)
    phase, a, shift, mask, ramp = r.randrange(TURN), level(0.0), (TURN // SIZE).bit_length() - 1, SIZE - 1, RAMP
    to_left, to_right = math.cos((pan + 1.0) * math.pi / 4.0), math.sin((pan + 1.0) * math.pi / 4.0)
    for k in range(count):
        t = k * STEP / RATE
        bend = offset + wander(t) - scoop * math.exp(-t * 9.0) + vibrato * smooth((t - 0.7) / 1.2) * math.sin(math.tau * 4.9 * t)
        step = int(f * 2.0 ** (bend / 1200.0) / RATE * TURN)
        b = level(t + STEP / RATE)
        if a > 0.0 or b > 0.0:
            d, i, j = b - a, first + k * STEP, first + (k + 1) * STEP
            x = [table[(q >> shift) & mask] * (a + d * u) for q, u in zip(range(phase, phase + STEP * step, step), ramp)]
            left[i:j] = [o + v * to_left for o, v in zip(left[i:j], x)]
            right[i:j] = [o + v * to_right for o, v in zip(right[i:j], x)]
        phase = (phase + STEP * step) % TURN
        a = b


def swell(seconds, attack, release, level):
    """In and out without an edge."""
    return lambda t: level * smooth(t / attack) * smooth((seconds - t) / release)


def pad(out, r, start, seconds, note, level, color, attack, release):
    """Four players in a wide row, none of them quite together."""
    long = seconds + release * 0.75
    for pan in (-0.85, -0.3, 0.3, 0.85):
        late = r.uniform(0.0, 0.25)
        breath = drift(long, r, 0.5, 0.78, 1.0)
        shape = swell(long - late, attack * r.uniform(0.9, 1.15), release, level)
        sing(out, start + late, long - late, note, color, lambda t: shape(t) * breath(t), pan + r.uniform(-0.1, 0.1), r, 5.0)


def horn(out, r, start, seconds, note, level, players=3):
    """Low brass: begins soft, opens up in the middle of the note, gets brighter with its loudness."""
    long = seconds + 0.9
    for k in range(players):
        pan, late, own = (-0.35, 0.1, 0.42)[k % 3], r.uniform(0.0, 0.05), r.uniform(0.85, 1.0)

        def shape(t):
            open_up = 0.74 + 0.26 * math.sin(math.pi * min(t / long, 1.0)) ** 0.8
            return own * smooth(t / 0.42) * open_up * smooth((long - t) / 1.15)

        state = r.getstate()
        sing(out, start + late, long, note, 'brass', lambda t: level * shape(t), pan, r, 3.5, 2.0, 14.0)
        r.setstate(state)       # the same player, so the same pitch and phase
        sing(out, start + late, long, note, 'blare', lambda t: 0.5 * level * (shape(t) * min(level * 5.5, 1.0)) ** 2.2, pan, r, 3.5, 2.0, 14.0)


def lead(out, r, start, seconds, note, level):
    """High strings, more air than bow."""
    long = seconds + 1.6
    for pan in (-0.5, 0.05, 0.55):
        shape = swell(long, 0.75, 1.9, level * r.uniform(0.85, 1.0))
        sing(out, start + r.uniform(0.0, 0.08), long, note, 'lead', shape, pan, r, 4.0, 7.0, 8.0)


def breath(out, r, start, seconds, note, level, attack, release):
    """Air that has a pitch: noise through one narrow resonance. The wind of the game, tuned."""
    long = seconds + release * 0.75
    count, f = int(long * RATE), hertz(note)
    for side in out:
        radius = math.exp(-6.908 / (0.9 * RATE))
        c1, c2 = 2.0 * radius * math.cos(math.tau * f / RATE), -radius * radius
        gain, y1, y2 = 0.02 * math.sin(math.tau * f / RATE), 0.0, 0.0
        shape = swell(long, attack, release, level)
        first, rnd = int(start * RATE), r.random
        for at in range(0, min(count, len(side) - first), STEP):
            a, b = shape(at / RATE), shape((at + STEP) / RATE)
            for i in range(first + at, min(first + at + STEP, len(side))):
                y = gain * (rnd() - 0.5) + c1 * y1 + c2 * y2
                y2, y1 = y1, y
                side[i] += y * (a + (b - a) * (i - first - at) / STEP)


# --- Scores ----------------------------------------------------------------------

# Bars: (seconds, bass notes, pad notes, notes of the air, loudness of the bar).
# Notes: (instrument, bar, beat, beats, note, loudness). A bar has 4 beats and stretches with its seconds.
MOTIF = ((0, 2.0), (2.0, 1.0), (3.0, 1.0), (4.0, 3.6))


def phrase(instrument, bar, notes, level, last=3.6):
    """The motif: two long bars, `notes` are its four tones."""
    return [(instrument, bar + int(at // 4), at % 4, last if k == 3 else beats, note, level * (0.94, 0.9, 1.0, 0.96)[k]) for k, ((at, beats), note) in enumerate(zip(MOTIF, notes))]


PLANET = {
    'color': 'pad', 'attack': 2.9, 'release': 4.4, 'end': 11.5, 'echo': 8.0, 'bright': 2300.0, 'wet': 0.62, 'loud': 0.155, 'peak': 0.63, 'bass': 0.125,
    'bars': [
        (6.4, ('D2',), (), ('D5', 'A5'), 0.2),
        (6.0, ('D2', 'A2'), ('D3', 'A3', 'E4'), ('D5', 'A5'), 0.26),
        (6.0, ('D2', 'A2'), ('A3', 'D4', 'E4'), ('E5',), 0.32),
        (6.0, ('A1',), ('F3', 'C4', 'D4'), ('D5',), 0.38),
        (5.9, ('F2', 'C3'), ('A3', 'C4', 'G4'), ('G5',), 0.45),
        (5.9, ('E2', 'C3'), ('G3', 'C4', 'D4'), ('D5',), 0.5),
        (5.8, ('D2', 'A2'), ('A3', 'C4', 'F4'), ('A5',), 0.55),
        (5.8, ('G1', 'G2'), ('D4', 'F4', 'A4'), ('A5',), 0.6),
        (5.7, ('Bb1', 'F2'), ('D4', 'F4', 'A4'), ('F5',), 0.68),
        (5.7, ('A1', 'F2'), ('C4', 'F4', 'G4'), ('G5',), 0.76),
        (5.6, ('G1', 'D2'), ('Bb3', 'D4', 'F4', 'A4'), ('A5',), 0.88),
        (5.6, ('C2', 'G2'), ('G3', 'D4', 'E4', 'G4'), ('D5', 'G5'), 1.0),
        (5.8, ('F1', 'F2', 'C3'), ('A3', 'C4', 'F4', 'A4', 'C5'), ('F5', 'C6'), 1.2),
        (6.0, ('Bb1', 'F2'), ('Bb3', 'D4', 'F4', 'A4', 'C5'), ('F5', 'A5'), 1.1),
        (6.1, ('D2', 'A2'), ('A3', 'C4', 'F4'), ('E5',), 0.72),
        (6.3, ('G1', 'G2'), ('Bb3', 'D4', 'F4'), ('D5',), 0.56),
        (6.6, ('D2', 'A2'), ('A3', 'D4', 'E4'), ('A5',), 0.45),
        (6.8, ('D2', 'A2'), ('A3', 'D4', 'F#4'), ('E5', 'A5'), 0.38),
    ],
    'notes': (
        phrase('horn', 2, ('D3', 'F3', 'E3', 'A2'), 0.066)
        + phrase('horn', 4, ('F3', 'A3', 'G3', 'C3'), 0.08)
        + phrase('horn', 6, ('D3', 'F3', 'E3', 'D3'), 0.088) + phrase('horn', 6, ('D4', 'F4', 'E4', 'A3'), 0.07)
        + phrase('horn', 8, ('Bb3', 'D4', 'C4', 'F3'), 0.11)
        # The first time that it does not fall
        + [('horn', 10, 0, 2, 'D4', 0.13), ('horn', 10, 2, 1, 'F4', 0.135), ('horn', 10, 3, 1, 'G4', 0.145), ('horn', 11, 0, 2.4, 'G4', 0.15), ('horn', 11, 2.4, 1.6, 'E4', 0.15),
           ('horn', 10, 0, 4, 'G2', 0.1), ('horn', 11, 0, 4, 'C3', 0.125), ('lead', 11, 0, 4, 'G5', 0.05)]
        + phrase('horn', 12, ('A3', 'C4', 'Bb3', 'F3'), 0.19) + phrase('horn', 12, ('A4', 'C5', 'Bb4', 'F4'), 0.115) + phrase('lead', 12, ('A5', 'C6', 'Bb5', 'F5'), 0.08)
        + [('horn', 12, 0, 4, 'F2', 0.15), ('horn', 13, 0, 3.6, 'Bb2', 0.13)]
        + phrase('horn', 14, ('D4', 'F4', 'E4', 'G3'), 0.09) + phrase('lead', 14, ('D5', 'F5', 'E5', 'G4'), 0.03)
        + phrase('horn', 16, ('D3', 'F#3', 'E3', 'A2'), 0.066, 3.2)
    ),
}

RING = {
    'color': 'light', 'attack': 2.2, 'release': 3.6, 'end': 12.0, 'echo': 7.0, 'bright': 4200.0, 'wet': 0.7, 'loud': 0.075, 'peak': 0.5, 'bass': 0.085,
    'bars': [
        (4.6, (), ('A4', 'E5'), ('D5', 'A5', 'E6'), 0.32),
        (5.0, ('D3',), ('A3', 'E4', 'A4'), ('D6',), 0.42),
        (5.0, ('G2',), ('B3', 'D4', 'F#4'), ('A5',), 0.52),
        (5.0, ('F#2',), ('A3', 'D4', 'A4'), ('D6',), 0.64),
        (5.0, ('E2', 'E3'), ('G3', 'B3', 'D4', 'F#4'), ('B5',), 0.76),
        (5.0, ('B2',), ('D4', 'F#4', 'A4'), ('F#5', 'C#6'), 0.9),
        (5.2, ('G2', 'D3'), ('B3', 'D4', 'F#4', 'A4'), ('A5', 'D6'), 1.0),
        (5.4, ('A2', 'E3'), ('B3', 'D4', 'E4', 'A4'), ('E6',), 0.76),
        (6.2, ('D2', 'D3', 'A3'), ('D4', 'E4', 'F#4', 'A4'), ('D6', 'A6'), 0.56),
    ],
    'notes': (
        phrase('lead', 1, ('D5', 'F#5', 'E5', 'A4'), 0.075)
        + phrase('lead', 3, ('F#5', 'A5', 'G5', 'D5'), 0.095) + phrase('horn', 3, ('D3', 'F#3', 'E3', 'B2'), 0.04)
        + phrase('lead', 5, ('B4', 'D5', 'C#5', 'F#4'), 0.13) + phrase('lead', 5, ('B5', 'D6', 'C#6', 'F#5'), 0.05) + phrase('horn', 5, ('B3', 'D4', 'C#4', 'F#3'), 0.05)
        + phrase('lead', 7, ('D5', 'F#5', 'E5', 'A4'), 0.08, 3.0)
    ),
}

# The first note comes 2.6 s after the start, right after the lowest line of the name has come on. The fall lies under the whole name, and the last chord leads nowhere yet
NAME = {
    'color': 'pad', 'attack': 1.7, 'release': 2.6, 'end': 5.8, 'echo': 6.5, 'bright': 2300.0, 'wet': 0.66, 'loud': 0.1, 'peak': 0.6, 'bass': 0.12,
    'bars': [
        (2.6, ('D2',), (), ('D5', 'A5'), 0.55),
        (3.2, ('D2', 'A2'), ('D3', 'A3', 'E4'), ('A5',), 0.82),
        (3.4, ('Bb1', 'F2'), ('Bb3', 'D4', 'F4', 'A4'), ('D5', 'F5'), 1.0),
    ],
    'notes': (
        phrase('horn', 1, ('D3', 'F3', 'E3', 'A2'), 0.12) + phrase('horn', 1, ('D4', 'F4', 'E4', 'A3'), 0.085) + phrase('lead', 1, ('D5', 'F5', 'E5', 'A4'), 0.045)
        + [('horn', 2, 0, 3.4, 'Bb2', 0.08)]
    ),
}

PIECES = {'Music_Planet': PLANET, 'Music_Ring': RING, 'Music_Name': NAME}
LAYERS = ('pad 0', 'horn', 'pad 1', 'bass', 'air', 'lead')


def play(job):
    """One layer of a piece, dry, as (left, right)."""
    name, layer = job
    piece, r = PIECES[name], random.Random(f'Stratum {name} {layer}')
    starts = [sum(bar[0] for bar in piece['bars'][:k]) for k in range(len(piece['bars']) + 1)]
    count = int((starts[-1] + piece['end']) * RATE)
    out = [0.0] * count, [0.0] * count
    for k, (seconds, bass, chord, air, level) in enumerate(piece['bars']):
        attack, release = piece['attack'], piece['release'] * (2.2 if k == len(piece['bars']) - 1 else 1.0)
        if layer == 'bass':
            # A note that stays is not played again
            for note in bass:
                if k > 0 and note in piece['bars'][k - 1][1]:
                    continue
                bars = 1
                while k + bars < len(piece['bars']) and note in piece['bars'][k + bars][1]:
                    bars += 1
                length = sum(bar[0] for bar in piece['bars'][k:k + bars])
                strength = [bar[4] for bar in piece['bars'][k:k + bars]]
                long, begin = length + 3.0, 5.0 if k == 0 else 1.5

                def shape(t):
                    x = min(t / length * bars, bars - 1.0)
                    i = int(x)
                    f = smooth(x - i)
                    return piece['bass'] * (strength[i] * (1.0 - f) + strength[min(i + 1, bars - 1)] * f) * smooth(t / begin) * smooth((long - t) / 3.6)

                for pan in (-0.25, 0.25):
                    sing(out, starts[k], long, note, 'bass', shape, pan, r, 2.5)
        elif layer.startswith('pad'):
            for i, note in enumerate(chord):
                if i % 2 == int(layer[-1]):
                    # High notes carry further
                    loud = 0.078 * level * min((330.0 / hertz(note)) ** 0.4, 1.2)
                    pad(out, r, starts[k] + 0.12 * i, seconds, note, loud, piece['color'], attack, release)
                    if level > 0.8 and piece['color'] != 'light':       # where it gets large, it also opens up
                        pad(out, r, starts[k] + 0.12 * i, seconds, note, loud * 1.2 * (level - 0.6), 'light', attack, release)
        elif layer == 'air':
            for note in air:
                breath(out, r, starts[k], seconds, note, 0.17 * level, 3.4 if k else 5.0, release)
    for instrument, bar, beat, beats, note, level in piece['notes']:
        if instrument == layer:
            length = piece['bars'][bar][0] / 4.0
            start = starts[bar] + beat * length + r.uniform(-0.03, 0.03)
            (horn if layer == 'horn' else lead)(out, r, start, beats * length, note, level)
    return layer, array.array('f', out[0]), array.array('f', out[1])


# --- Room and writing ----------------------------------------------------------------

# Every second sample of the finished file lies between two of ours. A windowed sinc finds its value.
TAPS = 32
BETWEEN = [math.sin(math.pi * (k - TAPS / 2 + 0.5)) / (math.pi * (k - TAPS / 2 + 0.5)) * (0.54 + 0.46 * math.cos(math.tau * (k - TAPS / 2 + 0.5) / TAPS)) for k in range(TAPS)]


def doubled(x):
    """From 24 to 48 kHz."""
    padded = [0.0] * (TAPS // 2 - 1) + list(x) + [0.0] * (TAPS // 2)
    out = [0.0] * (2 * len(x))
    out[0::2] = x
    out[1::2] = [math.sumprod(BETWEEN, padded[i:i + TAPS]) for i in range(len(x))]
    return array.array('f', out)


def finish(job):
    """Mixes the layers of a piece, puts them into their room and writes the file."""
    name, layers = job
    piece = PIECES[name]
    dry_left, dry_right = ([sum(v) for v in zip(*(layer[side] for layer in layers))] for side in (1, 2))
    # The echo comes a moment later than the players, from all sides
    late = int(0.045 * RATE)
    send = [0.0] * late + [(a + b) * 0.5 for a, b in zip(dry_left, dry_right)][:-late]
    echo = hall(send, piece['echo'], 1.55, piece['bright'], 16, RATE)
    level = math.sqrt(math.sumprod(dry_left, dry_left) / math.sumprod(echo[0], echo[0])) * piece['wet']
    sides = []
    for dry, wet in zip((dry_left, dry_right), echo):
        x = [v + w * level for v, w in zip(dry, wet)]
        # Nothing below 28 Hz. The filter of make_sounds counts in its own rate
        sides.append(make_sounds.filtered(x, 'high', 28.0 * make_sounds.RATE / RATE))
    # The loudest three seconds get the loudness of the piece, single peaks above it are rounded off
    window = 3 * RATE
    loudest = max(math.sqrt((math.sumprod(sides[0][i:i + window], sides[0][i:i + window]) + math.sumprod(sides[1][i:i + window], sides[1][i:i + window])) / (2 * window))
                  for i in range(0, len(send) - window, window // 3))
    gain, peak = piece['loud'] / loudest, piece['peak']
    end = len(send) / RATE
    left, right = (doubled([peak * math.tanh(v * gain / peak) * smooth((end - i / RATE) / 5.0) for i, v in enumerate(x)]) for x in sides)
    write(name, left, right)
    return name, end, max(max(left), -min(left), max(right), -min(right))


def write(name, left, right):
    data = array.array('h', bytes(4 * len(left)))
    r = random.Random(name)
    for side, x in enumerate((left, right)):
        # A little noise below the last bit, so that the long quiet end fades without steps
        data[side::2] = array.array('h', (round(v * 32767 + r.random() - r.random()) for v in x))
    if sys.byteorder == 'big':
        data.byteswap()
    with wave.open(os.path.join(make_sounds.OUT, f'{name}.wav'), 'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(2 * RATE)
        f.writeframes(data.tobytes())


def main():
    chosen = sys.argv[1:] or list(PIECES)
    unknown = [n for n in chosen if n not in PIECES]
    if unknown:
        sys.exit(f'Unknown: {", ".join(unknown)}. Known: {", ".join(PIECES)}')
    os.makedirs(make_sounds.OUT, exist_ok=True)
    begin = time.time()
    with multiprocessing.Pool(PROCESSES) as pool:
        layers = pool.map(play, [(name, layer) for name in chosen for layer in LAYERS], chunksize=1)
        jobs = [(name, layers[k * len(LAYERS):(k + 1) * len(LAYERS)]) for k, name in enumerate(chosen)]
        for name, own in jobs:
            print(f'{name}, before mixing: ' + ', '.join(f'{layer} {20 * math.log10(max(math.sqrt(math.sumprod(x, x) / len(x)), 1e-6)):.1f} dB' for layer, x, _ in own), flush=True)
        for name, seconds, peak in pool.imap(finish, jobs):
            print(f'{name:14s} {seconds:6.1f} s   peak {20 * math.log10(peak):5.1f} dB', flush=True)
    print(f'{len(chosen)} pieces in {time.time() - begin:.0f} s: {make_sounds.OUT}')


if __name__ == '__main__':
    main()
