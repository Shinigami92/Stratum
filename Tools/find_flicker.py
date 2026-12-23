"""Finds z-fighting in the pictures of a route run with -StratumRouteFlicker (pairs <name>.png and <name>_b.png). Plain Python, no packages.

    Tools/run_route.sh Flicker Tools/demo_route.txt -StratumRouteFlicker
    python Tools/find_flicker.py Saved/RouteTests/Flicker_Flat_1 Saved/RouteTests/Flicker_Flat_2

The second picture has another near clipping plane. That moves nothing, but the depth is rounded differently: fighting surfaces change their pattern.
Tools/flicker_control.txt shows that this works.
Lamps that switch on, moving parts and particles also show up, so look at the marked pictures (<name>_flicker.png).
"""
import multiprocessing
import pathlib
import struct
import sys
import zlib

LIMIT, CELL, SHARE = 6, 12, 0.08


def read(path):
    """Width, height and a list of RGB rows."""
    data, at, packed = pathlib.Path(path).read_bytes(), 8, b''
    while at < len(data):
        size, kind = struct.unpack('>I4s', data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if kind == b'IHDR':
            w, h, depth, color, _, _, _ = struct.unpack('>IIBBBBB', body)
            if depth != 8 or color not in (2, 6):
                raise ValueError(f'{path}: only 8 bit RGB or RGBA')
            n = 3 if color == 2 else 4
        elif kind == b'IDAT':
            packed += body
        at += size + 12
    raw, stride, rows, above = zlib.decompress(packed), w * n, [], bytearray(w * n)
    for y in range(h):
        kind, row = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if kind == 1:
            for i in range(n, stride):
                row[i] = (row[i] + row[i - n]) & 255
        elif kind == 2:
            row = bytearray((a + b) & 255 for a, b in zip(row, above))
        elif kind == 3:
            for i in range(stride):
                row[i] = (row[i] + (((row[i - n] if i >= n else 0) + above[i]) >> 1)) & 255
        elif kind == 4:
            for i in range(stride):
                a, b, c = (row[i - n], above[i], above[i - n]) if i >= n else (0, above[i], 0)
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(row)
        above = row
    if n == 4:
        for y, row in enumerate(rows):
            rgb = bytearray(w * 3)
            for k in range(3):
                rgb[k::3] = row[k::4]
            rows[y] = rgb
    return w, h, rows


def write(path, w, h, rows):
    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    pathlib.Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                                   + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + bytes(r) for r in rows), 6)) + chunk(b'IEND', b''))


def compare(second):
    first = second.with_name(second.name.replace('_b.png', '.png'))
    w, h, a = read(first)
    _, _, b = read(second)
    cells, changed = {}, 0
    for y in range(h):
        ra, rb = a[y], b[y]
        if ra == rb:
            continue
        for x in range(w):
            i = x * 3
            if abs(ra[i] - rb[i]) > LIMIT or abs(ra[i + 1] - rb[i + 1]) > LIMIT or abs(ra[i + 2] - rb[i + 2]) > LIMIT:
                changed += 1
                cells[(x // CELL, y // CELL)] = cells.get((x // CELL, y // CELL), 0) + 1
    bad = [c for c, count in cells.items() if count > SHARE * CELL * CELL]
    if bad:
        for cx, cy in bad:
            for k in range(CELL):
                for x, y in ((cx * CELL + k, cy * CELL), (cx * CELL + k, cy * CELL + CELL - 1), (cx * CELL, cy * CELL + k), (cx * CELL + CELL - 1, cy * CELL + k)):
                    if x < w and y < h:
                        a[y][x * 3:x * 3 + 3] = b'\xff\x00\x50'
        write(first.with_name(first.stem + '_flicker.png'), w, h, a)
    return f'{first.parent.name}/{first.stem}', changed * 100 / (w * h), len(bad)


if __name__ == '__main__':
    pictures = [p for folder in sys.argv[1:] for p in sorted(pathlib.Path(folder).glob('*_b.png'))]
    with multiprocessing.Pool(8) as pool:
        results = pool.map(compare, pictures, chunksize=1)
    for name, changed, bad in results:
        if bad:
            print(f'{name}: {changed:.2f} % of the pixels changed, {bad} suspicious cells')
    print(f'{sum(1 for r in results if r[2])} of {len(results)} pictures with suspicious places')
