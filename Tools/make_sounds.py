"""Generates all sounds of the game as 16-bit mono 48 kHz files in Saved/SoundSource. Plain Python, no packages.

    python Tools/make_sounds.py              all sounds
    python Tools/make_sounds.py Drip Lever   only these

Everything is made from filtered noise and damped resonances whose frequencies do not line up into chords, so nothing beeps.
Loops are crossfaded with their own continuation, so they have no seam. Then run Tools/Editor/build_sounds.py in the editor.
"""
import array
import math
import multiprocessing
import os
import random
import sys
import time
import wave

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'SoundSource')
STEP = 64       # samples between two updates of a moving filter


# --- Building blocks ---------------------------------------------------------

def samples(seconds):
    return int(seconds * RATE)


def noise(seconds, r):
    rnd = r.random
    return [rnd() * 2.0 - 1.0 for _ in range(samples(seconds))]


def drift(seconds, r, rate, low, high):
    """Slow random movement between two values, about `rate` changes per second. Returns a function of time."""
    points = [r.uniform(low, high) for _ in range(int(seconds * rate) + 4)]

    def at(t):
        x = t * rate
        i = min(int(x), len(points) - 2)
        f = min(x - i, 1.0)
        f = f * f * (3.0 - 2.0 * f)
        return points[i] + (points[i + 1] - points[i]) * f
    return at


def filtered(x, kind, frequency, q=0.7):
    """State variable filter: 'low', 'band' or 'high'. `frequency` is a number or a function of time."""
    out = [0.0] * len(x)
    a = b = 0.0
    k = 1.0 / q
    moving = callable(frequency)
    g = a1 = a2 = a3 = 0.0
    for start in range(0, len(x), STEP if moving else len(x) or 1):
        f = frequency(start / RATE) if moving else frequency
        g = math.tan(math.pi * min(f, 0.45 * RATE) / RATE)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        for i in range(start, min(start + STEP, len(x)) if moving else len(x)):
            v = x[i]
            v3 = v - b
            v1 = a1 * a + a2 * v3
            v2 = b + a2 * a + a3 * v3
            a = 2.0 * v1 - a
            b = 2.0 * v2 - b
            out[i] = v2 if kind == 'low' else k * v1 if kind == 'band' else v - k * v1 - v2
    return out


def modes(x, partials):
    """Sends a signal through damped resonances: (frequency, loudness, seconds until it is 60 dB quieter)."""
    out = [0.0] * len(x)
    for f, amount, decay in partials:
        radius = math.exp(-6.908 / (decay * RATE))
        c1, c2 = 2.0 * radius * math.cos(math.tau * f / RATE), -radius * radius
        scale = amount * math.sin(math.tau * f / RATE)
        y1 = y2 = 0.0
        for i, v in enumerate(x):
            y = scale * v + c1 * y1 + c2 * y2
            y2 = y1
            y1 = y
            out[i] += y
    return out


def strike(seconds, partials, r, hardness=0.002, at=0.0):
    """Hits a body once. A soft hit (large `hardness`, in seconds) leaves out the high tones."""
    x = [0.0] * samples(seconds)
    start, length = samples(at), max(samples(hardness), 2)
    for i in range(min(length, len(x) - start)):
        x[start + i] = math.sin(math.pi * (i + 0.5) / length) * (1.0 + 0.3 * (r.random() - 0.5)) * 60.0 / length
    return modes(x, partials)


def thump(seconds, f0, f1, decay, at=0.0):
    """A dull knock that drops in pitch."""
    x = [0.0] * samples(seconds)
    start, phase = samples(at), 0.0
    for i in range(start, len(x)):
        t = (i - start) / RATE
        phase += math.tau * (f1 + (f0 - f1) * math.exp(-t * 30.0)) / RATE
        x[i] = math.sin(phase) * math.exp(-6.908 * t / decay) * min(t * 700.0, 1.0)
    return x


def burst(seconds, r, kind, frequency, q, decay, at=0.0, attack=0.001):
    """A short piece of noise."""
    x = [0.0] * samples(seconds)
    start = samples(at)
    for i in range(start, len(x)):
        t = (i - start) / RATE
        level = min(t / attack, 1.0) * math.exp(-6.908 * t / decay)
        if t > attack and level < 0.0005:
            break
        x[i] = (r.random() * 2.0 - 1.0) * level
    return filtered(x, kind, frequency, q)


def hump(seconds, r, low, high, center, width):
    """Noise that swells and fades, for cloth and scraping."""
    x = noise(seconds, r)
    for i in range(len(x)):
        d = (i / RATE - center) / width
        x[i] *= math.exp(-d * d) if abs(d) < 4.0 else 0.0
    return filtered(filtered(x, 'high', low), 'low', high)


def mix(*parts):
    """Adds (signal, level) pairs."""
    out = [0.0] * max(len(x) for x, _ in parts)
    for x, level in parts:
        for i, v in enumerate(x):
            out[i] += v * level
    return out


def scaled(x, level):
    """`level` is a function of time."""
    out = [0.0] * len(x)
    for start in range(0, len(x), STEP):
        a, b = level(start / RATE), level((start + STEP) / RATE)
        for i in range(start, min(start + STEP, len(x))):
            out[i] = x[i] * (a + (b - a) * (i - start) / STEP)
    return out


def space(x, seconds, size=1.0, dark=0.35, wet=0.3):
    """Echo of a large room. `dark` from 0 to 1 is how fast the high tones disappear."""
    total = [0.0] * len(x)
    for delay in (0.0431, 0.0533, 0.0617, 0.0719):
        n = samples(delay * size)
        gain = 10.0 ** (-3.0 * delay * size / seconds)
        line, low, at = [0.0] * n, 0.0, 0
        for i, v in enumerate(x):
            y = line[at]
            low += (y - low) * (1.0 - dark)
            line[at] = v + low * gain
            at = at + 1 if at + 1 < n else 0
            total[i] += y
    for delay in (0.0127, 0.0041):
        n = samples(delay)
        line, at = [0.0] * n, 0
        for i, v in enumerate(total):
            y = line[at]
            w = v + 0.6 * y
            line[at] = w
            at = at + 1 if at + 1 < n else 0
            total[i] = y - 0.6 * w
    return mix((x, 1.0), (total, wet))


def tones(seconds, partials):
    """Steady tones (frequency, loudness), each with a whole number of waves, so they repeat without a seam and need no crossfade."""
    out = [0.0] * samples(seconds)
    for f, amount in partials:
        f = round(f * seconds) / seconds
        c, y1, y2 = 2.0 * math.cos(math.tau * f / RATE), -amount * math.sin(math.tau * f / RATE), 0.0
        y1, y2 = 0.0, y1        # starts at sin(0)
        for i in range(len(out)):
            out[i] += y1
            y1, y2 = c * y1 - y2, y1
    return out


FADE = 1.5      # seconds of continuation that every loop is generated with


def looped(x):
    """Fades the continuation behind the end into the beginning. Only for noise: steady tones would get louder there."""
    fade = samples(FADE)
    n = len(x) - fade
    out = x[:n]
    for i in range(fade):
        a = 0.5 * math.pi * i / fade
        out[i] = x[i] * math.sin(a) + x[n + i] * math.cos(a)
    return out


def centered(make):
    """Many small pushes in one direction leave a loop off center, which clicks when it starts and stops."""
    def made(r):
        x, level = make(r)
        middle = sum(x) / len(x)
        return [v - middle for v in x], level
    return made


def cycle(seconds, r, points, low, high):
    """Like drift, but the end leads back to the beginning. For loops that need no crossfade."""
    values = [r.uniform(low, high) for _ in range(points)]

    def at(t):
        x = t / seconds * points
        i = int(x)
        f = x - i
        f = f * f * (3.0 - 2.0 * f)
        a, b = values[i % points], values[(i + 1) % points]
        return a + (b - a) * f
    return at


# --- Loops --------------------------------------------------------------------

def wind_loop(r):
    s = 10.0 + FADE
    low = filtered(filtered(noise(s, r), 'low', drift(s, r, 0.6, 170, 400), 0.9), 'low', 700)
    body = filtered(noise(s, r), 'band', drift(s, r, 0.8, 230, 520), 1.6)
    deep = filtered(noise(s, r), 'low', 110)
    x = mix((scaled(low, drift(s, r, 0.7, 0.55, 1.0)), 1.0), (scaled(body, drift(s, r, 1.1, 0.1, 0.8)), 0.55), (deep, 1.1))
    return looped(filtered(x, 'high', 45)), 0.1


def wind_open_loop(r):
    s = 10.0 + FADE
    gusts, sweep = drift(s, r, 0.9, 0.2, 1.0), drift(s, r, 0.9, 380, 1050)
    body = filtered(noise(s, r), 'band', sweep, 1.3)
    air = filtered(filtered(noise(s, r), 'high', 1400), 'low', 3400)
    edge = filtered(noise(s, r), 'band', drift(s, r, 1.3, 560, 840), 14.0)      # air pulled over an edge, not a whistle
    deep = filtered(noise(s, r), 'low', 260)
    x = mix((body, 1.0), (scaled(air, lambda t: gusts(t) ** 2), 0.16), (scaled(edge, lambda t: gusts(t) ** 3), 0.4), (deep, 0.7))
    return looped(filtered(scaled(x, gusts), 'high', 70)), 0.09


def hum_loop(r):
    """Old iron under current. Its plates are loose, so no tone stays the same for long and some of them buzz. Steady tones alone sound like a test signal."""
    s = 12.0
    long = s + FADE
    parts = [(tones(s, [(100, 1.0), (100.25, 0.2), (99.75, 0.14)]), 0.8)]
    for f, amount, points in ((50, 0.3, 11), (200, 0.5, 17), (300, 0.42, 23), (400, 0.2, 19), (500, 0.2, 29), (700, 0.11, 31), (900, 0.07, 37), (1100, 0.04, 41)):
        parts.append((scaled(tones(s, [(f, 1.0), (f + 0.25, 0.3)]), cycle(s, r, points, 0.25, 1.0)), amount))
    # Pushed 100 times a second and never quite the same, like a lid that lies on a machine
    push = tones(s, [(50, 1.0)])
    shake = [v * max(abs(w) - 0.55, 0.0) for v, w in zip(noise(s, r), push)]
    before = samples(1.0)       # rings across the seam
    plates = modes(shake[-before:] + shake, [(173, 0.5, 0.1), (287, 0.6, 0.08), (467, 0.5, 0.06), (761, 0.34, 0.05), (1240, 0.2, 0.035), (2030, 0.08, 0.025)])[before:]
    fizz = looped(filtered(filtered(noise(long, r), 'high', 1800), 'low', 5200))
    fizz = [v * (0.15 + 0.85 * w * w) for v, w in zip(fizz, push)]
    warm = looped(filtered(noise(long, r), 'low', 240))
    return mix(*parts, (scaled(plates, cycle(s, r, 27, 0.3, 1.0)), 0.16), (fizz, 0.09), (warm, 0.6)), 0.07


def rumble_loop(r):
    s = 10.0 + FADE
    deep = filtered(filtered(noise(s, r), 'low', drift(s, r, 0.5, 65, 100), 0.8), 'low', 150)
    body = filtered(noise(s, r), 'band', drift(s, r, 0.4, 95, 170), 2.5)
    far = modes(scaled(filtered(noise(s, r), 'low', 200), drift(s, r, 1.5, 0.0, 1.0)), [(61, 0.02, 1.2), (87.3, 0.015, 1.5), (134, 0.008, 1.1)])
    x = mix((scaled(deep, drift(s, r, 0.6, 0.75, 1.0)), 1.0), (scaled(body, drift(s, r, 0.8, 0.3, 0.6)), 0.5), (far, 0.05))
    return looped(filtered(x, 'high', 26)), 0.11


def fall_wind_loop(r):
    s = 6.0 + FADE
    roar = filtered(noise(s, r), 'low', drift(s, r, 5.0, 500, 1100), 0.8)
    rush = filtered(filtered(noise(s, r), 'high', 500), 'low', drift(s, r, 6.0, 1800, 3200))
    flutter = filtered(scaled(noise(s, r), drift(s, r, 17.0, 0.0, 1.0)), 'low', 180)
    x = mix((scaled(roar, drift(s, r, 9.0, 0.6, 1.0)), 1.0), (scaled(rush, drift(s, r, 7.0, 0.4, 1.0)), 0.5), (flutter, 1.3))
    return looped(filtered(x, 'high', 60)), 0.12


def grinding(s, r, rate, partials):
    """Something heavy that slides: many small irregular hits on a large body."""
    x = [0.0] * samples(s)
    t = 0.0
    while t < s:
        i = samples(t)
        if i + 40 < len(x):
            level = r.random() ** 3
            for k in range(40):
                x[i + k] += level * (r.random() * 2.0 - 1.0)
        t += r.expovariate(rate)
    return modes(x, partials)


def door_loop(r):
    s = 8.0
    long = s + FADE
    motor = tones(s, [(47, 1.0), (94, 0.55), (141.3, 0.3), (188.6, 0.12), (47.6, 0.35), (23.5, 0.4)])
    slide = grinding(long, r, 60, [(83, 0.5, 0.25), (171, 0.4, 0.2), (263, 0.3, 0.22), (418, 0.2, 0.16), (677, 0.12, 0.12), (1120, 0.05, 0.08)])
    drag = scaled(filtered(noise(long, r), 'band', drift(long, r, 3, 140, 260), 1.0), drift(long, r, 6, 0.4, 1.0))
    return mix((motor, 0.22), (looped(filtered(mix((slide, 0.5), (drag, 0.8)), 'low', 2400)), 1.0)), 0.12


def lift_loop(r):
    s = 10.0
    long = s + FADE
    motor = tones(s, [(38, 1.0), (76, 0.7), (114.4, 0.35), (152, 0.22), (229, 0.08), (38.4, 0.4), (76.7, 0.25)])
    air = looped(scaled(filtered(noise(long, r), 'low', drift(long, r, 1.0, 180, 300)), drift(long, r, 1.5, 0.6, 1.0)))
    # Rollers over the joints of the rail, evenly spaced across the seam
    joints = [0.0] * samples(s)
    partials = [(96, 0.5, 0.18), (187, 0.4, 0.14), (322, 0.25, 0.11), (560, 0.1, 0.07)]
    for k in range(int(s / 1.25)):
        for offset, level in ((0.0, 1.0), (0.11, 0.6)):
            hit = strike(0.4, partials, r, 0.00144)
            at = samples(k * 1.25 + 0.3 + offset)
            for i, v in enumerate(hit):
                joints[(at + i) % len(joints)] += v * level
    return mix((motor, 0.3), (air, 1.3), (joints, 0.02)), 0.1


SPHERE = [(110, 0.9), (110.5, 0.5), (163.8, 0.45), (164.3, 0.3), (246.9, 0.22), (331, 0.13), (331.7, 0.1), (496, 0.04), (621, 0.025)]


def sphere_loop(r):
    s = 8.0
    core = tones(s, SPHERE)
    breath = looped(scaled(filtered(noise(s + FADE, r), 'band', 420, 1.2), drift(s + FADE, r, 0.8, 0.3, 1.0)))
    return mix((core, 0.5), (breath, 0.35)), 0.06


# --- Steps, hands and clothes ---------------------------------------------------

def shifted(partials, r, spread=0.06):
    """The same body hit in another place: slightly other tones, other loudness."""
    f = r.uniform(1 - spread, 1 + spread)
    return [(freq * f * r.uniform(0.985, 1.015), amount * r.uniform(0.45, 1.15), decay * r.uniform(0.8, 1.15)) for freq, amount, decay in partials]


def other(r, number):
    """What a sound that comes again and again hits: the first one its own body, all others a slightly different one."""
    return (lambda partials: partials) if number == 1 else (lambda partials: shifted(partials, r, 0.07))


def step_concrete(r):
    s = 0.34
    roll = r.uniform(0.045, 0.075)
    return mix((thump(s, r.uniform(120, 150), 58, 0.11), 0.75), (burst(s, r, 'low', r.uniform(1300, 1900), 0.8, 0.035), 1.5),
               (burst(s, r, 'low', 900, 0.7, 0.05, roll), 0.6), (hump(s, r, 1200, 4200, roll + 0.03, 0.03), 0.22)), 0.42


def step_metal(r):
    s = 0.6
    plate = shifted([(142, 0.5, 0.2), (233, 0.45, 0.24), (391, 0.35, 0.2), (617, 0.28, 0.17), (958, 0.28, 0.13), (1480, 0.19, 0.09), (2230, 0.1, 0.06)], r)
    roll = r.uniform(0.05, 0.08)
    return mix((strike(s, plate, r, 0.00079), 1.0), (strike(s, shifted(plate, r), r, 0.00108, roll), 0.35), (thump(s, 130, 62, 0.12), 6.0),
               (burst(s, r, 'low', 1900, 0.7, 0.03), 6.0), (hump(s, r, 1500, 4500, roll + 0.02, 0.025), 1.2)), 0.42


def step_bridge(r):
    s = 1.0
    deck = shifted([(68, 0.8, 0.45), (113, 0.75, 0.5), (187, 0.5, 0.42), (296, 0.36, 0.38), (451, 0.24, 0.3), (704, 0.2, 0.22), (1130, 0.13, 0.14), (1790, 0.07, 0.09)], r)
    roll = r.uniform(0.055, 0.085)
    rattle = strike(s, shifted([(840, 0.2, 0.07), (1370, 0.15, 0.06), (2110, 0.08, 0.05)], r), r, 0.00036, roll + r.uniform(0.02, 0.05))
    return mix((strike(s, deck, r, 0.00126), 1.0), (strike(s, shifted(deck, r), r, 0.0018, roll), 0.4), (rattle, 0.12), (thump(s, 110, 52, 0.16), 6.0),
               (burst(s, r, 'low', 1500, 0.7, 0.03), 4.0)), 0.46


def ladder(r):
    s = 0.7
    rung = shifted([(312, 0.5, 0.3), (507, 0.4, 0.33), (861, 0.3, 0.27), (1390, 0.16, 0.2), (2140, 0.12, 0.14), (3260, 0.025, 0.08)], r, 0.09)
    return mix((strike(s, rung, r, 0.00086), 0.8), (thump(s, 170, 90, 0.07), 5.0), (burst(s, r, 'low', 1700, 0.8, 0.04), 7.0),
               (hump(s, r, 900, 3200, 0.09, 0.04), 1.6)), 0.38


def cloth(r):
    s = 0.5
    parts = [(hump(s, r, r.uniform(500, 900), r.uniform(2600, 3800), 0.09 + k * r.uniform(0.07, 0.11), r.uniform(0.03, 0.06)), r.uniform(0.5, 1.0)) for k in range(3)]
    return mix(*parts), 0.16


def jump(r):
    s = 0.5
    return mix((burst(s, r, 'low', 1200, 0.7, 0.07, 0.0, 0.006), 1.0), (thump(s, 105, 60, 0.1), 0.5),
               (hump(s, r, 700, 3000, 0.1, 0.05), 0.45), (hump(s, r, 500, 2200, 0.24, 0.07), 0.25)), 0.32


def land_soft(r):
    s = 0.6
    return mix((thump(s, 125, 52, 0.17), 1.0), (thump(s, 115, 50, 0.15, 0.028), 0.6), (burst(s, r, 'low', 1100, 0.7, 0.06), 0.9),
               (burst(s, r, 'low', 800, 0.7, 0.06, 0.028), 0.6), (hump(s, r, 700, 2800, 0.13, 0.05), 0.22)), 0.45


def land_hard(r):
    s = 1.2
    grit = [(burst(s, r, 'band', r.uniform(1500, 3500), 3.0, 0.03, r.uniform(0.1, 0.6)), r.uniform(0.05, 0.22)) for _ in range(9)]
    body = strike(s, [(71, 0.7, 0.4), (118, 0.45, 0.32), (203, 0.25, 0.24), (347, 0.12, 0.18)], r, 0.00216)
    return mix((thump(s, 120, 38, 0.36), 1.2), (thump(s, 135, 46, 0.22, 0.035), 0.7), (burst(s, r, 'low', 1500, 0.7, 0.1), 1.1), (body, 0.03),
               (burst(s, r, 'low', 600, 0.7, 0.3, 0.04), 0.5), (hump(s, r, 500, 2400, 0.22, 0.09), 0.35), *grit), 0.5


def splash(r):
    """A body falls into deep water: the slap, the hole that closes with a gulp, then drops that come down again."""
    s = 2.4
    drops = [(burst(s, r, 'band', r.uniform(1400, 4200), 2.5, r.uniform(0.02, 0.05), r.uniform(0.35, 1.3)), r.uniform(0.04, 0.16)) for _ in range(16)]
    return space(mix((burst(s, r, 'band', 900, 0.6, 0.16), 1.0), (burst(s, r, 'low', 420, 0.7, 0.45, 0.03), 1.3), (thump(s, 92, 34, 0.4, 0.02), 0.9),
                     (hump(s, r, 260, 900, 0.5, 0.28), 0.8), (thump(s, 60, 118, 0.3, 0.34), 0.45), *drops), 1.6, 1.4, 0.7, 0.25), 0.5


# --- Mechanisms -----------------------------------------------------------------

def door_stop(r):
    s = 2.2
    slab = [(43, 1.0, 0.8), (71, 0.8, 0.9), (118, 0.6, 0.75), (187, 0.42, 0.65), (294, 0.26, 0.5), (463, 0.24, 0.36), (741, 0.15, 0.22)]
    x = mix((strike(s, slab, r, 0.00252), 1.0), (strike(s, shifted(slab, r), r, 0.0018, 0.09), 0.35), (thump(s, 85, 34, 0.4), 9.0),
            (burst(s, r, 'low', 900, 0.7, 0.12), 7.0))
    return space(x, 1.6, 1.0, 0.6, 0.16), 0.5


def lift_start(r):
    s = 2.4
    clunk = strike(s, [(52, 1.0, 0.5), (93, 0.7, 0.5), (161, 0.5, 0.4), (274, 0.3, 0.3), (489, 0.14, 0.2)], r, 0.0018)
    motor, phase = [0.0] * samples(s), 0.0
    for i in range(len(motor)):
        t = i / RATE
        rise = min(max(t - 0.12, 0.0) / 1.5, 1.0)
        phase += math.tau * (14 + 24 * rise ** 0.7) / RATE
        level = min(max(t - 0.1, 0.0) * 4, 1.0) * min((s - t) / 0.7, 1.0)
        motor[i] = level * (math.sin(phase) + 0.7 * math.sin(2 * phase + 0.4) + 0.4 * math.sin(3.01 * phase) + 0.2 * math.sin(5.02 * phase))
    strain = scaled(filtered(noise(s, r), 'low', 320), lambda t: min(t * 3, 1.0) * max(1.0 - t / s, 0.0))
    return mix((clunk, 0.8), (motor, 7.0), (strain, 8.0), (thump(s, 90, 40, 0.3), 6.0)), 0.45


def lift_stop(r):
    s = 2.4
    motor, phase = [0.0] * samples(s), 0.0
    for i in range(len(motor)):
        t = i / RATE
        fall = max(1.0 - t / 0.9, 0.0)
        phase += math.tau * (12 + 26 * fall ** 0.6) / RATE
        motor[i] = min(fall * 2, 1.0) * min(t * 30, 1.0) * (math.sin(phase) + 0.7 * math.sin(2 * phase + 0.4) + 0.4 * math.sin(3.01 * phase))
    body = [(49, 1.0, 0.7), (88, 0.7, 0.6), (147, 0.5, 0.5), (251, 0.3, 0.4), (437, 0.13, 0.26)]
    settle = stick_slip(s, r, 0.95, 0.7, 34, 14, [(131, 0.4, 0.2), (214, 0.3, 0.2), (367, 0.2, 0.16)])
    return mix((motor, 7.0), (strike(s, body, r, 0.00216, 0.78), 1.0), (thump(s, 80, 36, 0.35, 0.78), 8.0), (settle, 1.5)), 0.45


def button(r):
    s = 0.35
    cap = [(870, 0.4, 0.035), (1430, 0.3, 0.03), (2380, 0.18, 0.02)]
    box = [(176, 0.8, 0.09), (287, 0.5, 0.08), (463, 0.3, 0.06)]
    return mix((strike(s, cap, r, 0.00029), 0.5), (strike(s, box, r, 0.00072, 0.004), 1.0), (strike(s, cap, r, 0.00029, 0.12), 0.18),
               (strike(s, box, r, 0.00072, 0.123), 0.3), (burst(s, r, 'low', 2600, 0.7, 0.012), 4.0)), 0.36


def button_denied(r):
    s = 0.6
    box = [(97, 1.0, 0.13), (153, 0.7, 0.11), (241, 0.35, 0.09), (388, 0.12, 0.06)]
    return filtered(mix((strike(s, box, r, 0.00144), 1.0), (strike(s, box, r, 0.00144, 0.16), 0.75), (burst(s, r, 'low', 500, 0.7, 0.05), 3.0),
                        (burst(s, r, 'low', 500, 0.7, 0.05, 0.16), 2.2)), 'low', 1100), 0.4


def note(s, r, pitch, at, hold):
    return strike(s, [(pitch, 1.0, hold), (2.0 * pitch, 0.25, 0.6 * hold), (3.0 * pitch, 0.08, 0.35 * hold)], r, 0.0012, at)


def mark(r):
    """Saved a mark in the recording. The only sounds that are meant to beep: they belong to the test, not to the world, and nobody should take them for something in it."""
    s = 0.7
    return mix((note(s, r, 784.0, 0.0, 0.2), 0.8), (note(s, r, 1174.7, 0.12, 0.45), 1.0)), 0.42


def mark_failed(r):
    s = 0.8
    return mix((note(s, r, 415.3, 0.0, 0.2), 1.0), (note(s, r, 277.2, 0.16, 0.4), 1.0)), 0.42


def lever(r):
    s = 1.3
    body = [(74, 0.9, 0.35), (129, 0.7, 0.33), (218, 0.5, 0.28), (357, 0.35, 0.24), (596, 0.3, 0.18), (1010, 0.18, 0.12)]
    travel = scaled(grinding(s, r, 130, [(410, 0.4, 0.07), (735, 0.3, 0.06), (1290, 0.18, 0.05)]), lambda t: 1.0 if t < 0.36 else max(1.0 - (t - 0.36) * 12, 0.0))
    teeth = [(strike(s, [(930, 0.3, 0.03), (1540, 0.2, 0.025), (520, 0.4, 0.05)], r, 0.00036, 0.04 + 0.075 * k), 0.16) for k in range(5)]
    return mix((travel, 0.5), *teeth, (strike(s, body, r, 0.00144, 0.4), 1.0), (thump(s, 105, 45, 0.24, 0.4), 7.0),
               (burst(s, r, 'low', 1500, 0.7, 0.05, 0.4), 5.0)), 0.46


def light_thud(r):
    s = 2.0
    switch = [(58, 1.0, 0.45), (97, 0.8, 0.42), (163, 0.55, 0.36), (281, 0.36, 0.3), (472, 0.3, 0.22), (803, 0.2, 0.14)]
    buzz = tones(s, [(100, 1.0), (200, 0.5), (300, 0.4), (500, 0.18), (700, 0.08)])
    buzz = scaled(buzz, lambda t: min(max(t - 0.05, 0.0) * 25, 1.0) * math.exp(-max(t - 0.05, 0.0) * 6.0) * (0.7 + 0.3 * math.sin(97 * t)))
    x = mix((strike(s, switch, r, 0.0018), 1.0), (thump(s, 100, 40, 0.3), 8.0), (burst(s, r, 'low', 1200, 0.7, 0.05), 5.0), (buzz, 1.3))
    return space(x, 1.4, 1.0, 0.6, 0.2), 0.48


# --- Places ---------------------------------------------------------------------

def sphere_wake(r):
    s = 5.0
    x = [0.0] * samples(s)
    for k, (f, amount) in enumerate(SPHERE + [(740.5, 0.03), (993, 0.015)]):
        start, rise, decay = 0.08 * k, r.uniform(0.35, 0.9), r.uniform(2.2, 3.6)
        c, y1, y2 = 2.0 * math.cos(math.tau * f / RATE), math.sin(math.tau * f / RATE), 0.0
        for i in range(samples(start), len(x)):
            t = i / RATE - start
            up = min(t / rise, 1.0)
            x[i] += amount * y1 * up * up * (3 - 2 * up) * math.exp(-max(t - rise, 0.0) * 3.0 / decay)
            y1, y2 = c * y1 - y2, y1
    breath = scaled(filtered(noise(s, r), 'band', lambda t: 300 + 500 * min(t, 1.2), 1.0), lambda t: min(t / 0.9, 1.0) ** 2 * math.exp(-max(t - 0.9, 0.0) * 1.8))
    touch = mix((thump(s, 95, 48, 0.3), 0.8), (strike(s, [(151, 0.3, 0.5), (268, 0.2, 0.45), (437, 0.1, 0.35)], r, 0.00216), 0.06))
    return space(mix((x, 0.5), (breath, 0.9), (touch, 0.8)), 2.6, 1.3, 0.45, 0.22), 0.42


def drip(r):
    s = 2.2
    x = [0.0] * samples(s)
    for at, f0, f1, level, decay in ((0.0, 430, 760, 1.0, 0.075), (0.052, 620, 1180, 0.4, 0.05)):
        phase = 0.0
        for i in range(samples(at), len(x)):
            t = i / RATE - at
            if t > 0.25:
                break
            phase += math.tau * (f0 + (f1 - f0) * min(t / 0.05, 1.5)) / RATE
            x[i] += level * math.sin(phase) * math.exp(-6.908 * t / decay) * min(t * 900, 1.0)
    x = mix((filtered(x, 'low', 1500), 1.0), (burst(s, r, 'band', 1900, 1.0, 0.015), 0.5))
    return space(x, 1.7, 1.2, 0.5, 0.3), 0.3


def stick_slip(s, r, start, length, rate, spread, partials):
    """Metal under load that gives way in small jerks: an uneven row of hits, faster and slower, on a large body."""
    x = [0.0] * samples(s)
    speed, level = drift(length, r, 5.0, rate - spread, rate + spread), drift(length, r, 4.0, 0.15, 1.0)
    t = 0.0
    while t < length:
        i = samples(start + t)
        shape = math.sin(math.pi * t / length) ** 0.6 * level(t)
        for k in range(24):
            if i + k < len(x):
                x[i + k] += shape * (1.0 - k / 24) * r.uniform(0.6, 1.0)
        t += r.uniform(0.86, 1.14) / speed(t)
    return modes(x, partials)


CREAKS = [
    (0.1, 1.7, 46, 20, [(118, 0.5, 0.3), (189, 0.45, 0.35), (307, 0.35, 0.3), (521, 0.16, 0.2), (838, 0.05, 0.12)]),
    (0.1, 2.4, 27, 12, [(83, 0.6, 0.45), (141, 0.5, 0.4), (226, 0.35, 0.35), (382, 0.18, 0.25), (655, 0.05, 0.15)]),
    (0.5, 1.1, 64, 26, [(97, 0.4, 0.35), (163, 0.45, 0.4), (274, 0.4, 0.35), (447, 0.2, 0.25), (731, 0.07, 0.14)]),
]


def creak(r, number):
    s = 6.0
    start, length, rate, spread, partials = CREAKS[number - 1]
    x = stick_slip(s, r, start, length, rate, spread, partials)
    if number != 1:     # it ends or begins with something large that settles
        x = mix((x, 1.0), (strike(s, [(47, 1.0, 1.1), (79, 0.8, 1.0), (131, 0.5, 0.8), (213, 0.25, 0.6)], r, 0.00432, 2.6 if number == 2 else 0.3), 0.5))
    return space(filtered(x, 'low', 950), 3.4, 1.6, 0.55, 0.55), 0.34


# --- Maglev, power and counterweight ------------------------------------------------

def smooth(x):
    """From 0 to 1 with a soft start and a soft end."""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def glide(seconds, frequency, partials):
    """A hum that changes its pitch. `frequency` is a function of time, partials are (multiple of it, loudness)."""
    out, phase = [0.0] * samples(seconds), 0.0
    for start in range(0, len(out), STEP):
        step = math.tau * frequency(start / RATE) / RATE
        for i in range(start, min(start + STEP, len(out))):
            phase += step
            out[i] = sum(amount * math.sin(n * phase) for n, amount in partials)
    return out


def around(seconds, hits):
    """Places single sounds (signal, start, level) in a loop. What still rings at the end goes on at the beginning."""
    out = [0.0] * samples(seconds)
    for x, at, level in hits:
        start = samples(at)
        for i, v in enumerate(x):
            out[(start + i) % len(out)] += v * level
    return out


# Pairs that lie close together get slowly louder and quieter
MAGNETS = [(61, 1.0), (61.3, 0.35), (122.1, 0.5), (122.6, 0.22), (184.7, 0.24), (185.1, 0.13), (247.9, 0.12), (311.8, 0.06), (437.3, 0.025)]
MAGNET_HUM = [(f / 61, amount) for f, amount in MAGNETS]
CABIN = [(54, 1.0, 0.45), (91, 0.75, 0.4), (157, 0.45, 0.32), (263, 0.22, 0.24), (431, 0.1, 0.16)]


def maglev_loop(r):
    """Inside the cabin at speed: magnets, air in the tunnel and a bit of loose metal. No wheels, no engine."""
    s = 10.0
    long = s + FADE
    air = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.8, 360, 700), 0.8), 'high', 90), drift(long, r, 0.9, 0.65, 1.0))
    rush = scaled(filtered(filtered(noise(long, r), 'band', drift(long, r, 1.1, 850, 1400), 1.0), 'low', 2400), drift(long, r, 0.7, 0.3, 1.0))
    loose = drift(long, r, 1.3, -0.8, 1.0)      # below zero nothing rattles
    rattle = scaled(grinding(long, r, 17, [(1130, 0.4, 0.05), (1710, 0.3, 0.04), (2570, 0.14, 0.03)]), lambda t: max(loose(t), 0.0) ** 2)
    return mix((tones(s, MAGNETS), 0.5), (looped(mix((air, 1.0), (rush, 0.3), (rattle, 0.07))), 1.0)), 0.11


def maglev_start(r):
    """The magnets switch on, the cabin lifts. Ends with the hum of Maglev_Loop at pitch 0.7."""
    s, up = 2.6, 1.35
    hum = scaled(glide(s, lambda t: 17 + 25.7 * smooth(t / 1.8), MAGNET_HUM), lambda t: smooth(t / 1.4) * smooth((s - t) / 0.7))
    switch = mix((strike(s, shifted(CABIN, r), r, 0.0016, 0.02), 0.5), (burst(s, r, 'low', 1300, 0.7, 0.04, 0.02), 30.0))
    lifted = mix((strike(s, CABIN, r, 0.005, up), 0.8), (thump(s, 82, 42, 0.2, up), 6.0))
    strain = stick_slip(s, r, up + 0.06, 0.7, 52, 18, [(147, 0.4, 0.22), (239, 0.35, 0.22), (383, 0.2, 0.16), (617, 0.07, 0.1)])
    return mix((hum, 6.0), (switch, 0.5), (lifted, 0.45), (filtered(strain, 'low', 1100), 0.8)), 0.42


def maglev_stop(r):
    """The hum falls, the cabin sits down on its supports."""
    s, down = 2.6, 1.05
    hum = scaled(glide(s, lambda t: 42.7 - 27 * smooth(t / 1.3), MAGNET_HUM), lambda t: min(t * 12, 1.0) * smooth((1.5 - t) / 1.3))
    seat = mix((strike(s, [(f, amount, decay * 1.8) for f, amount, decay in CABIN], r, 0.006, down), 0.8), (thump(s, 74, 33, 0.75, down), 26.0),
               (burst(s, r, 'low', 420, 0.7, 0.16, down, 0.006), 60.0))
    settle = stick_slip(s, r, down + 0.16, 0.9, 37, 15, [(118, 0.45, 0.3), (193, 0.4, 0.28), (314, 0.25, 0.2), (509, 0.09, 0.13)])
    return mix((hum, 6.0), (seat, 0.42), (filtered(settle, 'low', 950), 0.7)), 0.46


def power_up(r):
    """A switchyard wakes up after a very long time: one huge relay, then the hum gets higher and fuller in three steps."""
    s = 4.6
    relay = [(41, 1.0, 1.0), (67, 0.85, 0.9), (109, 0.6, 0.7), (178, 0.42, 0.5), (293, 0.3, 0.36), (482, 0.2, 0.25), (811, 0.1, 0.15)]
    steps = ((0.6, [(1, 0.5), (2, 1.0), (2.008, 0.3)]), (1.35, [(3, 0.3), (4, 0.55), (4.01, 0.2), (6, 0.3)]),
             (2.1, [(8, 0.2), (10, 0.18), (12, 0.08), (14, 0.07), (18, 0.03)]))
    parts = [(strike(s, relay, r, 0.0025, 0.02), 0.7), (thump(s, 95, 34, 0.55, 0.02), 26.0), (burst(s, r, 'low', 900, 0.7, 0.1, 0.02), 45.0)]

    def pitch(t):
        return 41 + sum(3 * smooth((t - at) / 0.45) for at, _ in steps)

    def sparks(t):
        return 0.12 + max(math.exp(-(t - at) * 5.0) if t > at else 0.0 for at, _ in steps) if 0.5 < t < 3.4 else 0.0

    for at, partials in steps:
        parts.append((scaled(glide(s, pitch, partials), lambda t: smooth((t - at) / 0.5) * smooth((4.1 - t) / 1.5)), 9.0))
        parts.append((strike(s, shifted(relay, r), r, 0.0022, at), 0.25))
    crackle = scaled(grinding(s, r, 26, [(1870, 0.4, 0.014), (2830, 0.3, 0.011), (4210, 0.14, 0.008)]), sparks)
    x = space(mix(*parts, (crackle, 4.0)), 3.4, 1.6, 0.6, 0.28)
    return scaled(x, lambda t: smooth((s - t) / 1.0)), 0.5


def wake(r):
    """Something the size of a world is switched on: a slow swell from very low, with heavy relays that answer each other from further and further away."""
    s = 16.0
    # Ends on the D that Music_Planet begins with, because both sound together for ten seconds
    swell = scaled(glide(s, lambda t: 24.2 + 12.5 * smooth(t / 9.0), [(1, 0.5), (1.5, 0.5), (2, 0.9), (2.006, 0.35), (3, 0.55), (4, 0.36), (4.01, 0.16), (6, 0.16)]),
                   lambda t: smooth(t / 6.0) * smooth((s - t) / 6.0))
    air = scaled(filtered(filtered(noise(s, r), 'low', lambda t: 90 + 420 * smooth(t / 8.0), 0.8), 'high', 40), lambda t: smooth(t / 7.0) * smooth((s - t) / 6.0))
    relay = [(39, 1.0, 1.3), (64, 0.85, 1.1), (104, 0.6, 0.8), (171, 0.36, 0.55), (283, 0.2, 0.36), (466, 0.1, 0.22)]
    parts = []
    for k, at in enumerate((0.02, 1.3, 2.4, 3.3, 4.1, 4.8, 5.4, 6.0, 6.5, 7.0, 7.5, 8.0, 8.6, 9.3, 10.1)):
        level = 0.9 * 0.86 ** k
        parts.append((filtered(strike(s, shifted(relay, r), r, 0.003 + 0.0008 * k, at), 'low', 1500 * 0.86 ** k + 160), level))
        parts.append((thump(s, 74, 30, 0.6, at), 22.0 * level))
    x = space(mix((swell, 11.0), (air, 7.0), *parts), 5.0, 2.4, 0.6, 0.42)
    return scaled(x, lambda t: smooth((s - t) / 3.0)), 0.62


RAIL = [(37, 0.6, 0.4), (59, 0.6, 0.35), (96, 0.45, 0.3), (153, 0.28, 0.24), (247, 0.14, 0.18), (409, 0.05, 0.12)]
ROPES = [(54, 1.0), (54.25, 0.4), (81.5, 0.5), (81.75, 0.25), (109.75, 0.25), (164.25, 0.12), (220.5, 0.05)]
ROPE_HUM = [(f / 54, amount) for f, amount in ROPES]


def weight_loop(r):
    """Hundreds of tons slide along steel rails. The knocks are evenly spaced, also across the seam, because the speed stays the same."""
    s = 12.0
    long = s + FADE
    slide = scaled(grinding(long, r, 90, RAIL), drift(long, r, 1.1, 0.55, 1.0))
    drag = scaled(filtered(noise(long, r), 'band', drift(long, r, 0.9, 65, 130), 1.1), drift(long, r, 1.7, 0.5, 1.0))
    # Ropes: a steady hum, and one that the load keeps pushing
    pushed = modes(filtered(noise(long, r), 'low', 400), [(f, amount, 1.6) for f, amount in ROPES[::2]])
    knock = [(43, 0.9, 0.7), (71, 0.7, 0.6), (117, 0.42, 0.45), (194, 0.2, 0.32), (322, 0.07, 0.2)]
    knocks = [(space(mix((strike(3.5, shifted(knock, r), r, 0.007), 1.0), (thump(3.5, 66, 36, 0.3), 5.0)), 2.2, 1.7, 0.6, 0.3), 1.4 + 4.0 * k, level)
              for k, level in enumerate((1.0, 0.6, 0.8))]
    noises = looped(filtered(filtered(mix((slide, 0.2), (drag, 3.5), (pushed, 0.004)), 'high', 28), 'low', 650))
    return mix((noises, 1.0), (tones(s, ROPES), 0.11), (around(s, knocks), 0.055)), 0.12


def weight_start(r, number=1):
    """The ropes tighten and get higher, the weight groans and begins to slide."""
    s = 1.7
    body = other(r, number)
    ropes = scaled(glide(s, lambda t: 31 + 23 * smooth(t / 0.8), ROPE_HUM), lambda t: smooth(t / 0.5) * smooth((s - t) / 0.6))
    strands = stick_slip(s, r, 0.03, 0.55, 74, 26, body([(203, 0.35, 0.14), (337, 0.3, 0.12), (541, 0.15, 0.09), (853, 0.05, 0.06)]))
    groan = stick_slip(s, r, 0.3, 1.05, 31, 9, body([(58, 0.6, 0.45), (93, 0.55, 0.4), (149, 0.4, 0.32), (241, 0.2, 0.22), (397, 0.07, 0.15)]))
    slide = scaled(grinding(s, r, 90, RAIL), lambda t: smooth((t - 0.65) / 0.6) * smooth((s - t) / 0.35))
    return mix((ropes, 3.0), (strands, 0.7), (groan, 1.6), (slide, 3.0), (thump(s, 70, 36, 0.35, 0.72), 5.0)), 0.44


def weight_stop(r, number=1):
    """The weight comes to rest: a heavy soft hit, a long low ring, and the ropes creak while they swing out."""
    s, hit = 2.5, 0.12      # soon, because it starts when the weight already stands
    body = other(r, number)
    slide = scaled(grinding(s, r, 90, RAIL), lambda t: min(t * 15, 1.0) * smooth((hit + 0.12 - t) / 0.35))
    ring = strike(s, body([(35, 0.7, 1.7), (53, 0.9, 1.8), (86, 0.65, 1.5), (139, 0.85, 1.4), (223, 0.7, 0.9), (361, 0.4, 0.5), (587, 0.14, 0.3)]), r, 0.004, hit)
    ropes = stick_slip(s, r, hit + 0.45, 1.0, 33, 14, body([(107, 0.4, 0.3), (176, 0.4, 0.28), (283, 0.25, 0.2), (467, 0.09, 0.13)]))
    x = mix((slide, 5.0), (ring, 0.6), (thump(s, 78, 34, 0.6, hit), 20.0), (burst(s, r, 'low', 620, 0.7, 0.22, hit, 0.005), 80.0), (filtered(ropes, 'low', 900), 0.9))
    return scaled(space(x, 2.6, 1.7, 0.6, 0.24), lambda t: smooth((s - t) / 0.8)), 0.5


def winch_loop(r):
    """The winch of the long lift at work: a motor under load, the teeth of a wheel of 7 m that come around 1.5 times per second, rope that tightens turn beside turn, and the bearings."""
    s, teeth = 16.0, 24
    long = s + FADE
    load = cycle(s, r, 12, 0.7, 1.0)
    motor = scaled(tones(s, [(24, 0.4), (48, 1.0), (48.25, 0.45), (72, 0.35), (96, 0.8), (96.5, 0.3), (144, 0.6), (192.25, 0.42), (289, 0.26), (433.5, 0.12), (578, 0.06)]), load)
    slide = scaled(grinding(long, r, 70, RAIL), drift(long, r, 0.9, 0.5, 1.0))
    drag = scaled(filtered(noise(long, r), 'band', drift(long, r, 0.8, 180, 340), 0.9), drift(long, r, 1.5, 0.4, 1.0))
    tooth = [(61, 0.9, 0.4), (103, 0.75, 0.34), (171, 0.5, 0.28), (287, 0.34, 0.2), (468, 0.2, 0.15), (793, 0.09, 0.1)]
    hits = []
    for k in range(teeth):      # evenly spaced, also across the seam. Every hit has two sides, because the wheel has two rims
        a = strike(1.4, shifted(tooth, r), r, r.uniform(0.0022, 0.0034))
        b = strike(1.4, shifted(tooth, r), r, 0.004, r.uniform(0.03, 0.06))
        hits.append((space(mix((a, 1.0), (b, 0.45), (thump(1.4, 78, 42, 0.22), 7.0)), 1.6, 1.4, 0.55, 0.25), s * k / teeth, r.uniform(0.7, 1.0)))
    strands = []
    for at in (1.1, 4.6, 7.0, 10.9, 13.7):
        body = [(f * r.uniform(0.94, 1.07), amount, decay) for f, amount, decay in ((137, 0.45, 0.3), (223, 0.4, 0.26), (359, 0.25, 0.2), (587, 0.1, 0.12))]
        strands.append((filtered(stick_slip(2.6, r, 0.05, r.uniform(0.9, 1.7), 38, 14, body), 'low', 1300), at, r.uniform(0.5, 1.0)))
    noises = looped(filtered(mix((slide, 0.25), (drag, 2.2)), 'high', 30))
    return mix((motor, 0.3), (noises, 1.0), (around(s, hits), 0.055), (around(s, strands), 0.17)), 0.17


def cavern_loop(r):
    """Quiet air of a very large deep hall. Twice in the loop something of metal booms, extremely far away."""
    s = 20.0
    long = s + FADE
    deep = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.35, 48, 78), 0.8), 'low', 130), drift(long, r, 0.4, 0.7, 1.0))
    air = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.3, 170, 380), 0.8), 'high', 80), drift(long, r, 0.35, 0.35, 1.0))
    booms = []
    for at, level in ((3.7, 1.0), (12.9, 0.65)):       # not evenly spaced, so nobody waits for the next one
        body = strike(9.0, shifted([(49, 1.0, 2.6), (78, 0.8, 2.4), (127, 0.5, 1.9), (206, 0.2, 1.3)], r), r, 0.009)
        far = filtered(space(filtered(body, 'low', 220), 6.0, 2.4, 0.7, 0.9), 'low', 260)
        booms.append((scaled(far, lambda t: smooth(t / 0.12) * smooth((9.0 - t) / 3.0)), at, level))
    return mix((looped(filtered(mix((deep, 1.0), (air, 0.45)), 'high', 25)), 1.0), (around(s, booms), 0.0011)), 0.08


# --- Writing ----------------------------------------------------------------------

SOUNDS = {
    'Wind_Loop': wind_loop, 'Wind_Open_Loop': wind_open_loop, 'Hum_Loop': hum_loop, 'Rumble_Loop': rumble_loop, 'FallWind_Loop': fall_wind_loop,
    'Jump': jump, 'Land_Soft': land_soft, 'Land_Hard': land_hard, 'Splash': splash, 'Door_Loop': centered(door_loop), 'Door_Stop': door_stop,
    'Lift_Loop': lift_loop, 'Lift_Start': lift_start, 'Lift_Stop': lift_stop, 'Button': button, 'Button_Denied': button_denied,
    'Mark': mark, 'Mark_Failed': mark_failed,
    'Lever': lever, 'Light_Thud': light_thud, 'Sphere_Wake': sphere_wake, 'Sphere_Loop': sphere_loop, 'Drip': drip,
    'Maglev_Loop': maglev_loop, 'Maglev_Start': maglev_start, 'Maglev_Stop': maglev_stop, 'Power_Up': power_up, 'Wake': wake,
    'Weight_Loop': centered(weight_loop), 'Weight_Start': weight_start, 'Weight_Stop': weight_stop, 'Winch_Loop': centered(winch_loop), 'Cavern_Loop': centered(cavern_loop),
}
for family, make, count in (('Step_Concrete', step_concrete, 4), ('Step_Metal', step_metal, 4), ('Step_Bridge', step_bridge, 4), ('Ladder', ladder, 4), ('Cloth', cloth, 2)):
    for variant in range(1, count + 1):
        SOUNDS[f'{family}_{variant}'] = make
# S_<Name> and its sisters S_<Name>_2, S_<Name>_3: one of them plays at random
for family, make in (('Weight_Start', weight_start), ('Weight_Stop', weight_stop)):
    for variant in (2, 3):
        SOUNDS[f'{family}_{variant}'] = lambda r, make=make, variant=variant: make(r, variant)


def finish(name, x, level):
    """Loops get `level` as average loudness (RMS), all others as their highest peak."""
    if name.endswith('_Loop'):
        gain = level / math.sqrt(sum(v * v for v in x) / len(x))
        # Rounds off the few highest peaks
        return [0.7 * math.tanh(v * gain / 0.7) for v in x]
    x = filtered(x, 'high', 28)
    gain = level / max(abs(v) for v in x)
    last = next((i for i in range(len(x) - 1, 0, -1) if abs(x[i] * gain) > 0.0006), len(x) - 1) + 1
    x = x[:last]
    fade = min(samples(0.03), len(x))
    for i in range(fade):
        x[-1 - i] *= i / fade
    return [v * gain for v in x]


def write(name):
    r = random.Random(f'Stratum {name}')
    x, level = creak(r, int(name[-1])) if name.startswith('Creak_') else SOUNDS[name](r)
    x = finish(name, x, level)
    data = array.array('h', (int(max(-1.0, min(1.0, v)) * 32767) for v in x))
    if sys.byteorder == 'big':
        data.byteswap()
    with wave.open(os.path.join(OUT, f'{name}.wav'), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())
    return name, len(x) / RATE, max(abs(v) for v in x), math.sqrt(sum(v * v for v in x) / len(x))


def main():
    names = list(SOUNDS) + ['Creak_1', 'Creak_2', 'Creak_3']
    chosen = sys.argv[1:] or names
    unknown = [n for n in chosen if n not in names]
    if unknown:
        sys.exit(f'Unknown: {", ".join(unknown)}. Known: {", ".join(names)}')
    os.makedirs(OUT, exist_ok=True)
    start = time.time()
    # Long ones first, so no single one is left over at the end
    chosen.sort(key=lambda n: not n.endswith('_Loop'))
    with multiprocessing.Pool(max(1, min(len(chosen), (os.cpu_count() or 2) - 2))) as pool:
        for name, seconds, peak, rms in pool.imap(write, chosen, chunksize=1):
            print(f'{name:18s} {seconds:6.2f} s   peak {20 * math.log10(peak):6.1f} dB   average {20 * math.log10(rms):6.1f} dB')
    print(f'{len(chosen)} sounds in {time.time() - start:.0f} s: {OUT}')


if __name__ == '__main__':
    main()
