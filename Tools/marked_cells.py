"""Prints where the marked cells of a view check are: python Tools/marked_cells.py Saved/ViewChecks/<folder>/<time>_fighting.png ..."""
import sys

import find_flicker

for path in sys.argv[1:]:
    w, h, rows = find_flicker.read(path)
    cells = [(x, y) for y in range(0, h, 4) for x in range(0, w, 4) if tuple(rows[y][3 * x:3 * x + 3]) == (255, 0, 90)]
    print(path, len(cells), 'cells', cells[:12])
