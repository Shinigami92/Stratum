"""Loudness and brightness of recordings: python Tools/measure_sound.py <volume they were recorded at> <folder> [more folders]. Plain Python."""
import array
import math
import pathlib
import sys
import wave

volume = float(sys.argv[1])


def db(value):
    return 20 * math.log10(max(value, 1e-6))


def rms(values):
    return math.sqrt(sum(v * v for v in values) / max(1, len(values)))


print(f"{'recording':28} {'loud dB':>8} {'peak dB':>8} {'<300 Hz':>8} {'>2 kHz':>8} {'L-R dB':>7}   loudness every 0.5 s")
for path in sorted(p for folder in sys.argv[2:] for p in pathlib.Path(folder).glob('*.wav')):
    with wave.open(str(path)) as f:
        rate, channels = f.getframerate(), f.getnchannels()
        data = array.array('h', f.readframes(f.getnframes()))
    scale = 1 / 32768 / volume
    left = [v * scale for v in data[0::channels]]
    right = [v * scale for v in data[1::channels]] if channels > 1 else left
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
