"""Generates the sounds of the six strata next to those of make_sounds.py, in Saved/SoundSource. Plain Python, no packages.

    python Tools/make_sounds_strata.py                       all of them, one to two minutes
    python Tools/make_sounds_strata.py Fan_Loop Block_Set    only these

Same rules as in make_sounds.py: filtered noise and damped resonances that do not line up into chords, loops without a seam.
Then run Tools/Editor/build_sounds.py in the editor.
"""
import math
import multiprocessing
import os
import sys
import time

import make_sounds
from make_sounds import (CABIN, FADE, MAGNET_HUM, RATE, around, burst, centered, cycle, drift, filtered, glide, grinding, hump, looped, mix, modes, noise, other, samples, scaled,
                         shifted, smooth, stick_slip, strike, thump, tones)

PROCESSES = 4


# --- Building blocks ---------------------------------------------------------

def even(x):
    """Average loudness (RMS) 1, so that the levels in a mix say how loud each part is."""
    gain = 1.0 / max(math.sqrt(math.sumprod(x, x) / len(x)), 1e-9)
    return [v * gain for v in x]


def full(x):
    """Highest peak 1, for single hits."""
    gain = 1.0 / max(max(x), -min(x), 1e-9)
    return [v * gain for v in x]


def pressed(x, drive=2.2):
    """Full, and its few highest peaks rounded off, so that a hit sounds heavy and not only loud."""
    edge = math.tanh(drive)
    return [math.tanh(v * drive) / edge for v in full(x)]


def settled(x, effect, seconds):
    """Runs an effect over a loop as if it had been playing forever: what still rings at the end is there at the beginning."""
    before = samples(seconds)
    return effect(x[-before:] + x)[before:]


def spread(x, seconds, gain=0.6):
    """Allpass: smears a hit without changing its tone."""
    n = max(samples(seconds), 1)
    held, out = [0.0] * n, []
    for i in range(0, len(x), n):
        part = x[i:i + n]
        fresh = [v + gain * w for v, w in zip(part, held)]
        out += [w - gain * v for v, w in zip(fresh, held)]
        held = fresh
    return out


# Lengths that share no factor, so the echoes never fall together
ROOM = (0.0373, 0.0439, 0.0511, 0.0593, 0.0677, 0.0769, 0.0881, 0.1009, 0.0409, 0.0547, 0.0631, 0.0727, 0.0829, 0.0941, 0.1063, 0.1187)


def hall(x, seconds, size=1.0, bright=2500.0, lines=8, rate=RATE):
    """Only the echo of a very large space, as (left, right). Denser than make_sounds.space, for places where one can hear it for long. `bright`: above this it dies away sooner."""
    for delay in (0.0047, 0.0113, 0.0171, 0.0293):
        x = spread(x, delay * size * rate / RATE)
    lengths = [int(d * size * rate) | 1 for d in ROOM[:lines]]
    gains = [10.0 ** (-3.0 * n / rate / seconds) for n in lengths]
    soft = 1.0 - math.exp(-math.tau * bright / rate)
    held, last = [[0.0] * n for n in lengths], [0.0] * lines
    step, left, right = min(lengths), [], []
    for at in range(0, len(x), step):
        part = x[at:at + step]
        n = len(part)
        out = []
        for k in range(lines):
            y = last[k]
            out.append([y := y + (v - y) * soft for v in held[k][:n]])
            last[k] = y
        # Each quarter of the lines goes to the two sides with its own signs
        a, b, c, d = (list(map(sum, zip(*out[k::4]))) for k in range(4))
        left += [q + s - p - r for p, q, r, s in zip(a, b, c, d)]
        right += [r + s - p - q for p, q, r, s in zip(a, b, c, d)]
        part_of_all = 2.0 / lines
        share = [(p + q + r + s) * part_of_all for p, q, r, s in zip(a, b, c, d)]
        for k in range(lines):
            g = gains[k]
            held[k] = held[k][n:] + ([g * (v - s) + w for v, s, w in zip(out[k], share, part)] if k % 3 else [g * (v - s) - w for v, s, w in zip(out[k], share, part)])
    return left, right


def far(x, seconds, size=1.0, bright=2500.0, wet=1.0, dry=0.0):
    """The same in mono, mixed with the sound itself. Both parts are as loud as `wet` and `dry` say."""
    echo = full(hall(x, seconds, size, bright)[0])
    return mix((full(x), dry), (echo, wet)) if dry else [v * wet for v in echo]


def row(seconds, r, rate, level, bodies, width=22):
    """Many small hits, each on one of several bodies: links of a chain, teeth, loose plates. `rate` (per second) and `level` are functions of time."""
    hits = [[0.0] * samples(seconds) for _ in bodies]
    t = r.random() / max(rate(0.0), 0.5)
    while t < seconds:
        loud = level(t) * r.uniform(0.25, 1.0) ** 2
        x, i, n = r.choice(hits), samples(t), r.randint(width // 2, width)
        if loud > 0.0 and i + n < len(x):
            for k in range(n):
                x[i + k] += loud * math.sin(math.pi * (k + 0.5) / n)
        t += r.expovariate(1.0) * 0.7 / max(rate(t), 0.5) + 0.3 / max(rate(t), 0.5)
    return mix(*((modes(x, body), 1.0) for x, body in zip(hits, bodies)))


def groan(seconds, r, start, length, pitch, level, partials, rough=0.05):
    """Steel or stone that slides under an endless load: an almost regular row of jerks, so fast that it becomes a tone. `pitch` in Hz and `level` from 0 to 1 along `length`."""
    x = [0.0] * samples(seconds)
    t = 0.0
    while t < length:
        i, along = samples(start + t), t / length
        loud = level(along) * r.uniform(0.7, 1.0)
        for k in range(40):
            if i + k < len(x):
                x[i + k] += loud * (1.0 - k / 40) ** 2
        t += r.uniform(1.0 - rough, 1.0 + rough) / pitch(along)
    return modes(x, partials)


def bubbles(seconds, r, rate, low, high):
    """Small and large bubbles in moving water. Fits into a loop as it is."""
    out = [0.0] * samples(seconds)
    for _ in range(int(seconds * rate)):
        f = low * (high / low) ** r.random()
        loud, n, start = r.random() ** 3 * (low / f) ** 0.5, int(RATE * 9.0 / f), r.randrange(len(out))
        step, phase, shrink = math.tau * f / RATE, 0.0, 5.0 / n
        for k in range(n):
            phase += step * (1.0 + 0.5 * k / n)
            out[(start + k) % len(out)] += loud * math.sin(phase) * math.exp(-shrink * k) * min(k / 40, 1.0)
    return out


def faded(x, seconds):
    """A natural end instead of the last cut."""
    s = len(x) / RATE
    return scaled(x, lambda t: smooth((s - t) / seconds))


# --- Crank and blinds, right in front of the player ---------------------------------

IRON = [(94, 0.6, 0.24), (161, 0.55, 0.21), (277, 0.42, 0.18), (463, 0.3, 0.14), (797, 0.2, 0.1), (1340, 0.1, 0.06), (2170, 0.04, 0.04)]


def crank_loop(r):
    """Old gears under load. One turn takes 2 s and is a bit heavier on one side."""
    s = 12.0
    long = s + FADE

    def heavy(t):
        return 0.62 + 0.38 * math.sin(math.pi * t) ** 2

    gears = scaled(grinding(long, r, 85, IRON), heavy)
    rub = scaled(filtered(noise(long, r), 'band', drift(long, r, 3.0, 210, 420), 1.4), lambda t: heavy(t) * (0.6 + 0.4 * math.sin(math.tau * 6.0 * t)))
    chain = scaled(row(long, r, lambda t: 11.0, lambda t: 1.0, [shifted([(610, 0.4, 0.06), (1010, 0.3, 0.05), (1690, 0.16, 0.035), (2650, 0.06, 0.02)], r) for _ in range(3)]), heavy)
    # The teeth of the large wheel, 16 for each turn
    teeth = around(s, [(strike(0.5, shifted(IRON[:5], r, 0.03), r, 0.0024), k * 0.125 + r.uniform(-0.008, 0.008) + 0.02, r.uniform(0.5, 1.0) * heavy(k * 0.125)) for k in range(int(s * 8))])
    deep = tones(s, [(32, 1.0), (47.5, 0.5), (64.25, 0.3)])
    return mix((looped(filtered(mix((even(gears), 0.6), (even(rub), 0.28), (even(chain), 0.2)), 'low', 3200)), 1.0), (even(teeth), 0.62), (even(deep), 0.22)), 0.115


def crank_click(r, number=1):
    """The pawl falls behind the next tooth. Up to six a second, so it is short and not bright."""
    s = 0.5
    body = other(r, number)
    pawl = body([(560, 0.5, 0.045), (930, 0.4, 0.035), (1580, 0.2, 0.025), (2510, 0.08, 0.015)])
    wheel = body([(118, 0.8, 0.14), (197, 0.7, 0.13), (331, 0.45, 0.1), (547, 0.25, 0.07)])
    return mix((full(strike(s, pawl, r, 0.0005)), 0.55), (full(strike(s, wheel, r, 0.0012, 0.003)), 1.0), (full(strike(s, pawl, r, 0.0005, 0.031)), 0.14),
               (thump(s, 150, 70, 0.07), 0.5)), 0.36


def crank_latch(r):
    """A bolt as thick as an arm slides in and holds for good."""
    s, hit = 2.2, 0.17
    slide = scaled(grinding(s, r, 240, [(330, 0.4, 0.06), (570, 0.35, 0.05), (980, 0.22, 0.04), (1660, 0.1, 0.03)]), lambda t: smooth(t / 0.03) * smooth((hit + 0.02 - t) / 0.04))
    bolt = [(57, 1.0, 0.75), (92, 0.9, 0.7), (151, 0.7, 0.55), (248, 0.5, 0.45), (409, 0.34, 0.32), (683, 0.2, 0.2), (1130, 0.1, 0.12)]
    dry = mix((full(slide), 0.42), (full(strike(s, bolt, r, 0.0015, hit)), 0.75), (thump(s, 105, 38, 0.34, hit), 0.8), (full(burst(s, r, 'low', 1600, 0.7, 0.05, hit)), 0.4),
              (full(strike(s, shifted(bolt[2:], r), r, 0.001, hit + 0.085)), 0.24))
    return faded(far(pressed(dry), 1.3, 0.6, 1400, 0.16, 1.0), 0.5), 0.5


SLAT = [(83, 0.4, 0.5), (137, 0.5, 0.45), (229, 0.45, 0.4), (371, 0.4, 0.34), (593, 0.3, 0.26), (967, 0.2, 0.18), (1570, 0.11, 0.11), (2480, 0.05, 0.06)]


def blinds_loop(r):
    """Metal plates three floors high turn on their pins, and something behind the wall drives them all."""
    s = 12.0
    long = s + FADE
    motor = tones(s, [(41, 1.0), (82.25, 0.7), (82.75, 0.3), (123.5, 0.35), (164.75, 0.16), (247, 0.07)])
    pins = grinding(long, r, 45, SLAT)
    rattle = scaled(row(long, r, lambda t: 26.0, lambda t: 1.0, [shifted([(720, 0.4, 0.07), (1180, 0.3, 0.05), (1930, 0.17, 0.035), (3050, 0.06, 0.02)], r) for _ in range(3)]),
                    drift(long, r, 1.6, 0.15, 1.0))
    scrape = scaled(filtered(noise(long, r), 'band', drift(long, r, 1.4, 380, 760), 2.2), drift(long, r, 2.2, 0.25, 1.0))
    return mix((even(motor), 0.42), (looped(filtered(mix((even(pins), 0.75), (even(rattle), 0.24), (even(scrape), 0.24)), 'low', 4200)), 1.0)), 0.115


def blinds_clack(r, number=1):
    """One of these plates arrives at its stop."""
    s = 2.4
    plate = shifted(SLAT, r, 0.02 if number == 1 else 0.07)
    shiver = row(s, r, lambda t: 46.0 * math.exp(-3.0 * t) + 4.0, lambda t: math.exp(-6.5 * t) if t > 0.05 else 0.0, [shifted(SLAT[4:], r) for _ in range(2)])
    dry = mix((full(strike(s, plate, r, 0.0011)), 0.8), (full(strike(s, shifted(plate, r), r, 0.0008, 0.042)), 0.35), (full(shiver), 0.16), (thump(s, 115, 48, 0.2), 0.55),
              (full(burst(s, r, 'low', 2000, 0.7, 0.03)), 0.3))
    return faded(far(pressed(dry, 3.0), 1.8, 1.0, 1800, 0.16, 1.0), 0.8), 0.42


# --- The works ----------------------------------------------------------------------

BLOW = [(37, 1.0, 1.3), (59, 0.85, 1.2), (97, 0.6, 0.9), (158, 0.35, 0.6), (257, 0.16, 0.4), (419, 0.06, 0.25)]


def works_loop(r):
    """The works from far away: something very heavy falls every 4.8 s, something lighter answers, and below it all a machine goes on turning."""
    s = 28.8
    long = s + FADE
    hits = []
    for k in range(6):
        at = 0.5 + 4.8 * k
        hits.append((mix((full(strike(4.0, shifted(BLOW, r, 0.025), r, 0.009)), 0.7), (thump(4.0, 70, 33, 0.7), 1.0)), at, r.uniform(0.85, 1.0)))
        hits.append((full(strike(3.0, shifted([(83, 1.0, 0.6), (139, 0.8, 0.5), (227, 0.45, 0.4), (373, 0.2, 0.3)], r, 0.03), r, 0.006)), at + 1.85, r.uniform(0.3, 0.42)))
        hits.append((full(strike(3.0, shifted([(109, 1.0, 0.4), (181, 0.7, 0.35), (302, 0.35, 0.25)], r, 0.03), r, 0.006)), at + 2.45, r.uniform(0.14, 0.24)))
    beat = settled(filtered(around(s, hits), 'low', 420), lambda x: far(x, 4.5, 2.0, 600, 0.5, 0.8), 6.0)
    # One turn of the machine is 9.6 s
    turning = cycle(s, r, 24, 0.75, 1.0)
    engine = scaled(tones(s, [(28.5, 0.8), (43, 1.0), (43.25, 0.4), (57, 0.6), (86.5, 0.25), (86.75, 0.15), (129, 0.08)]), lambda t: turning(t) * (0.72 + 0.28 * math.sin(math.tau * t / 9.6)))
    steam = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.7, 160, 420), 0.8), 'high', 60), lambda t: 0.35 + 0.65 * math.sin(math.pi * t / 4.8 + 0.4) ** 4)
    slide = scaled(grinding(long, r, 40, [(68, 0.5, 0.3), (113, 0.45, 0.25), (188, 0.3, 0.2), (311, 0.14, 0.15)]), lambda t: 0.25 + 0.75 * math.sin(math.pi * t / 4.8 + 1.7) ** 6)
    return mix((even(beat), 0.8), (even(engine), 0.42), (looped(mix((even(steam), 0.34), (even(slide), 0.22))), 1.0)), 0.1


def wheel_loop(r):
    """A wheel of 46 m turns. One turn is 24 s, a spoke passes every 3 s and pushes the air away."""
    s = 24.0
    long = s + FADE

    def spoke(t):
        return math.sin(math.pi * t / 3.0) ** 6

    bearing = scaled(filtered(filtered(noise(long, r), 'low', 92, 1.2), 'high', 30), lambda t: 0.7 + 0.3 * math.sin(math.tau * t / 12.0))
    air = scaled(filtered(filtered(noise(long, r), 'band', lambda t: 170 + 210 * spoke(t), 1.1), 'low', 750), lambda t: 0.18 + 0.82 * spoke(t))
    rim = scaled(grinding(long, r, 55, [(53, 0.6, 0.5), (86, 0.6, 0.45), (142, 0.42, 0.35), (233, 0.24, 0.25), (389, 0.1, 0.16)]), lambda t: 0.6 + 0.4 * math.sin(math.tau * t / 24.0))
    parts = [(grown, at, level) for grown, at, level in (
        (full(groan(7.0, r, 0.2, 3.6, lambda a: 31 + 9 * math.sin(math.pi * a), lambda a: math.sin(math.pi * a) ** 1.5, [(71, 0.6, 0.3), (118, 0.6, 0.28), (194, 0.42, 0.2), (321, 0.18, 0.14)], 0.09)), 4.2, 0.5),
        (full(groan(6.0, r, 0.2, 2.5, lambda a: 40 - 8 * a, lambda a: math.sin(math.pi * a) ** 1.5, [(79, 0.6, 0.3), (127, 0.6, 0.28), (211, 0.4, 0.2), (347, 0.16, 0.14)], 0.09)), 16.9, 0.32))]
    # The teeth of the drive. 24 for each turn of the wheel, two of them worn
    parts += [(full(strike(2.0, shifted(BLOW[1:5], r, 0.02), r, 0.008)), 0.35 + k, (0.42 if k in (6, 17) else 0.2) * r.uniform(0.85, 1.0)) for k in range(24)]
    strokes = settled(around(s, parts), lambda x: far(x, 3.2, 1.7, 900, 0.35, 0.9), 5.0)
    return mix((looped(mix((even(bearing), 0.62), (even(air), 0.42), (even(rim), 0.45))), 1.0), (even(strokes), 0.5)), 0.11


LINKS = [(268, 0.5, 0.16), (437, 0.5, 0.14), (713, 0.36, 0.1), (1190, 0.22, 0.07), (1940, 0.1, 0.045), (3130, 0.03, 0.02)]


def chains_loop(r):
    """Chains with links as large as a hand run over a wheel somewhere above. They come in waves and never stop completely."""
    s = 20.0
    long = s + FADE
    wave = cycle(s, r, 13, 0.0, 1.0)
    run = row(long, r, lambda t: 5.0 + 24.0 * wave(t), lambda t: 0.25 + 0.75 * wave(t), [shifted(LINKS, r, 0.2) for _ in range(9)], 30)
    heavy = row(long, r, lambda t: 1.2 + 2.0 * wave(t), lambda t: 0.4 + 0.6 * wave(t), [shifted([(127, 0.7, 0.3), (209, 0.6, 0.25), (346, 0.4, 0.18), (571, 0.2, 0.12)], r, 0.15) for _ in range(4)], 60)
    drag = scaled(filtered(noise(long, r), 'band', drift(long, r, 1.5, 300, 620), 1.3), lambda t: 0.15 + 0.85 * wave(t))
    x = looped(filtered(mix((even(run), 0.7), (even(heavy), 0.6), (even(drag), 0.16)), 'low', 3400))
    return settled(x, lambda y: far(y, 2.6, 1.5, 1600, 0.3, 0.85), 4.0), 0.075


def chain_tighten(r):
    """Slack goes out of a heavy chain: faster and faster, a jerk, and then only the load."""
    s, jerk = 4.0, 1.05
    slack = row(s, r, lambda t: 9.0 + 34.0 * smooth(t / jerk), lambda t: (0.35 + 0.65 * t / jerk) if t < jerk else 0.0, [shifted(LINKS, r, 0.1) for _ in range(4)], 30)
    pull = strike(s, [(63, 1.0, 0.8), (107, 0.9, 0.7), (174, 0.7, 0.55), (289, 0.5, 0.4), (477, 0.32, 0.28), (791, 0.16, 0.17)], r, 0.0018, jerk)
    strain = groan(s, r, jerk + 0.12, 1.5, lambda a: 24 + 25 * a, lambda a: math.sin(math.pi * a ** 0.6) ** 0.8, [(143, 0.45, 0.18), (237, 0.45, 0.16), (389, 0.3, 0.12), (631, 0.12, 0.08)], 0.12)
    dry = mix((full(slack), 0.5), (full(pull), 0.75), (thump(s, 90, 36, 0.4, jerk), 0.75), (full(filtered(strain, 'low', 1300)), 0.34))
    return faded(far(pressed(dry), 1.9, 1.2, 1500, 0.2, 1.0), 1.0), 0.46


def dust_fall(r):
    """Sand and a few small stones come loose above and trickle down."""
    s = 4.2

    def amount(t):
        return smooth(t / 0.25) * math.exp(-max(t - 0.4, 0.0) * 1.15)

    sand = row(s, r, lambda t: 20.0 + 900.0 * amount(t), lambda t: 0.3 + 0.7 * amount(t), [shifted([(1450, 0.4, 0.009), (2350, 0.4, 0.007), (3700, 0.28, 0.005), (5600, 0.12, 0.004)], r, 0.2) for _ in range(4)], 9)
    hiss = scaled(filtered(filtered(noise(s, r), 'high', 1300), 'low', 5200), amount)
    stones = row(s, r, lambda t: 1.0 + 11.0 * amount(t - 0.35), lambda t: 0.3 + 0.7 * amount(t - 0.35), [shifted([(420, 0.5, 0.035), (770, 0.4, 0.028), (1330, 0.28, 0.02), (2200, 0.12, 0.012)], r, 0.2) for _ in range(4)], 24)
    soft = scaled(filtered(noise(s, r), 'low', 340), lambda t: amount(t * 1.3))
    x = mix((even(sand), 0.55), (even(hiss), 0.4), (even(stones), 0.42), (even(soft), 0.4))
    return faded(far(pressed(x, 3.0), 1.2, 1.0, 2200, 0.12, 1.0), 1.2), 0.26


# --- The cisterns -------------------------------------------------------------------

def drop(r, low, high, second):
    """One drop into deep water. The sound is the bubble that closes behind it."""
    s = 0.45
    x = [0.0] * samples(s)
    for at, f0, f1, level, decay in ((0.0, low, high, 1.0, 0.09), (second, low * 1.5, high * 1.6, 0.35, 0.055)):
        phase = 0.0
        for i in range(samples(at), len(x)):
            t = i / RATE - at
            phase += math.tau * (f0 + (f1 - f0) * min(t / 0.055, 1.5)) / RATE
            x[i] += level * math.sin(phase) * math.exp(-6.908 * t / decay) * min(t * 700, 1.0)
    return mix((full(filtered(x, 'low', 1400)), 1.0), (full(burst(s, r, 'band', 1700, 1.0, 0.014)), 0.12))


def cistern_loop(r):
    """A round hall of 120 m full of black water: single drops, their long echo, and below them the tone that the air itself stands in."""
    s = 32.0
    long = s + FADE
    drops = []
    for at, low, high, level in ((1.6, 410, 730, 0.9), (4.3, 640, 1130, 0.3), (6.9, 300, 520, 1.0), (8.3, 560, 990, 0.35), (12.2, 700, 1250, 0.2), (13.8, 450, 800, 0.7),
                                 (16.4, 520, 930, 0.45), (19.1, 340, 600, 0.95), (23.7, 610, 1080, 0.4), (27.2, 390, 690, 0.75), (28.1, 760, 1330, 0.22)):
        x = drop(r, low, high, r.uniform(0.045, 0.07))
        drops.append((x, at, level))
        # The far wall answers, twice
        drops += [(filtered(x, 'low', 900), at + 0.34, level * 0.3), (filtered(x, 'low', 650), at + 0.71, level * 0.17)]
    wet = settled(around(s, drops), lambda x: far(x, 8.0, 2.2, 1700, 0.4, 1.0), 11.0)
    # Resonances of the hall, kept alive by the little air that moves
    standing = modes(filtered(noise(long + 4.0, r), 'low', 320), [(46.3, 0.7, 4.0), (70.9, 0.8, 3.2), (108.6, 0.7, 2.4), (163.7, 0.5, 1.7), (251.0, 0.25, 1.1)])[samples(4.0):]
    base = scaled(tones(s, [(46.25, 1.0), (46.375, 0.7), (70.75, 0.5), (70.9375, 0.35), (108.5, 0.16)]), cycle(s, r, 11, 0.35, 1.0))
    air = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.3, 190, 420), 0.7), 'high', 80), drift(long, r, 0.4, 0.4, 1.0))
    return mix((full(wet), 9.0), (even(base), 0.16), (looped(mix((even(standing), 0.5), (even(air), 0.3))), 1.0)), 0.07


def water_drain_loop(r):
    """A lake runs out through a hole of several meters: a deep roar, and the water that gets swallowed. A lower pitch makes it larger."""
    s = 18.0
    long = s + FADE

    def swallow(t):
        return 0.5 + 0.5 * math.sin(math.tau * t / 2.25 + 1.2 * math.sin(math.tau * t / 9.0))

    deep = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 1.4, 75, 130), 0.9), 'high', 28), drift(long, r, 2.6, 0.6, 1.0))
    roar = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 2.0, 380, 760), 0.7), 'high', 110), drift(long, r, 4.0, 0.6, 1.0))
    gulp = scaled(filtered(noise(long, r), 'band', lambda t: 130 + 190 * swallow(t), 3.2), lambda t: 0.2 + 0.8 * swallow(t) ** 2)
    foam = scaled(filtered(filtered(noise(long, r), 'high', 900), 'low', 3300), drift(long, r, 7.0, 0.35, 1.0))
    return mix((looped(mix((even(deep), 0.72), (even(roar), 0.6), (even(gulp), 0.42), (even(foam), 0.17))), 1.0), (even(bubbles(s, r, 60, 130, 900)), 0.26)), 0.125


def water_gate(r):
    """A gate that has not moved for ages: it breaks loose, grinds upwards, and behind it the water begins to move. Hands over to Water_Drain_Loop."""
    s, loose, seat = 10.0, 0.5, 3.6
    body = [(45, 1.0, 0.9), (74, 0.9, 0.8), (121, 0.65, 0.65), (199, 0.42, 0.5), (326, 0.24, 0.36), (541, 0.1, 0.22)]
    strain = groan(s, r, 0.0, 0.75, lambda a: 20 + 22 * a, lambda a: 0.3 + 0.7 * a, [(101, 0.5, 0.25), (166, 0.5, 0.22), (271, 0.32, 0.16), (443, 0.14, 0.1)], 0.1)
    grind = scaled(grinding(s, r, 95, [(57, 0.6, 0.35), (92, 0.6, 0.3), (153, 0.45, 0.25), (251, 0.28, 0.2), (410, 0.14, 0.14), (670, 0.06, 0.09)]),
                   lambda t: smooth((t - loose) / 0.25) * smooth((seat + 0.1 - t) / 0.3) * (0.75 + 0.25 * math.sin(9.0 * t)))
    first = scaled(filtered(filtered(noise(s, r), 'high', 500), 'low', lambda t: 3600 - 1700 * smooth((t - 1.0) / 3.0)), lambda t: smooth((t - 0.9) / 0.9) * (1.0 - 0.72 * smooth((t - 2.6) / 2.0)))
    swell = drift(s, r, 3.0, 0.7, 1.0)
    roar = scaled(filtered(filtered(noise(s, r), 'low', lambda t: 180 + 420 * smooth((t - 1.4) / 3.0), 0.8), 'high', 34), lambda t: smooth((t - 1.2) / 3.0) * swell(t))
    out = smooth
    water = scaled(mix((even(first), 0.3), (even(roar), 0.75), (even(bubbles(s, r, 50, 140, 1000)), 0.16)), lambda t: out((t - 0.9) / 1.2) * out((s - t) / 4.5))
    dry = mix((full(strain), 0.4), (full(strike(s, body, r, 0.0028, loose)), 0.75), (thump(s, 78, 32, 0.6, loose), 0.8), (full(grind), 0.5),
              (full(strike(s, shifted(body, r), r, 0.003, seat)), 0.5), (thump(s, 70, 33, 0.5, seat), 0.5), (full(water), 0.75))
    return faded(far(dry, 3.4, 1.8, 1200, 0.22, 1.0), 2.5), 0.52


# --- Water that goes away. One sound of its own for each place, because close by it is a pipe, from the ledge a lake, and above the plug a throat ----------------------------------------------


def torn_water(seconds, r, bands, rate=11.0, calm=0.15):
    """Moving water is not one hiss. Each band comes and goes by itself, many times a second: `bands` are (low, high, level)."""
    parts = []
    for low, high, level in bands:
        swell, flutter = drift(seconds, r, 1.3, 0.55, 1.0), drift(seconds, r, rate * (low / 500) ** 0.25, calm, 1.0)
        x = filtered(filtered(noise(seconds, r), 'low', high, 0.8), 'high', low, 0.8)
        parts.append((even(scaled(x, lambda t, swell=swell, flutter=flutter: swell(t) * flutter(t) ** 1.6)), level))
    return mix(*parts)


def swallows(seconds, r, times, low, high, size=1.0):
    """Air that is drawn in with the water: the pitch climbs while the throat closes, then it lets go with a knock. `times`: (when, how loud)"""
    out = [0.0] * samples(seconds)
    for at, level in times:
        long = size * r.uniform(0.55, 0.95)
        turn, rough = r.uniform(9.0, 13.0), r.uniform(0.0, 6.0)
        x = filtered(noise(long + 0.4, r), 'band', lambda t: low * (high / low) ** min(t / long, 1.0), 4.5)
        x = scaled(x, lambda t: smooth(t / (0.35 * long)) * smooth((long - t) / 0.09) * (0.45 + 0.55 * math.sin(math.tau * turn * t + rough) ** 2))
        x = mix((full(x), 1.0), (thump(long + 0.4, 1.4 * low, 0.55 * low, 0.28, long - 0.05), 0.7))
        start = samples(at)
        for i, v in enumerate(x):
            out[(start + i) % len(out)] += level * v
    return out


def water_pipe_loop(r):
    """Right beside one's head: an iron pipe as wide as an arm, and a lake runs down through it."""
    s = 16.0
    long = s + FADE
    rush = torn_water(long, r, ((160, 480, 0.55), (480, 1300, 0.60), (1300, 3400, 0.40), (3200, 7000, 0.13)))
    ring = modes(torn_water(long, r, ((90, 900, 1.0),), 7.0), [(88, 0.9, 0.5), (143, 0.9, 0.42), (231, 0.75, 0.36), (377, 0.5, 0.28), (608, 0.32, 0.2), (985, 0.16, 0.13)])
    deep = scaled(filtered(filtered(noise(long, r), 'low', 85, 1.1), 'high', 30), drift(long, r, 2.2, 0.55, 1.0))
    gulps = swallows(s, r, [(t + r.uniform(-0.5, 0.5), r.uniform(0.4, 1.0)) for t in (1.2, 3.1, 4.4, 6.9, 8.5, 9.6, 12.0, 14.3)], 120, 420, 0.7)
    knocks = [0.0] * samples(s)                             # the pipe is loose in its clamps
    for at in (0.8, 2.6, 2.95, 5.7, 7.7, 10.4, 10.7, 13.1):
        hit = strike(1.0, shifted([(97, 0.7, 0.4), (171, 0.6, 0.34), (289, 0.4, 0.26), (512, 0.2, 0.16)], r), r, 0.004)
        for i, v in enumerate(full(hit)):
            knocks[(samples(at) + i) % len(knocks)] += v * r.uniform(0.75, 1.0)
    return mix((looped(mix((even(rush), 0.62), (even(ring), 0.60), (even(deep), 0.55))), 1.0), (even(bubbles(s, r, 110, 170, 1500)), 0.34), (even(gulps), 0.42), (even(knocks), 0.13)), 0.15


def water_sink_loop(r):
    """A round lake of 120 m that sinks as one looks at it: it runs off somewhere below, drags at its walls, and falls out of everything that comes out of it."""
    s = 20.0
    long = s + FADE
    draw = drift(long, r, 0.45, 0.45, 1.0)
    deep = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 1.2, 60, 105), 1.0), 'high', 26), drift(long, r, 1.8, 0.6, 1.0))
    roar = torn_water(long, r, ((110, 420, 0.75), (420, 1100, 0.42)), 6.0, 0.35)
    spill = scaled(torn_water(long, r, ((900, 2400, 0.6), (2300, 5600, 0.32)), 13.0), draw)
    slaps = [0.0] * samples(s)                              # waves against the wall, near and far
    for _ in range(26):
        at, level = r.uniform(0, s), r.uniform(0.25, 1.0) ** 1.6
        x = mix((full(burst(0.9, r, 'low', r.uniform(420, 1100), 0.8, r.uniform(0.09, 0.2), attack=0.03)), 1.0), (full(burst(0.9, r, 'high', 1700, 0.7, 0.13, 0.03, 0.05)), 0.28), (thump(0.9, 92, 48, 0.2, 0.02), 0.5))
        for i, v in enumerate(x):
            slaps[(samples(at) + i) % len(slaps)] += level * v
    near = mix((looped(mix((even(deep), 0.75), (even(roar), 0.62), (even(spill), 0.33))), 1.0), (even(slaps), 0.32), (even(bubbles(s, r, 70, 90, 800)), 0.26),
               (even(swallows(s, r, [(2.0, 0.6), (5.8, 1.0), (9.1, 0.5), (12.7, 0.9), (17.2, 0.7)], 62, 170, 1.7)), 0.30))
    return settled(near, lambda x: far(x, 5.5, 2.2, 1500, 0.30, 1.0), 8.0), 0.15


def water_plug_loop(r):
    """The whirl above the hole: a throat of several meters that draws air. It gargles, about once in two seconds it closes and lets go again."""
    s = 18.0
    long = s + FADE

    def turn(t):
        return 0.5 + 0.5 * math.sin(math.tau * t / 2.25 + 1.3 * math.sin(math.tau * t / 9.0))

    gargle = drift(long, r, 3.0, 8.5, 12.5)
    throat = scaled(filtered(noise(long, r), 'band', lambda t: 74 + 105 * turn(t), 5.0), lambda t: (0.25 + 0.75 * turn(t) ** 2) * (0.5 + 0.5 * math.sin(math.tau * gargle(t) * 0.5 * t) ** 2))
    air = scaled(filtered(noise(long, r), 'band', lambda t: 290 + 420 * turn(t + 0.35), 2.6), lambda t: 0.12 + 0.88 * turn(t + 0.2) ** 3)
    deep = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 1.4, 55, 95), 1.0), 'high', 24), drift(long, r, 2.0, 0.65, 1.0))
    roar = torn_water(long, r, ((120, 480, 0.8), (480, 1500, 0.55), (1500, 4600, 0.26)), 9.0, 0.3)
    near = mix((looped(mix((even(deep), 0.85), (even(throat), 0.62), (even(air), 0.36), (even(roar), 0.66))), 1.0), (even(bubbles(s, r, 80, 70, 700)), 0.32))
    return settled(near, lambda x: far(x, 5.0, 2.2, 1300, 0.26, 1.0), 8.0), 0.15


def water_rain_loop(r):
    """What runs off things that were under water: many thin threads that end on still water."""
    s = 14.0
    long = s + FADE
    threads = torn_water(long, r, ((700, 1900, 0.5), (1900, 4300, 0.5), (4200, 8000, 0.16)), 17.0, 0.25)
    drops = row(s, r, lambda t: 70.0, lambda t: 1.0, [[(740, 0.5, 0.03), (1230, 0.4, 0.025)], [(520, 0.6, 0.04), (930, 0.3, 0.03)], [(1010, 0.4, 0.022), (1720, 0.3, 0.018)]], 14)
    near = mix((looped(even(threads)), 0.40), (even(bubbles(s, r, 190, 380, 2600)), 0.62), (even(drops), 0.22))
    return settled(near, lambda x: far(x, 4.5, 2.0, 2200, 0.34, 1.0), 6.0), 0.11


def water_gush(r, number=1):
    """The wheel moves again: the slide knocks and the water in the pipe jumps. Short, because it comes with every new grip. Hands over to Water_Pipe_Loop."""
    s, body = 2.3, other(r, number)
    iron = body([(97, 0.8, 0.4), (158, 0.7, 0.35), (257, 0.5, 0.28), (418, 0.26, 0.2), (690, 0.12, 0.14)])
    rush = scaled(torn_water(s, r, ((150, 520, 0.7), (520, 1500, 0.6), (1500, 4200, 0.4))), lambda t: smooth((t - 0.05) / 0.22) * (1.0 - smooth((t - 0.55) / 1.6)))
    gulp = swallows(s, r, [(0.12, 1.0), (0.9, 0.4)], r.uniform(80, 105), 300, 0.8)
    dry = mix((full(strike(s, iron, r, 0.004, 0.03)), 0.45), (thump(s, 82, 38, 0.35, 0.05), 0.6), (full(rush), 0.75), (full(gulp), 0.55))
    return faded(far(dry, 1.8, 1.4, 1600, 0.16, 1.0), 0.9), 0.36


def water_choke(r, number=1):
    """And it stops: the slide throttles it, the pipe swallows once."""
    s, body = 1.9, other(r, number)
    rest = scaled(torn_water(s, r, ((160, 560, 0.7), (560, 1500, 0.4), (1500, 3400, 0.18))), lambda t: (1.0 - smooth(t / 0.7)) ** 1.4)
    gulp = swallows(s, r, [(0.05, 0.9), (0.62, 0.45)], r.uniform(70, 95), 260, 0.75)
    knock = strike(s, body([(91, 0.8, 0.4), (149, 0.7, 0.34), (243, 0.42, 0.26), (396, 0.2, 0.18)]), r, 0.004, 0.42)
    return faded(far(mix((full(rest), 0.6), (full(gulp), 0.75), (full(knock), 0.3)), 2.2, 1.6, 1500, 0.2, 1.0), 0.8), 0.3


def water_settle(r):
    """The water comes to rest at its new level: the pipe draws air, belches a last time, and single drops fall into the silence."""
    s = 8.0
    tail = scaled(torn_water(s, r, ((140, 500, 0.7), (500, 1400, 0.45), (1400, 3400, 0.2))), lambda t: (1.0 - smooth(t / 2.6)) ** 1.5)
    gulps = swallows(s, r, [(0.1, 0.9), (0.95, 1.0), (2.0, 0.75), (3.3, 0.4)], 80, 300, 1.0)
    late = [(drop(r, low, low * 1.75, 0.05), at, level) for at, low, level in ((2.7, 430, 0.30), (3.6, 610, 0.2), (4.2, 340, 0.4), (5.3, 520, 0.24), (6.4, 390, 0.26))]
    knock = strike(s, [(83, 0.8, 0.7), (137, 0.7, 0.55), (226, 0.45, 0.4), (371, 0.22, 0.26)], r, 0.004, 1.65)
    return faded(far(mix((full(tail), 0.55), (full(gulps), 0.75), (full(knock), 0.35), (full(around(s, late)), 0.35)), 5.0, 2.2, 1500, 0.36, 1.0), 2.5), 0.4


def water_gulp(r):
    """The last of the lake goes down: the throat closes slower and slower, draws a last long breath, and the hall answers."""
    s = 11.0
    times = [(0.0, 0.8), (0.75, 0.9), (1.6, 1.0), (2.65, 1.0), (3.95, 0.9), (5.5, 0.6)]
    throat = swallows(s, r, times, 52, 210, 1.35)
    breath = scaled(filtered(noise(s, r), 'band', lambda t: 330 + 260 * smooth((t - 4.6) / 1.6), 2.2), lambda t: hum_up(t, 4.4, 6.3))
    rest = scaled(torn_water(s, r, ((120, 460, 0.8), (460, 1400, 0.5), (1400, 3600, 0.22))), lambda t: (1.0 - smooth(t / 4.6)) ** 1.3)
    deep = mix(*((thump(s, 58, 24, 1.1, at + 0.9), level) for at, level in times))
    return faded(far(mix((full(throat), 0.8), (full(breath), 0.3), (full(rest), 0.5), (full(deep), 0.7)), 7.0, 2.4, 1200, 0.4, 1.0), 3.0), 0.55


def hum_up(t, first, last):
    """Swells from `first` on and breaks off at `last`."""
    return smooth((t - first) / (0.7 * (last - first))) * smooth((last - t) / 0.15)


# --- And what moves the air ---------------------------------------------------------------------------------------------------

def fan_loop(r):
    """A fan as large as a house. A blade passes every 0.9 s, one of the four is bent and pushes a bit more."""
    s, step = 21.6, 0.9
    long = s + FADE
    blades = (1.0, 0.86, 0.92, 0.8)

    def passing(t):
        k = int(t / step)
        return blades[k % 4] * math.sin(math.pi * (t / step - k)) ** 4

    whoosh = scaled(filtered(filtered(noise(long, r), 'band', lambda t: 150 + 520 * passing(t + 0.12), 0.9), 'low', 1500), lambda t: 0.16 + 0.84 * passing(t))
    push = scaled(filtered(filtered(noise(long, r), 'low', 78, 1.1), 'high', 27), lambda t: 0.2 + 0.8 * passing(t - 0.06 if t > 0.06 else t + 3.54))
    rush = scaled(filtered(filtered(noise(long, r), 'high', 260), 'low', 1700), drift(long, r, 1.2, 0.6, 1.0))
    tone = scaled(tones(s, [(35, 0.9), (52.5, 1.0), (52.75, 0.4), (70, 0.5), (105.25, 0.26), (140, 0.12), (210.5, 0.05)]), lambda t: 0.6 + 0.4 * passing(t))
    axle = around(s, [(full(strike(1.6, shifted(CABIN, r, 0.03), r, 0.006)), 0.25 + 3.6 * k, r.uniform(0.6, 1.0)) for k in range(6)])
    return mix((looped(mix((even(whoosh), 0.62), (even(push), 0.6), (even(rush), 0.2))), 1.0), (even(tone), 0.46), (even(axle), 0.12)), 0.12


def wind_strong_loop(r):
    """Wind that has a direction, from the third fan on through the whole stratum. Pushes, tears at edges, and never lets go completely."""
    s = 24.0
    long = s + FADE
    gusts, howl = cycle(s, r, 19, 0.42, 1.0), cycle(s, r, 23, 0.0, 1.0)
    deep = scaled(filtered(filtered(noise(long, r), 'low', 130), 'high', 30), lambda t: gusts(t) ** 0.7)
    body = scaled(filtered(noise(long, r), 'band', lambda t: 210 + 560 * gusts(t), 0.9), gusts)
    rush = scaled(filtered(filtered(noise(long, r), 'high', 900), 'low', 3800), lambda t: gusts(t) ** 2)
    low_edge = scaled(filtered(noise(long, r), 'band', lambda t: 250 + 130 * howl(t), 11.0), lambda t: howl(t) ** 2 * gusts(t))
    high_edge = scaled(filtered(noise(long, r), 'band', lambda t: 520 + 240 * howl(t + 5.0), 13.0), lambda t: howl(t + 5.0) ** 3 * gusts(t))
    flutter = scaled(filtered(scaled(noise(long, r), drift(long, r, 14.0, 0.0, 1.0)), 'low', 210), gusts)
    return looped(mix((even(deep), 0.5), (even(body), 0.72), (even(rush), 0.2), (even(low_edge), 0.24), (even(high_edge), 0.13), (even(flutter), 0.34))), 0.12


# --- The layer ------------------------------------------------------------------------

def layer_loop(r):
    """Inside solid structure: current in walls many meters thick, pressure, and now and then a grain that gives way."""
    s = 28.0
    long = s + FADE
    current = scaled(tones(s, [(50, 1.0), (50.25, 0.55), (75.5, 0.3), (100, 0.62), (100.5, 0.25), (150.25, 0.3), (199.75, 0.12), (250, 0.08), (350.25, 0.03)]), cycle(s, r, 9, 0.75, 1.0))
    pressure = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.4, 60, 115), 0.9), 'high', 26), drift(long, r, 0.5, 0.6, 1.0))
    wall = scaled(filtered(noise(long, r), 'band', drift(long, r, 0.5, 170, 260), 3.0), drift(long, r, 0.6, 0.2, 1.0))
    grains = []
    for at, level in ((3.1, 0.7), (3.38, 0.3), (11.6, 1.0), (17.9, 0.45), (18.05, 0.6), (18.6, 0.25), (24.3, 0.8)):
        grains.append((full(strike(1.2, shifted([(149, 0.7, 0.12), (263, 0.6, 0.1), (447, 0.42, 0.07), (770, 0.2, 0.05)], r, 0.15), r, 0.0016)), at, level))
    ticks = settled(filtered(around(s, grains), 'low', 900), lambda x: far(x, 1.6, 1.0, 700, 0.3, 0.8), 3.0)
    return mix((even(current), 0.6), (looped(mix((even(pressure), 0.7), (even(wall), 0.2))), 1.0), (full(ticks), 1.1)), 0.075


def pound_loop(r):
    """Something enormous works inside the mass. Dull, 3.2 to 4.8 s apart and never in time, so nobody counts along."""
    s = 28.0
    long = s + FADE
    blows = []
    for at, level in ((0.6, 0.95), (4.2, 0.8), (9.0, 1.0), (12.2, 0.72), (16.6, 0.92), (20.5, 0.84), (24.2, 0.9)):
        # Most of it above 60 Hz: what lies below is only there with large headphones
        body = mix((thump(5.0, 88, 46, 0.7), 0.8), (full(filtered(strike(5.0, shifted(BLOW[1:], r, 0.03), r, 0.006), 'low', 560)), 0.8), (full(burst(5.0, r, 'low', 340, 0.8, 0.4, 0.0, 0.006)), 0.5))
        blows.append((body, at, level))
        # The same blow comes back through the mass a moment later
        blows.append((filtered(body, 'low', 170), at + 0.31, level * 0.35))
    beat = settled(around(s, blows), lambda x: far(x, 3.6, 1.8, 480, 0.35, 1.0), 6.0)
    floor = scaled(filtered(filtered(noise(long, r), 'low', 120), 'high', 34), drift(long, r, 0.6, 0.5, 1.0))
    return mix((even(beat), 1.0), (looped(even(floor)), 0.16)), 0.08


GROANS = {
    # Jerks per second and loudness along the way, resonances. The first sinks, the second rises and gives way, the third is two that answer each other,
    # the fourth holds, slips and holds again lower, the fifth is so slow that one hears the single jerks
    1: (13.0, 6.2, lambda a: 58 - 25 * smooth(a) + 3 * math.sin(9 * a), lambda a: smooth(a / 0.25) * smooth((1 - a) / 0.5), [(61, 0.7, 0.35), (98, 0.8, 0.32), (163, 0.6, 0.26), (269, 0.32, 0.2), (438, 0.12, 0.14)]),
    2: (13.0, 5.2, lambda a: 33 + 24 * a ** 1.6, lambda a: smooth(a / 0.4) * smooth((1 - a) / 0.08), [(53, 0.7, 0.4), (87, 0.8, 0.36), (142, 0.6, 0.28), (236, 0.34, 0.22), (391, 0.14, 0.15)]),
    3: (14.0, 3.4, lambda a: 47 + 7 * math.sin(math.pi * a), lambda a: math.sin(math.pi * a), [(71, 0.7, 0.36), (117, 0.8, 0.32), (193, 0.55, 0.26), (317, 0.28, 0.18), (521, 0.1, 0.12)]),
    4: (14.0, 5.6, lambda a: 71 - 23 * smooth((a - 0.44) / 0.1) + 2.5 * math.sin(11 * a),
        lambda a: smooth(a / 0.12) * (1.0 - 0.75 * smooth((a - 0.34) / 0.1) * smooth((0.6 - a) / 0.1)) * smooth((1 - a) / 0.4), [(66, 0.6, 0.38), (109, 0.8, 0.34), (181, 0.62, 0.28), (299, 0.36, 0.2), (487, 0.14, 0.14)]),
    5: (13.0, 4.6, lambda a: 9 + 15 * a ** 1.4, lambda a: smooth(a / 0.3) * smooth((1 - a) / 0.05), [(57, 0.7, 0.3), (94, 0.85, 0.27), (151, 0.65, 0.22), (254, 0.38, 0.17), (417, 0.18, 0.12)]),
}


def structure_groan(r, number):
    """The structure itself moves by a hand's width, kilometers of it."""
    s, length, pitch, level, partials = GROANS[number]
    parts = [(full(groan(s, r, 0.15, length, pitch, level, partials, 0.02)), 1.0),
             # The same load, one size larger
             (full(filtered(groan(s, r, 0.35, length * 0.95, lambda a: pitch(a) * (0.8 if number == 4 else 0.5), level, [(34, 0.8, 0.6), (55, 0.9, 0.5), (89, 0.6, 0.4)], 0.03), 'low', 170)), 0.6)]
    if number == 2:
        parts += [(thump(s, 74, 31, 1.1, 5.35), 1.0), (full(strike(s, BLOW, r, 0.006, 5.35)), 0.55)]
    if number == 3:
        parts.append((full(filtered(groan(s, r, 4.6, 3.0, lambda a: 33 - 6 * a, lambda a: math.sin(math.pi * a), [(f * 0.74, a, d * 1.2) for f, a, d in partials], 0.025), 'low', 420)), 0.6))
    if number == 4:     # where it slips
        parts += [(thump(s, 69, 38, 0.8, 0.15 + length * 0.47), 0.55), (full(burst(s, r, 'low', 420, 0.8, 0.5, 0.15 + length * 0.47, 0.01)), 0.3)]
    if number == 5:     # it gives way in two steps
        parts += [(thump(s, 74, 44, 1.0, 0.15 + length), 1.5), (full(strike(s, shifted(BLOW, r), r, 0.006, 0.15 + length)), 1.0), (thump(s, 62, 41, 0.8, 0.62 + length), 0.7)]
    x = filtered(mix(*parts), 'low', 850)
    return faded(far(x, 6.0, 2.3, 700, 0.75, 0.6), 4.0), 0.44


def block_set(r, number=1):
    """A block of 60 m comes to rest, far away: a dull heavy hit, pressure, then what it shook loose. The hit comes at once, because movers play this when they have stopped."""
    s, hit = 8.5, 0.06
    body = other(r, number)
    slide = scaled(grinding(s, r, 60, body([(62, 0.7, 0.45), (101, 0.6, 0.35), (167, 0.42, 0.25), (274, 0.2, 0.18)])), lambda t: smooth(t / 0.01) * smooth((hit + 0.12 - t) / 0.12))
    # Noise and not a tone: a long low tone hums like a machine
    pressure = scaled(filtered(filtered(noise(s, r), 'low', 105, 0.8), 'high', 36), lambda t: smooth((t - hit) / 0.03) * math.exp(-max(t - hit, 0.0) * 1.5))
    set_down = mix((thump(s, 86, 41, 0.7, hit), 0.8), (thump(s, 66, 44, 0.5, hit + 0.17), 0.25),
                   (full(strike(s, body([(46, 0.7, 1.5), (71, 1.0, 1.8), (109, 0.95, 1.6), (178, 0.75, 1.1), (287, 0.5, 0.7), (461, 0.26, 0.4), (742, 0.1, 0.22)]), r, 0.004, hit)), 1.0),
                   (full(pressure), 0.55), (full(burst(s, r, 'low', 520, 0.7, 0.4, hit, 0.006)), 0.55))
    rubble = scaled(grinding(s, r, 34, body([(121, 0.5, 0.2), (203, 0.5, 0.16), (339, 0.4, 0.12), (557, 0.24, 0.08), (910, 0.1, 0.05)])),
                    lambda t: smooth((t - hit - 0.4) / 0.6) * math.exp(-max(t - hit - 1.0, 0.0) * 0.9))
    dry = mix((full(slide), 0.26), (pressed(set_down, 2.0), 1.0), (full(rubble), 0.24))
    return faded(far(filtered(dry, 'low', 1100), 5.5, 2.4, 560, 0.45, 1.0), 4.0), 0.52


def weight_strike(r, number=1):
    """A load of many tons falls on its iron ring: one hard blow, then the iron of the whole hall rings on, long and not in tune."""
    s, hit = 9.0, 0.02
    body = other(r, number)
    blow = mix((thump(s, 88, 44, 0.6, hit), 0.9), (full(burst(s, r, 'low', 950, 0.6, 0.3, hit, 0.003)), 0.6))
    iron = strike(s, body([(58, 0.6, 2.4), (87, 0.6, 2.4), (139, 0.85, 2.6), (211, 0.75, 2.1), (347, 0.55, 1.5), (563, 0.34, 0.9), (911, 0.17, 0.5), (1480, 0.07, 0.25)]), r, 0.0028, hit)
    dry = mix((pressed(blow, 2.4), 0.8), (full(iron), 0.85))
    return faded(far(filtered(dry, 'low', 2600), 5.0, 2.0, 1100, 0.35, 1.0), 3.0), 0.7


def stone_set(r, number=1):
    """A stone of 15 tons is set down close by, on steel and on another stone. Hard edge, a lot of body, a short answer of the place. Block_Set is the same far away."""
    s, hit = 5.5, 0.02
    body = other(r, number)
    stone = strike(s, body([(63, 1.0, 0.62), (94, 1.0, 0.6), (151, 0.8, 0.46), (243, 0.55, 0.32), (397, 0.36, 0.2), (655, 0.2, 0.12), (1090, 0.09, 0.07)]), r, 0.0022, hit)
    # Not lower than 46 Hz: small speakers and headsets have nothing below that, and the hit has to be felt there as well
    weight = mix((thump(s, 96, 46, 0.75, hit), 1.0), (scaled(filtered(filtered(noise(s, r), 'low', 125, 0.9), 'high', 38), lambda t: smooth((t - hit) / 0.012) * math.exp(-max(t - hit, 0.0) * 4.2)), 0.55))
    edge = mix((full(burst(s, r, 'low', 1500, 0.7, 0.05, hit, 0.002)), 0.5), (full(burst(s, r, 'low', 380, 0.8, 0.3, hit, 0.004)), 0.6))
    # It never comes down flat: the other edge follows
    second = hit + r.uniform(0.085, 0.13)
    follow = mix((full(strike(s, body([(81, 0.8, 0.5), (133, 0.8, 0.4), (218, 0.5, 0.28), (361, 0.28, 0.18), (590, 0.12, 0.1)]), r, 0.003, second)), 0.6), (thump(s, 84, 50, 0.4, second), 0.5))
    steel = full(strike(s, body([(172, 0.5, 1.3), (283, 0.5, 1.1), (466, 0.34, 0.8), (764, 0.16, 0.5)]), r, 0.0016, hit + 0.004))
    grit = scaled(grinding(s, r, 60, body([(520, 0.4, 0.03), (910, 0.4, 0.022), (1580, 0.25, 0.015), (2600, 0.1, 0.01)])), lambda t: smooth((t - hit - 0.12) / 0.1) * math.exp(-max(t - hit - 0.2, 0.0) * 3.0))
    dry = mix((full(weight), 0.8), (full(stone), 1.1), (edge, 0.6), (full(follow), 0.5), (steel, 0.15), (full(grit), 0.08))
    return faded(far(pressed(dry, 3.4), 2.8, 1.7, 900, 0.28, 1.0), 2.0), 0.74


def mass_set(r, number=1):
    """A house, or something larger, sits down on what is meant to carry it. The hit itself is short and very low. Then the ground takes the weight: once more, softer, and a long
    pressure that is felt more than heard. All that is loose in it rattles, and the whole crack answers. The loudest hit there is, for a handful of moments."""
    s, hit = 12.0, 0.03
    body = other(r, number)
    second = hit + (0.44 if number == 1 else 0.36)
    drop = mix((thump(s, 82, 38, 1.5, hit), 1.0), (thump(s, 118, 57, 0.55, hit), 0.7), (thump(s, 66, 41, 1.1, second), 0.5))
    pressure = scaled(filtered(filtered(noise(s, r), 'low', 82, 1.0), 'high', 33), lambda t: smooth((t - hit) / 0.02) * math.exp(-max(t - hit, 0.0) * 1.25))
    stone = strike(s, body([(43, 0.8, 1.7), (61, 1.0, 1.9), (92, 1.0, 1.7), (147, 0.8, 1.15), (236, 0.55, 0.75), (383, 0.3, 0.45), (620, 0.13, 0.25)]), r, 0.0045, hit)
    after = strike(s, body([(57, 0.9, 1.2), (99, 0.8, 1.0), (163, 0.5, 0.7), (268, 0.26, 0.4)]), r, 0.007, second)
    air = burst(s, r, 'low', 640, 0.7, 0.5, hit, 0.004)
    # It finds its place: steel and concrete under a new load
    strain = groan(s, r, second + 0.25, 2.6, lambda a: 23 - 11 * a, lambda a: (1.0 - a) ** 1.4 * smooth(a / 0.1), [(58, 0.7, 0.4), (96, 0.8, 0.34), (159, 0.5, 0.26), (262, 0.26, 0.18)], 0.12)
    loose = row(s, r, lambda t: 2.0 + 34.0 * math.exp(-1.7 * max(t - hit, 0.0)), lambda t: math.exp(-1.5 * (t - hit)) if t > hit + 0.05 else 0.0,
                [shifted([(187, 0.5, 0.12), (311, 0.5, 0.09), (523, 0.34, 0.06), (870, 0.18, 0.04), (1450, 0.07, 0.025)], r, 0.2) for _ in range(5)], 40)
    rubble = scaled(grinding(s, r, 40, body([(143, 0.5, 0.18), (239, 0.5, 0.14), (401, 0.4, 0.1), (660, 0.24, 0.07), (1080, 0.1, 0.04)])), lambda t: smooth((t - hit - 0.5) / 0.7) * math.exp(-max(t - hit - 1.2, 0.0) * 0.7))
    dry = mix((pressed(mix((full(drop), 1.0), (full(stone), 0.8), (full(air), 0.4)), 2.8), 1.0), (full(pressure), 0.5), (full(after), 0.3), (full(strain), 0.12), (full(loose), 0.1), (full(rubble), 0.13))
    return faded(far(filtered(dry, 'low', 1900), 6.5, 2.6, 520, 0.34, 1.0), 5.0), 0.82


# --- The mist and the planet ------------------------------------------------------------

def mist_loop(r):
    """Open air above everything. No wall gives the wind a voice, so there is hardly one."""
    s = 30.0
    long = s + FADE
    breath = cycle(s, r, 8, 0.3, 1.0)
    body = scaled(filtered(filtered(noise(long, r), 'low', lambda t: 240 + 330 * breath(t), 0.6), 'high', 70), breath)
    thin = scaled(filtered(filtered(noise(long, r), 'high', 1500), 'low', 4200), lambda t: breath(t + 1.5) ** 2)
    deep = scaled(filtered(filtered(noise(long, r), 'low', 75), 'high', 28), drift(long, r, 0.3, 0.5, 1.0))
    # Something very far away hangs in the air, too soft to say what it is
    away = scaled(modes(filtered(noise(long, r), 'low', 500), [(113.4, 0.8, 2.2), (170.6, 0.5, 1.8), (285.1, 0.25, 1.2)]), lambda t: breath(t + 11.0) ** 2)
    return looped(mix((even(body), 0.9), (even(thin), 0.09), (even(deep), 0.32), (even(away), 0.16))), 0.055


def planet_hall_loop(r):
    """Almost nothing: air that stands still in a room larger than a world, and one tone at the lower end of what can be heard."""
    s = 32.0
    long = s + FADE
    tone = scaled(tones(s, [(32.75, 1.0), (32.8125, 0.6), (49.0625, 0.5), (65.5, 0.42), (65.625, 0.26), (98.25, 0.12), (131, 0.05)]), cycle(s, r, 7, 0.65, 1.0))
    still = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 0.25, 120, 230), 0.7), 'high', 40), drift(long, r, 0.3, 0.5, 1.0))
    high = scaled(filtered(filtered(noise(long, r), 'high', 1200), 'low', 3000), drift(long, r, 0.3, 0.4, 1.0))
    return mix((even(tone), 0.85), (looped(mix((even(still), 0.42), (even(high), 0.018))), 1.0)), 0.06


def train_leave(r):
    """A train of a kilometer lets go, pulls its wagons tight one after another, gets faster and faster, and is gone."""
    s = 24.0
    couple = [(49, 1.0, 0.7), (81, 0.9, 0.6), (134, 0.7, 0.5), (221, 0.46, 0.36), (367, 0.26, 0.25), (607, 0.12, 0.16)]
    parts, at = [(full(strike(s, couple, r, 0.003, 0.05)), 0.8), (thump(s, 85, 32, 0.7, 0.05), 0.9)], 1.5
    clanks = [0.0] * samples(s)
    for k in range(17):
        hit = filtered(full(strike(2.0, shifted(couple, r, 0.04), r, 0.002 + 0.0005 * k)), 'low', 2600 * 0.86 ** k + 200)
        start, level = samples(at), 0.9 * 0.87 ** k
        for i, v in enumerate(hit):
            if start + i < len(clanks):
                clanks[start + i] += v * level
        at += 0.16 + 0.42 * 0.88 ** k

    def leaving(t):
        return smooth((t - 0.6) / 7.0) * smooth((s - 1.0 - t) / 12.0)

    hum = scaled(glide(s, lambda t: 19 + 62 * smooth((t - 0.8) / 17.0) - 9 * smooth((t - 16.0) / 6.0), MAGNET_HUM), lambda t: smooth((t - 0.2) / 3.0) * smooth((s - 1.0 - t) / 11.0))
    air = scaled(filtered(filtered(noise(s, r), 'band', lambda t: 150 + 640 * smooth((t - 2.0) / 11.0) - 420 * smooth((t - 13.0) / 9.0), 0.8), 'low', lambda t: 2600 - 1700 * smooth((t - 9.0) / 11.0)), lambda t: leaving(t) ** 1.3)
    deep = scaled(filtered(filtered(noise(s, r), 'low', 105), 'high', 28), leaving)
    # The gaps between the wagons, faster and faster
    beat, phase = [], 0.0
    for i in range(samples(s) // make_sounds.STEP + 2):
        phase += (0.7 + 5.5 * smooth((i * make_sounds.STEP / RATE - 2.0) / 14.0)) * make_sounds.STEP / RATE
        beat.append(0.5 + 0.5 * math.cos(math.tau * phase))
    gaps = scaled(filtered(noise(s, r), 'band', 330, 1.2), lambda t: leaving(t) * beat[min(int(t * RATE / make_sounds.STEP), len(beat) - 1)] ** 2)
    x = mix(*parts, (full(clanks), 0.95), (full(hum), 0.62), (even(air), 0.13), (even(deep), 0.16), (even(gaps), 0.08))
    return faded(far(x, 5.0, 2.2, 1000, 0.3, 1.0), 5.0), 0.6


def cells_move_start(r):
    """A column of a hundred cells is lifted: its locks open one after another upwards, then the whole weight hangs."""
    s, lift = 4.0, 0.95
    lock = [(143, 0.8, 0.2), (236, 0.7, 0.18), (391, 0.5, 0.14), (644, 0.28, 0.1), (1060, 0.12, 0.06)]
    locks = [(full(filtered(strike(s, shifted(lock, r, 0.05), r, 0.0012 + 0.0004 * k, 0.03 + 0.15 * k), 'low', 3000 * 0.75 ** k)), 0.55 * 0.8 ** k) for k in range(5)]
    body = [(46, 1.0, 0.9), (75, 0.85, 0.8), (124, 0.6, 0.6), (203, 0.36, 0.42), (334, 0.18, 0.3)]
    strain = groan(s, r, lift + 0.05, 1.5, lambda a: 29 + 12 * a, lambda a: math.sin(math.pi * a) ** 0.8, [(66, 0.6, 0.35), (109, 0.6, 0.3), (179, 0.4, 0.22), (296, 0.18, 0.15)], 0.1)
    slide = scaled(grinding(s, r, 70, make_sounds.RAIL), lambda t: smooth((t - lift - 0.1) / 0.9) * smooth((s - 0.4 - t) / 1.6))
    dry = mix(*locks, (full(strike(s, body, r, 0.004, lift)), 0.6), (thump(s, 80, 34, 0.55, lift), 0.8), (full(strain), 0.4), (full(slide), 0.34))
    return faded(far(pressed(dry), 2.2, 1.4, 1200, 0.2, 1.0), 1.2), 0.48


def cells_move_stop(r):
    """The column arrives, sits down, and everything loose in its cells still rattles."""
    s, hit = 4.0, 0.12
    body = [(41, 0.6, 1.1), (67, 0.9, 1.1), (109, 0.85, 0.8), (181, 0.65, 0.55), (299, 0.42, 0.36), (487, 0.2, 0.22)]
    slide = scaled(grinding(s, r, 80, make_sounds.RAIL), lambda t: smooth(t / 0.06) * smooth((hit + 0.06 - t) / 0.3))
    loose = row(s, r, lambda t: 2.0 + 30.0 * math.exp(-2.4 * max(t - hit, 0.0)), lambda t: math.exp(-2.2 * (t - hit)) if t > hit + 0.04 else 0.0,
                [shifted([(253, 0.5, 0.09), (421, 0.45, 0.07), (706, 0.3, 0.05), (1180, 0.14, 0.03)], r, 0.15) for _ in range(4)], 34)
    dry = mix((full(slide), 0.3), (full(strike(s, body, r, 0.0028, hit)), 0.8), (thump(s, 84, 38, 0.55, hit), 0.6), (full(burst(s, r, 'low', 900, 0.7, 0.14, hit, 0.003)), 0.5),
              (full(strike(s, shifted(body, r), r, 0.004, hit + 0.21)), 0.24), (full(loose), 0.3))
    return faded(far(pressed(dry), 2.6, 1.5, 1200, 0.22, 1.0), 1.4), 0.5


def cable_car_loop(r):
    """In the cabin: wheels above on a cable, whose strands make it buzz a little, the arm that swings, and some air."""
    s = 20.0
    long = s + FADE
    cable = scaled(tones(s, [(46, 0.6), (69.5, 1.0), (69.75, 0.4), (104.25, 0.5), (139, 0.28), (139.45, 0.16), (208.5, 0.1), (313, 0.04)]), cycle(s, r, 17, 0.7, 1.0))
    # 22 strands a second, softened, with the unevenness of an old cable
    strands = looped(groan(long, r, 0.0, long, lambda a: 22.0, lambda a: 1.0, [(88, 0.5, 0.12), (147, 0.5, 0.1), (243, 0.35, 0.08), (402, 0.16, 0.06), (660, 0.06, 0.04)], 0.14))
    roll = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 1.0, 130, 230), 0.8), 'high', 34), drift(long, r, 1.3, 0.65, 1.0))
    air = scaled(filtered(noise(long, r), 'band', drift(long, r, 0.6, 320, 720), 0.9), drift(long, r, 0.6, 0.3, 1.0))
    arm = []
    for k, (at, level) in enumerate(((1.4, 0.8), (6.3, 0.5), (11.5, 1.0), (16.2, 0.6))):
        arm.append((full(filtered(groan(2.5, r, 0.05, 0.9, (lambda a: 34 + 14 * a) if k % 2 else (lambda a: 46 - 15 * a), lambda a: math.sin(math.pi * a) ** 1.5,
                                        [(167, 0.5, 0.14), (274, 0.45, 0.12), (451, 0.25, 0.09), (741, 0.08, 0.06)], 0.13), 'low', 1100)), at, level))
    return mix((even(cable), 0.5), (looped(mix((even(roll), 0.7), (even(air), 0.3))), 1.0), (even(strands), 0.3), (full(around(s, arm)), 0.55)), 0.1


# --- Small things that had to borrow the sound of something else ----------------------

def rope_roller(r, number=1):
    """The wheel of a cable car runs over one of the rollers that carry its rope. Heard from the car below: a round knock, and the rope hums on for a moment."""
    s = 0.9
    body = other(r, number)
    knock = strike(s, body([(97, 0.8, 0.13), (163, 0.9, 0.12), (271, 0.6, 0.1), (448, 0.34, 0.08), (742, 0.16, 0.05), (1230, 0.05, 0.03)]), r, 0.0028, 0.01)
    rope = strike(s, body([(146, 0.5, 0.55), (219.5, 0.4, 0.5), (367, 0.2, 0.36), (587, 0.08, 0.22)]), r, 0.006, 0.012)
    dry = mix((full(knock), 1.0), (thump(s, 104, 61, 0.12, 0.01), 0.5), (full(rope), 0.3), (full(burst(s, r, 'low', 900, 0.7, 0.03, 0.01)), 0.22))
    return faded(far(pressed(dry, 1.8), 0.9, 0.7, 1300, 0.1, 1.0), 0.3), 0.36


def town_creak(r, number=1):
    """Houses hang from ropes as thick as a street, half a kilometer up in the mist. Now and then one of them gives by a hand's width. Slow, soft, and more echo than sound."""
    s, length, pitch, partials = {
        1: (15.0, 5.0, lambda a: 39 - 13 * smooth(a), [(87, 0.7, 0.5), (139, 0.8, 0.45), (227, 0.6, 0.36), (371, 0.3, 0.26), (604, 0.1, 0.16)]),
        2: (15.0, 3.8, lambda a: 26 + 17 * a, [(98, 0.7, 0.5), (161, 0.8, 0.45), (263, 0.55, 0.34), (429, 0.26, 0.24), (702, 0.08, 0.15)]),
        3: (16.0, 6.0, lambda a: 33 + 6 * math.sin(math.tau * a * 1.3), [(78, 0.7, 0.55), (127, 0.8, 0.5), (208, 0.6, 0.4), (339, 0.32, 0.28), (553, 0.1, 0.18)]),
    }[number]
    strain = groan(s, r, 0.2, length, pitch, lambda a: math.sin(math.pi * a) ** 1.3 * (0.55 + 0.45 * math.sin(7.0 * a + number) ** 2), partials, 0.04)
    # What hangs on the house answers late
    answer = groan(s, r, 0.2 + 0.62 * length, 0.5 * length, lambda a: pitch(1.0) * (1.42 - 0.2 * a), lambda a: math.sin(math.pi * a) ** 2, [(f * 1.31, a, d * 0.7) for f, a, d in partials], 0.05)
    dry = filtered(filtered(mix((full(strain), 1.0), (full(answer), 0.3)), 'low', 700), 'high', 70)
    return faded(far(dry, 8.0, 2.8, 760, 1.0, 0.35), 5.0), 0.4


def fire_loop(r):
    """Something burns at the bottom of a shaft as wide as a square. A low roar that flutters, now and then a soft gust, and what breaks in the heat, all of it with the echo of the shaft."""
    s = 38.0
    long = s + FADE
    breath = cycle(s, r, 11, 0.55, 1.0)
    # Flames pull in air several times a second, never evenly
    flutter, quick = drift(long, r, 5.5, 0.1, 1.0), drift(long, r, 14.0, 0.5, 1.0)
    roar = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 2.2, 150, 330), 0.8), 'high', 48), lambda t: (0.12 + 0.88 * flutter(t) ** 1.5) * quick(t) * (0.6 + 0.4 * breath(t)))
    body = scaled(filtered(filtered(noise(long, r), 'low', 105), 'high', 34), drift(long, r, 1.6, 0.45, 1.0))
    hiss = scaled(filtered(filtered(noise(long, r), 'band', drift(long, r, 3.0, 480, 900), 0.8), 'low', 1700), lambda t: flutter(t) ** 2)
    gusts = scaled(filtered(filtered(noise(long, r), 'low', lambda t: 130 + 260 * breath(t) ** 3, 0.9), 'high', 40), lambda t: breath(t) ** 5)
    hits = [(filtered(full(strike(1.2, shifted([(210, 0.6, 0.07), (357, 0.7, 0.055), (610, 0.6, 0.04), (1040, 0.35, 0.028), (1770, 0.15, 0.018)], r, 0.3), r, 0.0012)), 'low', 2200), r.uniform(0.0, s), 0.1 + 0.7 * r.random() ** 4) for _ in range(120)]
    for at in (6.4, 18.9, 29.7):        # a floor gives way
        hits.append((mix((thump(3.0, 74, 45, 0.6), 0.8), (full(strike(3.0, shifted(BLOW[1:], r, 0.05), r, 0.007)), 0.6), (full(burst(3.0, r, 'low', 420, 0.7, 0.6, 0.05, 0.02)), 0.5)), at + r.uniform(-0.8, 0.8), r.uniform(0.7, 1.0)))
    cracks = settled(around(s, hits), lambda x: far(x, 3.8, 2.2, 1000, 0.35, 0.8), 6.0)
    bed = looped(mix((even(roar), 0.9), (even(body), 0.3), (even(hiss), 0.13), (even(gusts), 0.55)))
    return mix((bed, 1.0), (even(cracks), 0.6)), 0.095


def stove_loop(r):
    """A small iron stove with a few embers left, close by: it breathes softly, wood snaps, and its plates tick while they cool. The first thing the player hears, so all of it
    lies where small speakers can play it, not only in the bass."""
    s = 24.0
    long = s + FADE
    flutter = drift(long, r, 6.0, 0.15, 1.0)
    roar = scaled(filtered(filtered(noise(long, r), 'low', drift(long, r, 1.4, 260, 520), 0.8), 'high', 110), lambda t: 0.35 + 0.65 * flutter(t))
    hiss = scaled(filtered(filtered(noise(long, r), 'band', drift(long, r, 1.8, 900, 1900), 0.7), 'low', 3200), lambda t: flutter(t) ** 2)
    snaps = [(full(mix((strike(0.25, shifted([(740, 0.6, 0.02), (1310, 0.7, 0.014), (2270, 0.5, 0.01), (3650, 0.3, 0.007)], r, 0.35), r, 0.0006), 1.0),
                       (burst(0.25, r, 'band', r.uniform(1500, 3200), 0.8, 0.012), 0.8))), r.uniform(0.0, s), 0.06 + 0.9 * r.random() ** 5) for _ in range(85)]
    ticks = [(full(strike(0.6, shifted([(1180, 0.5, 0.12), (1930, 0.6, 0.09), (3170, 0.35, 0.05)], r, 0.12), r, 0.0008)), at + r.uniform(-0.7, 0.7), r.uniform(0.25, 0.6)) for at in (2.1, 7.4, 8.6, 13.9, 19.2, 21.0)]
    bed = looped(mix((even(roar), 1.0), (even(hiss), 0.3)))
    return mix((bed, 1.0), (even(around(s, snaps)), 0.13), (even(around(s, ticks)), 0.07)), 0.085


def chimney_loop(r):
    """Wind that passes over the end of a long pipe, heard from its lower end: the pipe hums with its own tones, one after the other and never all of them."""
    s = 26.0
    long = s + FADE
    gust = cycle(s, r, 9, 0.2, 1.0)
    breath = noise(long, r)
    pipe = mix(*[(scaled(even(filtered(breath, 'band', f, q)), cycle(s, r, points, 0.05, 1.0)), amount)
                 for f, q, points, amount in ((118, 9.0, 5, 0.7), (239, 16.0, 7, 1.0), (363, 22.0, 11, 0.7), (491, 26.0, 8, 0.4), (747, 30.0, 13, 0.16))])
    air = even(filtered(filtered(noise(long, r), 'low', lambda t: 350 + 550 * gust(t), 0.8), 'high', 140))
    return looped(scaled(mix((pipe, 1.0), (air, 0.55)), lambda t: 0.3 + 0.7 * gust(t))), 0.08


def drips_loop(r):
    """Water drips from a ceiling: one place close by into a puddle, one on stone, one on iron further away. Between the drops there is only a thin film that runs."""
    s = 30.0
    hits = []
    t = 0.7
    while t < s - 0.4:      # into the puddle, almost regular
        low = r.uniform(560, 680)
        hits.append((drop(r, low, low * 1.75, r.uniform(0.04, 0.06)), t, r.uniform(0.55, 1.0)))
        t += r.uniform(2.0, 3.3)
    t = 1.9
    while t < s - 0.4:      # on stone
        hits.append((mix((full(burst(0.3, r, 'band', r.uniform(1500, 2100), 1.4, 0.018)), 0.6), (full(strike(0.3, shifted([(430, 0.5, 0.03), (890, 0.4, 0.02)], r), r, 0.0009)), 0.4)), t, r.uniform(0.25, 0.6)))
        t += r.uniform(3.2, 5.8)
    for t in (8.7, 21.9):       # on iron
        hits.append((filtered(full(strike(0.8, shifted([(287, 0.6, 0.28), (471, 0.5, 0.22), (783, 0.3, 0.15), (1290, 0.12, 0.09)], r), r, 0.0012)), 'low', 1500), t, 0.4))
    wet = settled(around(s, hits), lambda x: far(x, 2.4, 1.1, 2300, 0.3, 1.0), 4.0)
    film = scaled(filtered(bubbles(s, r, 26, 620, 2600), 'low', 2400), cycle(s, r, 13, 0.25, 1.0))
    return mix((full(wet), 1.0), (even(film), 0.012)), 0.035


def weld_loop(r):
    """Somebody welds steel, out of sight: the arc catches, crackles for a second or two and breaks off. Afterwards a few sparks fall."""
    s = 24.0
    arc, fall = [0.0] * samples(s), [0.0] * samples(s)
    current = tones(s, [(50, 1.0)])
    t = 0.8
    while t < s - 4.0:
        length, uneven = r.uniform(0.7, 2.7), drift(3.0, r, 11.0, 0.2, 1.0)
        first = samples(t)
        for i in range(samples(length)):
            along = i / RATE
            # It burns 100 times a second and spits in between
            burning = (0.25 + 0.75 * abs(current[first + i])) * uneven(along) * smooth(along / 0.012) * smooth((length - along) / 0.03)
            arc[first + i] = burning * ((r.random() * 2.0 - 1.0) * 0.4 + (r.choice((-1.0, 1.0)) * r.uniform(0.5, 3.0) if r.random() < 0.012 else 0.0))
        for _ in range(r.randint(5, 12)):
            fall[samples(t + length + r.uniform(0.15, 1.5))] = r.uniform(0.2, 1.0)
        t += length + r.uniform(1.1, 3.6)
    body = mix((filtered(filtered(arc, 'high', 700), 'low', 5200), 1.0), (modes(arc, [(640, 0.05, 0.012), (1130, 0.05, 0.01), (1890, 0.04, 0.008), (3050, 0.025, 0.006)]), 1.0))
    sparks = modes(fall, [(1720, 0.5, 0.02), (2610, 0.4, 0.016), (3940, 0.2, 0.01)])
    dry = mix((full(body), 1.0), (full(sparks), 0.14))
    return settled(filtered(dry, 'low', 5200), lambda x: far(x, 3.0, 1.7, 1700, 0.28, 1.0), 4.0), 0.05


def scrape_loop(r):
    """A plug of steel and stone as thick as a person is tall gets pulled out of its hole: it sticks, gives way, and grains break between the faces."""
    s = 14.0
    long = s + FADE
    pull = cycle(s, r, 19, 0.35, 1.0)
    # The jerks are uneven, or they would become a horn
    stick = looped(groan(long, r, 0.0, long, lambda a: 27.0 + 7.0 * math.sin(math.tau * a * 3.0), lambda a: 1.0, [(74, 0.6, 0.2), (121, 0.7, 0.17), (203, 0.6, 0.13), (337, 0.45, 0.1), (560, 0.26, 0.07), (930, 0.12, 0.045)], 0.32))
    grains = grinding(long, r, 210, [(310, 0.4, 0.04), (590, 0.4, 0.03), (1050, 0.3, 0.02), (1840, 0.18, 0.013), (3000, 0.07, 0.008)])
    rub = scaled(filtered(noise(long, r), 'band', drift(long, r, 5.0, 260, 620), 0.9), drift(long, r, 9.0, 0.3, 1.0))
    mass = scaled(filtered(filtered(noise(long, r), 'low', 120), 'high', 34), drift(long, r, 3.0, 0.4, 1.0))
    return scaled(mix((even(stick), 0.6), (looped(filtered(mix((even(grains), 0.42), (even(rub), 0.42), (even(mass), 0.4)), 'low', 3600)), 1.0)), pull), 0.12


def bolt_stop(r, number=1):
    """A bolt or a step of iron, as long as an arm, arrives in its stone frame. For everything that is too small for Block_Set."""
    s, hit = 1.6, 0.05
    body = other(r, number)
    slide = scaled(grinding(s, r, 220, [(290, 0.4, 0.05), (510, 0.35, 0.04), (880, 0.2, 0.03)]), lambda t: smooth(t / 0.015) * smooth((hit + 0.02 - t) / 0.03))
    iron = body([(88, 0.7, 0.32), (146, 0.9, 0.3), (239, 0.75, 0.26), (391, 0.5, 0.2), (642, 0.3, 0.14), (1060, 0.14, 0.08), (1730, 0.05, 0.05)])
    dry = mix((full(slide), 0.2), (full(strike(s, iron, r, 0.0011, hit)), 0.9), (full(strike(s, shifted(iron, r), r, 0.0009, hit + r.uniform(0.04, 0.065))), 0.24), (thump(s, 118, 52, 0.18, hit), 0.6),
              (full(burst(s, r, 'low', 1400, 0.7, 0.04, hit)), 0.4), (full(hump(s, r, 700, 2600, hit + 0.13, 0.05)), 0.05))
    return faded(far(pressed(dry), 1.5, 0.8, 1500, 0.16, 1.0), 0.4), 0.45


# Six pieces of pipe that hang on strings, see chimes() in build_kit_chain.py: 78, 70, 61, 55, 47 and 40 cm long. A pipe half as long is four times as high. Somebody cut them by
# ear, so they are a few cents off, and there is neither F nor F sharp among them: they fit to the music of the planet in D minor and to that of the ring in D major
PIPES = ((293.7, 7), (329.6, -13), (440.0, 9), (587.3, -6), (784.0, 14), (1174.7, -10))


def chime(r, number):
    """One of the pipes that hang on a balcony, close by: struck once by wood, so there is no glitter. AStratumChimes decides when and how hard."""
    f = PIPES[number - 1][0] * 2 ** (PIPES[number - 1][1] / 1200)
    long = 3.0 * (293.7 / f) ** 0.6
    s = 1.9 * long + 0.6
    # No pipe is quite round: two tones that lie a fraction of a hertz apart. Above them those of a free bar, which are no chord
    pipe = [(f, 0.62, long), (f + r.uniform(0.35, 0.8), 0.38, long * 0.9), (2.756 * f, 0.15, long * 0.3), (5.404 * f, 0.025, long * 0.1)]
    knock = full(burst(0.4, r, 'band', 620, 1.1, 0.03, 0.0, 0.002))
    dry = mix((full(strike(s, pipe, r, 0.0019)), 1.0), (knock + [0.0] * (samples(s) - len(knock)), 0.09))
    return faded(far(filtered(filtered(dry, 'low', 3400), 'high', 190), 1.8, 1.0, 1700, 0.13, 1.0), 0.8 * long), 0.2 * (293.7 / f) ** 0.35


# --- Levers, in layers: the hand, the mechanism behind the plate, the room ------------------------------------------------

LEVER = [(74, 0.9, 0.35), (129, 0.7, 0.33), (218, 0.5, 0.28), (357, 0.35, 0.24), (596, 0.3, 0.18), (1010, 0.18, 0.12)]


def lever_grab(r, number=1):
    """A glove closes around cold iron, and the play in the joint is taken up."""
    s = 0.45
    body = other(r, number)
    pat = mix((full(burst(s, r, 'low', 900, 0.7, 0.028, 0.0, 0.003)), 0.8), (full(burst(s, r, 'band', 2300, 0.9, 0.03, 0.006, 0.004)), 0.16))
    play = strike(s, body([(233, 0.6, 0.07), (391, 0.5, 0.055), (655, 0.3, 0.04), (1090, 0.12, 0.025)]), r, 0.0009, 0.055)
    return faded(mix((pat, 0.8), (full(play), 0.7), (thump(s, 140, 80, 0.06, 0.055), 0.35)), 0.33), 0.2


def lever_tick(r, number=1):
    """One tooth of the arc the handle runs over. Eight on the whole way, so it is short, dry and not bright."""
    s = 0.3
    body = other(r, number)
    tooth = strike(s, body([(520, 0.5, 0.05), (930, 0.35, 0.03), (1540, 0.16, 0.02)]), r, 0.0006)
    plate = strike(s, body([(121, 0.8, 0.09), (203, 0.7, 0.08), (337, 0.4, 0.06)]), r, 0.0014, 0.002)
    return mix((full(tooth), 0.5), (full(plate), 0.9)), 0.17


def lever_set(r, number=1):
    """The end of the way: the handle hits its stop, a bolt falls in behind it, and behind the plate a switch as large as a door goes over."""
    s = 2.2
    body = other(r, number)
    bolt, switch = 0.075, 0.26 if number == 1 else r.uniform(0.23, 0.31)
    stop = mix((full(strike(s, body(LEVER), r, 0.0013)), 1.0), (thump(s, 108, 45, 0.26), 0.9), (full(burst(s, r, 'low', 1500, 0.7, 0.045)), 0.45))
    fall = full(strike(s, body([(317, 0.6, 0.12), (523, 0.45, 0.1), (870, 0.26, 0.07), (1430, 0.1, 0.045)]), r, 0.0007, bolt))
    over = mix((full(strike(s, body([(51, 0.8, 0.6), (83, 1.0, 0.55), (137, 0.8, 0.42), (226, 0.5, 0.3), (373, 0.26, 0.2)]), r, 0.003, switch)), 1.0), (thump(s, 88, 41, 0.42, switch), 0.9),
               (full(burst(s, r, 'low', 420, 0.8, 0.16, switch, 0.004)), 0.4))
    dry = mix((pressed(stop, 1.8), 0.85), (fall, 0.24), (full(filtered(over, 'low', 900)), 0.7))
    return faded(far(dry, 1.2, 0.7, 1300, 0.14, 1.0), 0.6), 0.52


def lever_back(r, number=1):
    """A spring takes the handle back up, over all teeth, against its upper stop."""
    s, end = 0.9, 0.22
    body = other(r, number)
    teeth = [(full(strike(s, body([(560, 0.4, 0.03), (960, 0.24, 0.02), (211, 0.5, 0.05)]), r, 0.0006, 0.012 + 0.028 * k)), 0.16 + 0.02 * k) for k in range(7)]
    spring = scaled(filtered(noise(s, r), 'band', 1300, 2.5), lambda t: smooth(t / 0.02) * smooth((end + 0.03 - t) / 0.06))
    return mix(*teeth, (full(spring), 0.05), (full(strike(s, body(LEVER[1:]), r, 0.0012, end)), 0.8), (thump(s, 120, 62, 0.14, end), 0.4)), 0.3


def lever_room(r, number=1):
    """The room answers: what the switch let go runs through the walls, a load settles somewhere above, and the echo of it comes back. Soft at the start, or it would be one more hit."""
    s, first = 7.5, 0.05
    body = other(r, number)
    second = first + (0.62 if number == 1 else r.uniform(0.5, 0.85))
    run = scaled(filtered(filtered(noise(s, r), 'low', 150, 0.8), 'high', 42), lambda t: smooth((t - first) / 0.12) * math.exp(-max(t - first, 0.0) * 1.7))
    walls = strike(s, body([(48, 0.6, 1.4), (73, 1.0, 1.5), (113, 0.95, 1.2), (181, 0.7, 0.8), (293, 0.36, 0.5), (471, 0.14, 0.3)]), r, 0.007, first)
    settle = strike(s, body([(61, 0.8, 1.1), (101, 0.8, 0.9), (167, 0.5, 0.6), (277, 0.24, 0.35)]), r, 0.006, second)
    strain = groan(s, r, second + 0.1, 1.9, lambda a: 26 - 9 * a, lambda a: math.sin(math.pi * a) ** 1.5, [(71, 0.7, 0.4), (117, 0.7, 0.32), (193, 0.45, 0.22), (318, 0.18, 0.15)], 0.08)
    dry = mix((full(run), 0.55), (full(walls), 0.8), (thump(s, 76, 43, 0.7, first), 0.45), (full(settle), 0.42), (full(strain), 0.2))
    return faded(far(filtered(dry, 'low', 900), 5.0, 2.0, 620, 0.6, 0.8), 3.5), 0.42


def chain_tick(r, number=1):
    """Two links slip past each other while the chain is pulled down."""
    s = 0.35
    body = other(r, number)
    link = body([(610, 0.5, 0.06), (1010, 0.36, 0.045), (1660, 0.18, 0.03), (2650, 0.06, 0.018)])
    return mix((full(strike(s, link, r, 0.0005)), 0.6), (full(strike(s, shifted(link, r), r, 0.0005, r.uniform(0.02, 0.045))), 0.34), (full(strike(s, body([(178, 0.7, 0.08), (291, 0.5, 0.07)]), r, 0.0015, 0.004)), 0.7)), 0.17


# --- Large and far away ---------------------------------------------------------------------------------------------------

def far_load_loop(r):
    """A load as large as a house on its ropes, hundreds of meters away: the air it pushes, a drum that turns somewhere, ropes under load. What is left of all that over the distance."""
    s = 16.0
    push = scaled(filtered(filtered(noise(s + FADE, r), 'low', cycle(s + FADE, r, 6, 120, 230), 0.8), 'high', 45), cycle(s + FADE, r, 7, 0.6, 1.0))
    drum = grinding(s + FADE, r, 11, [(53, 0.8, 0.5), (87, 0.9, 0.42), (143, 0.6, 0.3), (236, 0.3, 0.2), (389, 0.1, 0.12)])
    ropes = scaled(groan(s + FADE, r, 0.0, s + FADE, lambda a: 21 + 3 * math.sin(math.tau * 2 * a), lambda a: 1.0, [(97, 0.7, 0.4), (159, 0.6, 0.3), (263, 0.3, 0.2)], 0.1), cycle(s + FADE, r, 5, 0.0, 1.0))
    x = looped(mix((even(push), 0.8), (even(drum), 0.5), (even(ropes), 0.28)))
    return settled(x, lambda v: far(filtered(v, 'low', 700), 5.0, 2.4, 520, 0.7, 0.6), 6.0), 0.13


# --- Loose plates, see AStratumLoosePlate -------------------------------------------

SHEET = [(127, 0.7, 0.5), (211, 0.8, 0.45), (338, 0.6, 0.4), (547, 0.45, 0.34), (871, 0.3, 0.26), (1390, 0.17, 0.17), (2210, 0.07, 0.1)]


def plate_creak(r, number=1):
    """A sheet of steel rubs on the edge it lies on. Short, dry, close: a warning, not a voice."""
    s, length = 1.7, {1: 0.62, 2: 0.4, 3: 0.8}[number]
    pitch = {1: lambda a: 46 + 30 * a, 2: lambda a: 78 - 30 * a, 3: lambda a: 38 + 22 * math.sin(math.pi * a)}[number]
    body = other(r, number)
    rub = groan(s, r, 0.03, length, pitch, lambda a: math.sin(math.pi * a) ** 0.7, body([(f * 1.7, a, d * 0.3) for f, a, d in SHEET[:6]]), 0.14)
    tick = strike(s, body(SHEET[2:]), r, 0.0007, 0.03 + length)
    dry = mix((full(filtered(rub, 'low', 3200)), 0.7), (full(tick), 0.3))
    return faded(far(dry, 1.2, 0.8, 1700, 0.14, 1.0), 0.6), 0.3


def plate_step(r, number=1):
    """Somebody lands on it: it hits its edge, bounces once and lies flat."""
    s, hit = 1.8, 0.01
    body = other(r, number)
    again = hit + r.uniform(0.09, 0.13)
    dry = mix((full(strike(s, body(SHEET), r, 0.0012, hit)), 0.9), (thump(s, 112, 58, 0.2, hit), 0.7), (full(strike(s, shifted(body(SHEET), r), r, 0.0008, again)), 0.4),
              (full(burst(s, r, 'low', 1700, 0.7, 0.04, hit)), 0.3))
    return faded(far(pressed(dry), 1.3, 0.8, 1500, 0.15, 1.0), 0.6), 0.46


def plate_slip(r):
    """The last bolt tears, the plate tips over the edge and scrapes along it, and then there is only air."""
    s, tear, off = 3.4, 0.03, 0.95
    bolt = strike(s, [(389, 0.7, 0.16), (641, 0.6, 0.13), (1063, 0.4, 0.09), (1741, 0.2, 0.06)], r, 0.0006, tear)
    scrape = scaled(mix((full(grinding(s, r, 170, [(f * 1.3, a, d * 0.4) for f, a, d in SHEET])), 1.0), (full(scaled(filtered(noise(s, r), 'band', 1500, 1.2), lambda t: 0.5 + 0.5 * math.sin(30 * t * t))), 0.25)),
                    lambda t: smooth((t - 0.1) / 0.5) * smooth((off + 0.06 - t) / 0.08))
    strain = groan(s, r, 0.12, off - 0.12, lambda a: 34 + 46 * a * a, lambda a: 0.3 + 0.7 * a, [(f, a, d * 0.4) for f, a, d in SHEET[:5]], 0.1)
    free = strike(s, shifted(SHEET, r), r, 0.0016, off)
    dry = mix((full(bolt), 0.5), (full(scrape), 0.5), (full(filtered(strain, 'low', 1800)), 0.4), (full(free), 0.75))
    return faded(far(pressed(dry), 2.0, 1.2, 1600, 0.2, 1.0), 1.0), 0.48


def plate_crash(r):
    """Far below it hits something, turns over and hits it again. More echo than sound."""
    s = 6.5
    hits = [(0.02, 1.0), (0.31, 0.55), (0.52, 0.32), (1.02, 0.2)]
    dry = mix(*((full(strike(s, shifted([(f, a, d * 1.5) for f, a, d in SHEET], r), r, 0.002, at)), loud) for at, loud in hits), (thump(s, 96, 46, 0.4, 0.02), 0.6))
    return faded(far(filtered(dry, 'low', 1300), 4.5, 2.2, 900, 0.8, 0.3), 2.5), 0.4


# --- Small things that are thrown or fall, see AStratumLooseThing ----------------------------

# The code turns them down and changes their pitch for weak hits, so each is a hard one. Nothing rings above 4 kHz and what is left up there is cut: heard often and close by, that hurts

def hit_steel(r, number=1):
    """A spanner, a hammer or a bolt lands on concrete: dense and short. The bar wants to ring, but it lies on the floor right away."""
    s, again = 0.55, r.uniform(0.018, 0.034)
    bar = other(r, number)([(338, 0.35, 0.16), (566, 0.8, 0.42), (927, 0.5, 0.33), (1510, 0.42, 0.25), (2140, 0.15, 0.13), (3020, 0.06, 0.07)])
    dry = mix((full(strike(s, bar, r, 0.00055)), 0.85), (full(strike(s, shifted(bar, r), r, 0.0007, again)), 0.3), (thump(s, 205, 96, 0.07), 0.55),
              (full(burst(s, r, 'low', 1700, 0.7, 0.022)), 0.4))
    return faded(filtered(pressed(dry, 1.6), 'low', 4600), 0.2), 0.36


def hit_tin(r, number=1):
    """A mug, a kettle or a bucket: thin and hollow. The air in it answers lower than the sheet, and the sheet rattles a moment."""
    s = 0.5
    body = other(r, number)
    sheet = body([(421, 0.6, 0.24), (683, 0.7, 0.26), (1058, 0.5, 0.19), (1597, 0.3, 0.12), (2310, 0.13, 0.07), (3180, 0.04, 0.04)])
    air = body([(196, 0.7, 0.09), (287, 0.6, 0.08)])
    rattle = [(full(strike(s, shifted(sheet, r, 0.1), r, 0.0006, 0.022 + 0.026 * k + r.uniform(0.0, 0.012))), 0.24 * 0.55 ** k) for k in range(3)]
    dry = mix((full(strike(s, sheet, r, 0.0007)), 0.75), (full(strike(s, air, r, 0.0018)), 0.55), (full(burst(s, r, 'low', 1500, 0.7, 0.018)), 0.3), *rattle)
    return faded(filtered(pressed(dry, 1.5), 'low', 4400), 0.18), 0.36


def hit_stone(r, number=1):
    """Concrete on concrete: a dry knock without any ring, then a few crumbs."""
    s = 0.42
    body = other(r, number)
    lump = strike(s, body([(236, 0.8, 0.045), (397, 0.8, 0.038), (662, 0.55, 0.028), (1090, 0.3, 0.02), (1760, 0.12, 0.012)]), r, 0.0008)
    crumbs, t = [], 0.045
    for _ in range(r.randint(4, 6)):
        t += r.uniform(0.018, 0.055)
        k = r.uniform(0.8, 1.35)
        crumbs.append((full(strike(s, [(870 * k, 0.5, 0.012), (1430 * k, 0.4, 0.009), (2350 * k, 0.14, 0.006)], r, 0.0006, t)), 0.13 * r.uniform(0.35, 1.0) * math.exp(-5.0 * t)))
    dry = mix((pressed(mix((full(lump), 0.9), (thump(s, 172, 82, 0.075), 0.75), (full(burst(s, r, 'low', 1900, 0.7, 0.02)), 0.5)), 1.8), 1.0), *crumbs,
              (full(hump(s, r, 700, 2600, 0.09, 0.035)), 0.035))
    return faded(filtered(dry, 'low', 4400), 0.12), 0.42


def hit_wood(r, number=1):
    """A small block of dry wood against another one: a clack, bright and very short, and it falls over once more. Many of them come at once, so there is little below 300 Hz."""
    s, again = 0.3, r.uniform(0.03, 0.055)
    block = other(r, number)([(468, 0.5, 0.045), (842, 0.9, 0.05), (1387, 0.7, 0.036), (2210, 0.34, 0.022), (3270, 0.1, 0.012)])
    dry = mix((full(strike(s, block, r, 0.0006)), 0.85), (full(strike(s, shifted(block, r, 0.12), r, 0.0009, again)), 0.22), (thump(s, 298, 190, 0.035), 0.3), (full(burst(s, r, 'low', 2400, 0.7, 0.009)), 0.25))
    return faded(filtered(pressed(dry, 1.4), 'low', 4400), 0.1), 0.34


def hit_soft(r, number=1):
    """Leather, paper or a book lands: a dull pat with some air in it, nothing rings."""
    s, flap = 0.32, r.uniform(0.02, 0.04)
    pat = mix((thump(s, r.uniform(150, 185), 82, 0.09), 0.8), (full(burst(s, r, 'low', r.uniform(900, 1300), 0.7, 0.045)), 0.55), (full(burst(s, r, 'low', 1900, 0.7, 0.05, flap, 0.004)), 0.22))
    return faded(filtered(pat, 'low', 2600), 0.12), 0.26


def hit_deep(r):
    """What was thrown over an edge arrives, very far below: a soft dull knock, and then only the shaft. Without an edge at the start, or it would be close by."""
    s = 5.2
    knock = mix((full(strike(s, [(97, 0.5, 0.36), (158, 1.0, 0.34), (247, 0.95, 0.26), (389, 0.5, 0.17), (587, 0.16, 0.1)], r, 0.007, 0.02)), 1.0), (thump(s, 128, 72, 0.26, 0.02), 0.4),
                (full(strike(s, [(171, 0.8, 0.24), (276, 0.6, 0.18), (433, 0.25, 0.12)], r, 0.007, 0.37)), 0.2))
    return faded(filtered(far(filtered(knock, 'low', 620), 3.7, 2.3, 640, 1.0, 0.35), 'low', 900), 3.0), 0.26


# --- Writing ----------------------------------------------------------------------

def cord_click(r, number=1):
    """The switch of a lamp at the end of its cord: a small spring goes over, and back when the cord is let go."""
    s = 0.5
    body = other(r, number)
    back = 0.13 if number == 1 else r.uniform(0.11, 0.17)
    snap = strike(s, body([(1240, 0.5, 0.022), (2070, 0.35, 0.016), (3410, 0.14, 0.01)]), r, 0.0004)
    shell = strike(s, body([(415, 0.6, 0.05), (690, 0.45, 0.04), (1130, 0.2, 0.03)]), r, 0.0009, 0.001)
    return mix((full(snap), 0.5), (full(shell), 0.8), (full(strike(s, body([(980, 0.4, 0.02), (1630, 0.25, 0.015)]), r, 0.0005, back)), 0.32)), 0.2


# The glass tube of the lamps beside the way. The same for all of them, because it is what one is meant to know them by
TUBE = [(1127, 0.55, 1.1), (1132, 0.3, 0.9), (1843, 0.5, 0.75), (2718, 0.3, 0.5), (3790, 0.12, 0.3), (563, 0.3, 0.6)]


def lamp_on(r, number=1):
    """A lamp beside the way gets power: a relay goes over, a third of a second later the tube rings as it catches, and a warm hum rises to its pitch and is gone after two seconds.
    Fits GetBrightness() in StratumTrail.cpp. Only the relay differs between the three."""
    s = 2.8
    body = other(r, number)
    relay = strike(s, body([(760, 0.5, 0.035), (1290, 0.4, 0.025), (2310, 0.16, 0.012), (318, 0.7, 0.07), (187, 0.5, 0.09)]), r, 0.0007, 0.004)
    # At the first try it only ticks
    tick = strike(s, [(f, amount, 0.12 * decay) for f, amount, decay in TUBE], r, 0.0004, 0.05)
    ring = strike(s, TUBE, r, 0.0006, 0.29)
    hum = scaled(glide(s, lambda t: 100.0 * (0.74 + 0.26 * smooth((t - 0.26) / 0.55)), [(1, 0.6), (2, 1.0), (3, 0.75), (4, 0.55), (5, 0.3), (6, 0.25), (8, 0.12)]),
                 lambda t: 0.35 * smooth(t / 0.02) * (1 - smooth((t - 0.08) / 0.08)) + smooth((t - 0.28) / 0.35) * math.exp(-max(t - 0.75, 0.0) * 2.1))
    fizz = scaled(filtered(noise(s, r), 'band', 3300, 1.4), lambda t: smooth((t - 0.26) / 0.04) * math.exp(-max(t - 0.3, 0.0) * 9.0))
    return faded(mix((full(relay), 0.8), (full(tick), 0.22), (full(ring), 0.62), (full(hum), 0.5), (full(fizz), 0.08)), 0.5), 0.24


def lamp_cool(r):
    """What is left of a lamp that has gone out: its shell gets cold and ticks, a few times, slower and slower."""
    s = 7.0
    parts, t, gap = [], 0.05, 0.42
    while t < 5.8:
        k = r.uniform(0.94, 1.07)
        parts.append((full(strike(s, [(1310 * k, 0.4, 0.05), (2180 * k, 0.28, 0.035), (3390 * k, 0.1, 0.02), (520 * k, 0.3, 0.06)], r, 0.0005, t)), 0.9 * math.exp(-t / 3.4) * r.uniform(0.6, 1.0)))
        t += gap * r.uniform(0.8, 1.3)
        gap *= 1.35
    return mix(*parts), 0.11


def steam_burst(r):
    """A valve lets go: a knock, then steam under pressure that gets weaker and ends in a flutter."""
    s = 3.0

    def press(t):
        return smooth((t - 0.02) / 0.05) * (0.35 + 0.65 * math.exp(-1.5 * t)) * smooth((1.9 - t) / 0.9)

    jet = scaled(filtered(filtered(noise(s, r), 'high', lambda t: 900 + 700 * press(t)), 'low', 6200), press)
    body = scaled(filtered(noise(s, r), 'band', lambda t: 340 + 260 * press(t), 1.0), lambda t: press(t) * (0.8 + 0.2 * math.sin(math.tau * 23.0 * t)))
    knock = full(strike(s, [(212, 0.7, 0.05), (388, 0.5, 0.04), (940, 0.3, 0.02)], r, 0.0008, 0.02))
    x = mix((even(jet), 0.5), (even(body), 0.5), (knock, 0.8))
    return faded(far(pressed(x, 2.0), 1.0, 1.0, 2600, 0.15, 1.0), 0.8), 0.24


def chalk_stroke(r):
    """One stroke on concrete, from the top to the bottom: the chalk touches the wall, scrapes over the grain and is taken away."""
    s, begin, end = 0.8, 0.03, 0.56
    grain = scaled(filtered(filtered(noise(s, r), 'band', 2300, 0.9), 'low', 5200), lambda t: smooth((t - begin) / 0.03) * smooth((end - t) / 0.18) * (0.65 + 0.35 * math.sin(171 * t + 3 * math.sin(37 * t))))
    body = scaled(filtered(noise(s, r), 'band', 640, 1.1), lambda t: smooth((t - begin) / 0.03) * smooth((end - t) / 0.18))
    return mix((full(grain), 0.6), (full(body), 0.45), (full(strike(s, [(880, 0.5, 0.03), (1470, 0.3, 0.02), (390, 0.4, 0.04)], r, 0.0008, 0.012)), 0.7)), 0.17


def power_down(r):
    """The hum of a line that loses its power, over six seconds: lower and thinner, step by step, and at the end only air."""
    s = 9.0

    def pitch(t):
        return 58 - 25 * smooth(t / 5.6)

    def left(t):
        return smooth(t / 0.35) * (1 - smooth((t - 0.6) / 5.4))

    low = scaled(glide(s, pitch, [(1, 0.8), (2, 1.0), (2.008, 0.35), (3, 0.3)]), left)
    high = scaled(glide(s, pitch, [(4, 0.5), (6, 0.32), (8, 0.18), (10.02, 0.1)]), lambda t: left(t) * (1 - smooth(t / 3.2)))
    air = scaled(filtered(noise(s, r), 'low', 240, 0.7), lambda t: smooth(t / 1.0) * (1 - smooth((t - 3.0) / 5.0)))
    return faded(far(mix((full(low), 1.0), (full(high), 0.4), (full(air), 0.35)), 3.0, 1.6, 900, 0.3, 1.0), 2.5), 0.42


SOUNDS = {
    'Crank_Loop': crank_loop, 'Crank_Click': crank_click, 'Crank_Latch': crank_latch, 'Blinds_Loop': blinds_loop, 'Blinds_Clack': blinds_clack,
    'Works_Loop': works_loop, 'Wheel_Loop': wheel_loop, 'Chains_Loop': chains_loop, 'Chain_Tighten': chain_tighten, 'Dust_Fall': dust_fall,
    'Cistern_Loop': cistern_loop, 'Water_Drain_Loop': water_drain_loop, 'Water_Gate': water_gate, 'Water_Pipe_Loop': water_pipe_loop, 'Water_Sink_Loop': water_sink_loop,
    'Water_Plug_Loop': water_plug_loop, 'Water_Rain_Loop': water_rain_loop, 'Water_Gush': water_gush, 'Water_Choke': water_choke, 'Water_Settle': water_settle, 'Water_Gulp': water_gulp,
    'Fan_Loop': fan_loop, 'Wind_Strong_Loop': wind_strong_loop,
    'Layer_Loop': layer_loop, 'Pound_Loop': pound_loop, 'Block_Set': block_set, 'Weight_Strike': weight_strike,
    'Structure_Groan_1': lambda r: structure_groan(r, 1), 'Structure_Groan_2': lambda r: structure_groan(r, 2), 'Structure_Groan_3': lambda r: structure_groan(r, 3),
    'Structure_Groan_4': lambda r: structure_groan(r, 4), 'Structure_Groan_5': lambda r: structure_groan(r, 5),
    'Mist_Loop': mist_loop, 'Planet_Hall_Loop': planet_hall_loop, 'Train_Leave': train_leave,
    'Cells_Move_Start': cells_move_start, 'Cells_Move_Stop': cells_move_stop, 'Cable_Car_Loop': cable_car_loop,
    'Drips_Loop': drips_loop, 'Weld_Loop': weld_loop, 'Scrape_Loop': scrape_loop, 'Bolt_Stop': bolt_stop,
    'Stone_Set': stone_set, 'Mass_Set': mass_set, 'Rope_Roller': rope_roller, 'Town_Creak': town_creak, 'Fire_Loop': fire_loop,
    'Stove_Loop': stove_loop, 'Chimney_Loop': chimney_loop,
    'Lever_Grab': lever_grab, 'Lever_Tick': lever_tick, 'Lever_Set': lever_set, 'Lever_Back': lever_back, 'Lever_Room': lever_room, 'Chain_Tick': chain_tick,
    'Far_Load_Loop': far_load_loop,
    'Plate_Creak': plate_creak, 'Plate_Step': plate_step, 'Plate_Slip': plate_slip, 'Plate_Crash': plate_crash,
    'Hit_Deep': hit_deep,
    'Cord_Click': cord_click, 'Lamp_Cool': lamp_cool, 'Chalk_Stroke': chalk_stroke, 'Power_Down': power_down, 'Steam_Burst': steam_burst,
}
# S_<Name> and its sisters S_<Name>_2, S_<Name>_3 and so on: one of them plays at random
for family, make, count in (('Crank_Click', crank_click, 4), ('Blinds_Clack', blinds_clack, 4), ('Block_Set', block_set, 3), ('Weight_Strike', weight_strike, 3), ('Bolt_Stop', bolt_stop, 3), ('Stone_Set', stone_set, 3),
                            ('Mass_Set', mass_set, 2), ('Rope_Roller', rope_roller, 3), ('Town_Creak', town_creak, 3), ('Lever_Grab', lever_grab, 3), ('Lever_Tick', lever_tick, 5),
                            ('Lever_Set', lever_set, 3), ('Lever_Back', lever_back, 2), ('Lever_Room', lever_room, 3), ('Chain_Tick', chain_tick, 5), ('Plate_Creak', plate_creak, 3), ('Plate_Step', plate_step, 2),
                            ('Cord_Click', cord_click, 3), ('Water_Gush', water_gush, 3), ('Water_Choke', water_choke, 3)):
    for variant in range(2, count + 1):
        SOUNDS[f'{family}_{variant}'] = lambda r, make=make, variant=variant: make(r, variant)
# Counted from 1, like the steps
for family, make in (('Hit_Steel', hit_steel), ('Hit_Tin', hit_tin), ('Hit_Stone', hit_stone), ('Hit_Wood', hit_wood), ('Hit_Soft', hit_soft), ('Lamp_On', lamp_on)):
    for variant in range(1, 4 if family == 'Lamp_On' else 5):
        SOUNDS[f'{family}_{variant}'] = lambda r, make=make, variant=variant: make(r, variant)
for variant in range(1, len(PIPES) + 1):
    SOUNDS[f'Chime_{variant}'] = lambda r, variant=variant: chime(r, variant)
# The water of `drain`, `cistern` and `spiral`: the first guest found it far too loud in the headset, in the pipes and at the lake. All of it together, so near and far, loop and
# gate keep their distance to each other: 11 dB less. What else sounds in these halls went down by as much where it is placed. Without Water_Drain_Loop, the fall of `basin`.
# While the lake sinks another 5 dB less, or it is still louder there than the own steps and the lever
WATER, SINKING = 0.28, 0.16


def quieter(make, share):
    def made(r):
        sound, level = make(r)
        return sound, level * share
    return made


SOUNDS.update({name: quieter(make, SINKING if name in ('Water_Sink_Loop', 'Water_Plug_Loop', 'Water_Gate', 'Water_Gulp', 'Water_Settle') else WATER) for name, make in SOUNDS.items() if name.startswith('Water_') and name != 'Water_Drain_Loop'})
make_sounds.SOUNDS.update({name: centered(make) if name.endswith('_Loop') else make for name, make in SOUNDS.items()})


def write(name):
    # Its own function, so that a new process loads this file and knows the sounds above
    return make_sounds.write(name)


def main():
    chosen = sys.argv[1:] or list(SOUNDS)
    unknown = [n for n in chosen if n not in SOUNDS]
    if unknown:
        sys.exit(f'Unknown: {", ".join(unknown)}. Known: {", ".join(SOUNDS)}')
    os.makedirs(make_sounds.OUT, exist_ok=True)
    start = time.time()
    # Long ones first, so no single one is left over at the end
    chosen.sort(key=lambda n: not n.endswith('_Loop'))
    with multiprocessing.Pool(min(len(chosen), PROCESSES)) as pool:
        for name, seconds, peak, rms in pool.imap(write, chosen, chunksize=1):
            print(f'{name:18s} {seconds:6.2f} s   peak {20 * math.log10(peak):6.1f} dB   average {20 * math.log10(rms):6.1f} dB', flush=True)
    print(f'{len(chosen)} sounds in {time.time() - start:.0f} s: {make_sounds.OUT}')


if __name__ == '__main__':
    main()
