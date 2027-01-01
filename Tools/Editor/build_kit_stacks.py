"""Builds what is special about the place `stacks` in /Game/Stratum/Greybox: a mountain of equal empty cells. Safe to run again. Needs build_kit.py and build_kit_things.py.
Units are cm. The sizes at the top are also read by place_stacks.py.

A cell is M x M x M. Its floor lies at a multiple of M, slabs and walls are WALL thick, so 270 are left inside.

SM_Stacks_Wall_A..E    3 cells wide, 6 high, for faces of the mountain. Faces +X, origin at the bottom center in the plane of the face. Its cells reach 285 behind it.
                       A to C have something in the cells, E is empty, for far away. In B and E some rows hang through. place_stacks.py also uses them larger than they are
SM_Stacks_Wall_Blind   the same size without cells: large plates, ribs and a few slits, where the eye can rest
SM_Stacks_Face_A/B     one such cell, open and shut
SM_Stacks_Face_Bed ... the same with something in it: Bed, Shelf, Cloth, Pipes, Broken
SM_Stacks_Face_Wide    two cells in one, the second one at +Y. _High: two floors in one
SM_Stacks_Lit_Bed ...  the inside of an open Face_A with a lamp below its ceiling and something in it: Bed, Shelf, Cloth, Table, Stove. No real light: what the lamp does to
                       walls and things, shadows too, is worked out here and stored in the vertex colors, M_Stacks_Lit adds the surface of the walls. Cloth hangs in front of its lamp
SM_Stacks_Lit_Home     the same, but somebody still lives there: M_Stacks_Lit_Warm
SM_Stacks_Frame        wall between two cells with a doorway of 160 x 236. 270 x 270, origin at the bottom center, faces +X and -X
SM_Stacks_Shut         the same without a doorway
SM_Stacks_Slit         the same with a window from 118 to 172, as wide as the wall allows
SM_Stacks_Lining       ribs, corners and pipes inside a cell, origin on the middle of its floor. No collision, leaves every wall free for a doorway
SM_Stacks_Stair        rises 300 over 600 along +X, 200 wide, with rails
SM_Stacks_Column       2 x 1 cells, 19 floors, for Lever_Column. Origin in the middle on the floor of its doorway, which leads through along Y
SM_Stacks_Fallen       5.5 cells in a row that fell over: 1650 along +X from the origin, one walks on top of it at z = 0
SM_Stacks_Tree         cables that grow out of the depth and spread into the cells around a hall of 18 x 18 m. Origin in the axis, z as in the place. Also _Olive and _Rust
SM_Stacks_Corbel       under a ledge, along +X from the wall
SM_Stacks_Moss         a fringe of 300 that hangs from an edge, up to 70 long. Origin in the middle of the edge, faces +X. No collision
SM_Stacks_Stripes      five slanted stripes of paint, 520 x 120, faces +X, origin in the middle: for the part that moves
SM_Stacks_Lamp         lamp of the trail, 25 behind its origin, because the real light sits in the origin. Faces +X
SM_Stacks_Load         a cell on four ropes below a trolley, origin on top of the rail
SM_Stacks_Model        the mountain once more, 40 cm high, made of small boxes
SM_Stacks_Vines        what grows out of a cell and hangs down in front of the ones below it: 280 wide, 1150 long. Origin on the lower edge of its cell, faces +X. No collision

M_Stacks_Wet, _Burnt, _Moss, _Ochre and _Slate have no mesh of their own: place_stacks.py gives them to whole blocks of the mountain, with TINTS below. surface_lib.py leaves them alone.
They are the concrete of kit_lib.py, but wet, and green where water stays. M_Stacks_Signal is the amber lamp of the column.
"""
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
from kit_lib import Shape, append_buffers, custom, existing, lib, material, mel, new_material, report, static_mesh

M = 300                         # a cell from middle of the wall to middle of the wall
WALL = 30
CLEAR = M - WALL
DOOR_W, DOOR_H = 160, 236       # doorways between cells
DEEP = 285                      # how far the cells of a face reach into the mountain
FRONT = 0.86                    # brightness of the faces, 1 is that of the panels. The mountain is darker than the cells the way leads through
COLUMN_BELOW, COLUMN_ABOVE = 11, 7      # floors of the column below and above its doorway
COLUMN_AIR = 20                 # around the column, 5 to the walls beside it
COLUMN_LIT = (('-x', 1, -1), ('-x', -1, 0), ('-x', -3, 0), ('-x', 2, -1), ('-x', 3, -1), ('-x', 5, 0), ('+x', 2, 0), ('+x', -3, -1))        # side, floor, half: rooms with a lamp, as deep as the column allows. See LIT in place_stacks.py
# The mountain, colder than the panels of this stratum, which have 0.50. The second number says how much grows on it
TINTS = {'Wet': ((0.385, 0.432, 0.432), 1.0), 'Slate': ((0.215, 0.248, 0.274), 0.8), 'Ochre': ((0.288, 0.248, 0.186), 0.9), 'Moss': ((0.190, 0.222, 0.165), 2.0), 'Burnt': ((0.050, 0.045, 0.042), 0.0)}
FALLEN = 1650                   # length of the fallen row
STAIR_W = 200
TREE_LOW, TREE_HIGH = -1200, 3900       # heights in the place between which the tree is there
HALF_HALL = 900                 # half the width of its hall
# The ledge around the hall, which no cable may cross at head height: (side, from, to along the wall, to the left as seen from the middle, floor at from, floor at to)
TREE_WAY = (('+y', 300, 900, 1500, 1500), ('-x', -900, -300, 1500, 1500), ('-x', -300, 300, 1500, 1800), ('-x', 300, 900, 1800, 1800),
            ('-y', -900, -300, 1800, 1800), ('-y', -300, 300, 1800, 2100), ('-y', 300, 900, 2100, 2100), ('+x', -900, -300, 2100, 2100), ('+x', -300, 300, 2100, 2400), ('+x', 300, 900, 2400, 2400))


class Cells:
    """Flat faces with a shade at every corner, written in one go: the depth of a cell is dark without any light being worked out. For static_mesh() in kit_lib.
    The shade goes into the vertex colors, where the materials of the kit expect the one of a relief."""

    def __init__(self):
        self.parts = []                 # (size, seed, faces)

    def part(self, size, tone=None):
        """What follows disappears together in the distance. The first part never does."""
        self.parts.append((size, tone if tone is not None else len(self.parts), []))
        return self

    def face(self, points, normal, shades):
        self.parts[-1][2].append((points, normal, shades if isinstance(shades, (list, tuple)) else [shades] * len(points)))

    def box(self, x0, x1, y0, y1, z0, z1, shade=1.0, skip='', back=None):
        """`skip`: sides that nobody sees, such as '-x'. `back`: shade at x0, if it is another one than at x1."""
        b = shade if back is None else back
        p = lambda x, y, z: ((x0, x1)[x], (y0, y1)[y], (z0, z1)[z])
        for name, normal, corners in (('-x', (-1, 0, 0), ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1))), ('+x', (1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
                                      ('-y', (0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))), ('+y', (0, 1, 0), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))),
                                      ('-z', (0, 0, -1), ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))), ('+z', (0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)))):
            if name not in skip:
                self.face([p(*c) for c in corners], normal, [shade if c[0] else b for c in corners])
        return self

    def inside(self, x0, x1, y0, y1, z0, z1, front, back):
        """A box open at x1, seen from inside. Dark at x0."""
        for normal, corners in (((0, 1, 0), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))), ((0, -1, 0), ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))),
                                ((0, 0, 1), ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))), ((0, 0, -1), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)))):
            k = 0.7 if normal[2] < 0 else 1.0
            self.face(corners, normal, [(front if c[0] == x1 else back) * k for c in corners])
        self.face(((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)), (1, 0, 0), back)
        return self

    def ring(self, x, outer, inner, shade):
        """A flat frame facing +X between two rectangles (y0, y1, z0, z1)."""
        a = [(x, outer[i], outer[j]) for i, j in ((0, 2), (1, 2), (1, 3), (0, 3))]
        b = [(x, inner[i], inner[j]) for i, j in ((0, 2), (1, 2), (1, 3), (0, 3))]
        for i in range(4):
            k = (i + 1) % 4
            self.face((a[i], a[k], b[k], b[i]), (1, 0, 0), shade)
        return self

    def beam(self, a, b, wide, high, shade, ends=True):
        """A bar from a to b with upright sides."""
        d = [b[k] - a[k] for k in range(3)]
        far = math.sqrt(sum(v * v for v in d))
        d = [v / far for v in d]
        flat = math.hypot(d[0], d[1])
        n = (-d[1] / flat, d[0] / flat, 0.0) if flat > 1e-6 else (0.0, 1.0, 0.0)
        u = (d[1] * n[2] - d[2] * n[1], d[2] * n[0] - d[0] * n[2], d[0] * n[1] - d[1] * n[0])
        corner = lambda p, i, j: tuple(p[k] + n[k] * wide / 2 * i + u[k] * high / 2 * j for k in range(3))
        less = lambda v: tuple(-q for q in v)
        for normal, (i0, j0), (i1, j1) in ((n, (1, -1), (1, 1)), (less(n), (-1, -1), (-1, 1)), (u, (-1, 1), (1, 1)), (less(u), (-1, -1), (1, -1))):
            self.face((corner(a, i0, j0), corner(b, i0, j0), corner(b, i1, j1), corner(a, i1, j1)), normal, shade * (0.7 if normal[2] < -0.5 else 1.0))
        if ends:
            for p, normal in ((a, less(d)), (b, tuple(d))):
                self.face((corner(p, -1, -1), corner(p, 1, -1), corner(p, 1, 1), corner(p, -1, 1)), normal, shade)
        return self

    def rod(self, points, radius, shade, sides=5):
        """A thin round thing along a list of points, open at its ends."""
        rings = []
        for i, p in enumerate(points):
            a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            d = [b[k] - a[k] for k in range(3)]
            far = math.sqrt(sum(v * v for v in d)) or 1.0
            d = [v / far for v in d]
            n = (-d[1], d[0], 0.0) if abs(d[2]) < 0.95 else (0.0, d[2], -d[1])
            q = math.sqrt(sum(v * v for v in n))
            n = [v / q for v in n]
            u = (d[1] * n[2] - d[2] * n[1], d[2] * n[0] - d[0] * n[2], d[0] * n[1] - d[1] * n[0])
            rings.append([[n[k] * math.cos(math.tau * j / sides) + u[k] * math.sin(math.tau * j / sides) for k in range(3)] for j in range(sides)])
        at = lambda i, j: tuple(points[i][k] + radius * rings[i][j][k] for k in range(3))
        for i in range(len(points) - 1):
            for j in range(sides):
                m = (j + 1) % sides
                normal = [rings[i][j][k] + rings[i][m][k] for k in range(3)]
                far = math.sqrt(sum(v * v for v in normal)) or 1.0
                self.face((at(i, j), at(i, m), at(i + 1, m), at(i + 1, j)), tuple(v / far for v in normal), shade)
        return self

    warp = None                         # moves every point: a row of cells that hangs through

    def separate(self):
        return []

    def mesh(self, error=0.0, meters=False):
        vertices, normals, triangles, colors = [], [], [], []
        for n, (size, tone, faces) in enumerate(self.parts):
            if n and size < error:
                continue
            tone = random.Random(tone).random()
            for points, normal, shades in faces:
                first = len(vertices)
                vertices += [self.warp(q) for q in points] if self.warp else points
                normals += [normal] * len(points)
                triangles += [(first, first + i, first + i + 1) for i in range(1, len(points) - 1)]
                colors += [unreal.LinearColor(max(s, 0.0) ** 1.6, tone, 1.0, 1.0) for s in shades]     # between how it is stored (sRGB) and how it is read
        m = unreal.new_object(unreal.DynamicMesh)
        append_buffers(m, vertices, normals, triangles)
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m


FILLINGS = ('bed', 'shelf', 'cloth', 'pipes', 'broken', 'boxes', 'table', 'bar', 'back', 'stove', 'empty')         # and 'home', only for SM_Stacks_Lit_Home


def filling(s, r, what, out, a, b, low, high, deep, front, tone):
    """What is in a cell between y = a and b and z = low and high, behind its front at x = `out`. Only shapes one still knows from 30 m away."""
    if out - deep < 215 and what in ('table', 'boxes', 'broken', 'pipes', 'stove'):        # no room for it
        what = 'shelf' if what in ('boxes', 'pipes') else 'cloth'
    dim = 0.36 * front
    flip = r.random() < 0.5
    side = (lambda y: a + b - y) if flip else (lambda y: y)     # the same thing at the other wall

    def box(x0, x1, y0, y1, z0, z1, shade, skip='', back=None):
        s.box(x0, x1, *sorted((side(y0), side(y1))), z0, z1, shade, skip, back)

    if what == 'bed':                                           # two beds, one above the other, at the back wall
        s.part(16, tone)
        x0, x1, y0, y1 = deep + 8, deep + 92, a + 8, min(a + 200, b - 14)
        for x in (x0, x1 - 6):
            for y in (y0, y1 - 6):
                box(x, x + 6, y, y + 6, low, low + 178, dim, '-z')
        gone = r.random() < 0.5
        for z in (low + 44, low + 126):
            box(x1 - 6, x1 - 1, y0 + 6, y1 - 6, z, z + 9, 1.2 * dim, '-y+y')
            if z < low + 100 or not gone:
                box(x0 + 4, x1 - 5, y0 + 5, y1 - 5, z + 6, z + 21, 0.8 * dim, '-y+y')
            else:                                               # its boards hang down on one side
                s.beam((x1 - 40, side(y0 + 12), z + 4), (x1 - 34, side(y1 - 50), low + 58), 62, 5, 0.9 * dim)
        s.part(8, tone)
        for z in (low + 80, low + 160):
            box(x0 + 6, x1 - 6, y0 + 1, y0 + 5, z, z + 6, dim, '-x+x')
    elif what == 'shelf':
        s.part(16, tone)
        x0, x1, y0, y1 = max(deep + 8, out - 235), out - 48, a + 2, a + 42
        for x in (x0, x1 - 6):
            box(x, x + 6, y0, y1, low, low + 205, dim, '-z')
        n = r.randrange(4)
        for i, z in enumerate((26, 78, 130, 182)):
            if i == n:                                          # this board came down
                s.beam((x0 + 8, side((y0 + y1) / 2), low + z), (x1 - 12, side((y0 + y1) / 2 + 18), low + z - 46), y1 - y0 - 4, 4, 1.1 * dim)
                continue
            box(x0 + 5, x1 - 5, y0, y1, low + z, low + z + 5, 1.1 * dim, '-x+x')
            x = x0 + r.uniform(8, 60)
            while x < x1 - 50 and r.random() < 0.75:
                w, h = r.uniform(18, 44), r.uniform(14, 38)
                box(x, x + w, y0 + 4, y1 - r.uniform(2, 12), low + z + 5, low + z + 5 + h, 0.8 * dim, '-z')
                x += w + r.uniform(3, 50)
    elif what == 'cloth':                                       # hung up to dry, a long time ago
        s.part(8, tone)
        x, z = out - r.uniform(44, 80), high - r.uniform(14, 30)
        s.beam((x, a, z), (x + r.uniform(-14, 14), b, z - r.uniform(0, 14)), 4, 4, dim, False)
        y = a + r.uniform(8, 30)
        while y < b - 60:
            wide, long = r.uniform(46, 86), r.uniform(90, 185)
            wide = min(wide, b - 8 - y)
            s.part(30, r.randrange(1 << 20))
            shade = r.uniform(0.55, 0.85) * front
            line = [(x + r.uniform(-7, 7), y + wide * i / 4) for i in range(5)]
            foot = [(q + r.uniform(-9, 9), v + r.uniform(-4, 4), max(z - long * r.uniform(0.86, 1.0), low + 6)) for q, v in line]
            for (p, q), (v, w) in zip(zip(line, line[1:]), zip(foot, foot[1:])):
                n = (q[1] - p[1], p[0] - q[0])
                far = math.hypot(*n)
                n = (n[0] / far, n[1] / far, 0.0)
                for turn, k in ((1, 1.0), (-1, 0.5)):
                    s.face(((*p, z), (*q, z), w, v), tuple(turn * c for c in n), [0.8 * k * shade, 0.8 * k * shade, k * shade, k * shade])
            y += wide + r.uniform(4, 60)
    elif what == 'pipes':
        s.part(18, tone)
        x = deep + 30
        for i in range(r.randint(2, 3)):
            y, w = a + 34 + 52 * i + r.uniform(-8, 8), r.uniform(9, 17)
            turn = high - r.uniform(40, 110)
            if i == 1 or r.random() < 0.4:                      # goes up and out through the side
                s.rod([(x, side(y), low), (x, side(y), turn - 14), (x, side(y + 14), turn), (x, side(b), turn)], w, dim, 6)
            else:
                s.rod([(x, side(y), low), (x, side(y), high)], w, dim, 6)
            box(x - w - 3, x + w + 3, y - w - 3, y + w + 3, low + 60 + 40 * i, low + 72 + 40 * i, 1.3 * dim)
        s.part(10, tone)
        y, z = side(a + 86), low + 118                          # a wheel to turn, at the middle one
        s.rod([(x + 34, y + 24 * math.cos(math.tau * i / 8), z + 24 * math.sin(math.tau * i / 8)) for i in range(9)], 2.6, 1.6 * dim, 4)
        s.beam((x + 8, y, z), (x + 34, y, z), 6, 6, dim)
        s.beam((x + 34, y - 23, z), (x + 34, y + 23, z), 4, 4, 1.4 * dim, False)
    elif what == 'broken':                                      # the slab above came down on one side
        s.part(60, tone)
        x0, x1 = deep + 6, out - r.uniform(26, 60)
        top, foot = high - r.uniform(0, 40), low + r.uniform(8, 40)
        s.beam((x0, (a + b) / 2, top), (x1, (a + b) / 2 + r.uniform(-8, 8), foot), b - a - r.uniform(14, 60), 17, 0.62 * front)
        s.part(12, tone)
        for _ in range(4):
            y, w = r.uniform(a + 20, b - 70), r.uniform(18, 50)
            s.box(x1 - r.uniform(0, 50), min(x1 + r.uniform(8, 24), out - 4), y, y + w, low, low + r.uniform(10, 34), 0.5 * front, '-z')
        for _ in range(4):
            y = r.uniform(a + 30, b - 30)
            s.beam((x1 - 4, y, foot), (min(x1 + 34, out - 2), y + r.uniform(-14, 14), foot + r.uniform(4, 46)), 2.4, 2.4, 0.25 * front, False)
    elif what == 'boxes':                                       # some of them on top of each other
        s.part(16, tone)
        y = a + r.uniform(6, 50)
        for _ in range(r.randint(2, 4)):
            w, h, d = r.uniform(38, 84), r.uniform(34, 74), r.uniform(40, 80)
            if y + w > b - 6:
                break
            x = deep + r.uniform(10, 60)
            box(x, x + d, y, y + w, low, low + h, 0.8 * dim, '-z', 0.10)
            if r.random() < 0.55:
                k = r.uniform(0.5, 0.85)
                box(x + 6, x + 6 + d * k, y + 5, y + 5 + w * k, low + h, low + h + r.uniform(24, 50), 0.95 * dim, '-z', 0.12)
            y += w + r.uniform(3, 34)
    elif what == 'table':                                       # and a chair that fell over
        s.part(16, tone)
        x0, y0 = deep + 60, a + 30
        box(x0, x0 + 78, y0, y0 + 128, low + 72, low + 78, 1.2 * dim)
        for x in (x0 + 4, x0 + 70):
            for y in (y0 + 5, y0 + 119):
                box(x, x + 5, y, y + 5, low, low + 73, dim, '-z+z')
        box(x0 + 20, x0 + 50, y0 + 20, y0 + 58, low + 78, low + 104, 0.9 * dim, '-z')
        s.beam((x0 + 92, side(y0 + 60), low + 22), (x0 + 96, side(y0 + 104), low + 24), 44, 5, 1.1 * dim)
        s.beam((x0 + 74, side(y0 + 104), low + 23), (x0 + 118, side(y0 + 106), low + 25), 6, 44, dim)
        for x in (76, 110):
            s.beam((x0 + x, side(y0 + 60), low + 42), (x0 + x, side(y0 + 18), low + 44), 4, 4, dim, False)
    elif what == 'stove':                                       # its pipe goes up and out through the side. Beside it what was left to burn
        s.part(24, tone)
        x, y = deep + 78, a + 78
        s.rod([(x, side(y), low + 16), (x, side(y), low + 98)], 31, 0.7 * dim, 8)
        box(x - 36, x + 36, y - 36, y + 36, low + 98, low + 105, dim)
        box(x + 24, x + 33, y - 15, y + 15, low + 34, low + 62, 1.7 * dim, '-x')
        s.rod([(x, side(y), low + 104), (x, side(y), high - 52), (x, side(y + 12), high - 38), (x, side(b), high - 38)], 9, 1.1 * dim, 6)
        s.part(12, tone)
        for q in ((x - 24, y - 24), (x + 18, y - 24), (x - 24, y + 18), (x + 18, y + 18)):
            box(q[0], q[0] + 6, q[1], q[1] + 6, low, low + 18, dim, '-z')
        for i in range(7):
            z = low + 12 * (i // 3) + 1
            box(deep + 14 + 3 * (i % 2), deep + 88 + 5 * (i % 3), y + 74 + 13 * (i % 3) + 4 * (i // 3), y + 85 + 13 * (i % 3) + 4 * (i // 3), z, z + 11, (1.0 + 0.16 * (i % 3)) * dim)
    elif what == 'home':                                        # behind the lamp on the left a bed, a table on the right, and all that one needs
        s.part(16, tone)
        x0, x1 = deep + 6, deep + 96
        s.box(x0, x1, a + 4, a + 150, low + 6, low + 40, 0.9 * dim, '-z').box(x0, x1 - 3, a + 5, a + 148, low + 40, low + 54, 1.5 * dim, '-z')
        s.part(16, tone + 11).box(x0 + 1, x1 + 5, a + 44, a + 152, low + 34, low + 60, 2.3 * dim, '-z')                                   # a blanket that hangs over, a pillow
        s.part(10, tone + 5).box(x0 + 14, x1 - 16, a + 9, a + 38, low + 54, low + 66, 2.8 * dim, '-z')
        s.part(12, tone + 3).box(deep + 1, deep + 26, a + 12, a + 158, low + 128, low + 133, 1.3 * dim)                                 # a board with jars and books
        y = a + 18
        for i in range(9):
            w, h = r.uniform(8, 16), r.uniform(12, 27)
            s.part(9, tone + 20 + i).box(deep + 5, deep + 21, y, y + w, low + 133, low + 133 + h, r.uniform(0.8, 2.6) * dim, '-z')
            y += w + r.choice((0.6, 0.6, 7))
        s.part(20, tone + 4).box(deep + 1, deep + 3, b - 96, b - 34, low + 122, low + 166, 2.4 * dim).box(deep + 1, deep + 2.5, b - 118, b - 104, low + 140, low + 158, 2.0 * dim)      # pictures
        x0, y0 = deep + 96, b - 96
        s.part(16, tone + 2).box(x0, x0 + 82, y0, y0 + 90, low + 70, low + 75, 1.5 * dim)
        for x in (x0 + 3, x0 + 74):
            for y in (y0 + 4, y0 + 81):
                s.box(x, x + 5, y, y + 5, low, low + 71, dim, '-z+z')
        s.part(9, tone + 7).rod([(x0 + 30, y0 + 34, low + 75), (x0 + 30, y0 + 34, low + 92)], 9, 2.4 * dim, 8)
        s.part(9, tone + 8).box(x0 + 52, x0 + 72, y0 + 20, y0 + 46, low + 75, low + 79, 2.6 * dim).box(x0 + 14, x0 + 22, y0 + 60, y0 + 68, low + 75, low + 85, 2.2 * dim)
        s.part(12, tone + 9)                                    # a stool, and a coat on a nail
        s.box(x0 + 22, x0 + 54, y0 - 48, y0 - 16, low + 41, low + 45, 1.5 * dim)
        for x, y in ((x0 + 24, y0 - 46), (x0 + 48, y0 - 46), (x0 + 24, y0 - 22), (x0 + 48, y0 - 22)):
            s.box(x, x + 4, y, y + 4, low, low + 42, dim, '-z+z')
        s.part(20, tone + 13).box(out - 120, out - 78, b - 9, b - 1, low + 62, low + 168, 1.2 * dim, '-y')
        s.part(14, tone + 6)                                    # pots on the edge, the leaves are SM_Stacks_Moss
        for y in (a + 40, a + 74, b - 60):
            s.rod([(out - 24, y, low), (out - 24, y, low + 22)], 11, 1.6 * dim, 8)
    elif what == 'bar':                                         # a bar across, with something that hung on it
        s.part(10, tone)
        z = high - r.uniform(20, 60)
        s.box(out - 60, out - 52, a, b, z, z + 8, 0.3 * front, '-y+y')
        for _ in range(r.randint(1, 3)):
            y, long = r.uniform(a + 20, b - 20), r.uniform(40, 170)
            s.box(out - 58, out - 54, y, y + 4, z - long, z, 0.22 * front, '+z')
    elif what == 'back' and deep < out - 150:                   # a wall in the depth, with a doorway
        s.part(10, tone)
        s.box(deep + 60, deep + 72, a, a + (b - a) * 0.3, low, high, 0.10, '-x-y').box(deep + 60, deep + 72, a + (b - a) * 0.72, b, low, high, 0.10, '-x+y')


def cell(s, r, y0, y1, z0, z1, out, kind, around=(0, 0, 0, 0), limit=-DEEP, depth=None, what=None):
    """One cell of a face. `out`: how far its front stands out of the plane, below 0 it stands back. `around`: the same for the ones at -y, +y, below, above.
    `kind`: 'open', 'shut', 'half', 'low' or 'slit'. `what`: one of FILLINGS, else by chance. 'none': as simple as it can be, for far away."""
    tone = r.randrange(1 << 20)
    front = FRONT * r.uniform(0.72, 1.12)
    s.part(1000, tone)
    for (normal, corners), other in zip((((0, -1, 0), ((y0, z0), (y0, z1))), ((0, 1, 0), ((y1, z0), (y1, z1))), ((0, 0, -1), ((y0, z0), (y1, z0))), ((0, 0, 1), ((y0, z1), (y1, z1)))), around):
        if out > other:                                     # what stands out shows its side
            (a, b), low = corners, other
            shade = front * (0.45 if normal[2] < 0 else 0.8)
            s.face(((low, *a), (out, *a), (out, *b), (low, *b)), normal, [0.5 * shade, shade, shade, 0.5 * shade])
    t = r.choice((12, 15, 15, 20))
    if kind == 'shut' or z1 - z0 < 110:
        s.ring(out, (y0, y1, z0, z1), (y0 + t, y1 - t, z0 + t, z1 - t), front)
        d = r.choice((8, 12, 24))
        s.inside(out - d, out, y0 + t, y1 - t, z0 + t, z1 - t, 0.5 * front, 0.42 * front)
        if z1 - z0 >= 110 and what != 'none':
            s.part(6, tone)
            for z in range(int(z0 + t + 30), int(z1 - t - 20), 74):
                s.box(out - d, out - d + 5, y0 + t + 6, y1 - t - 6, z, z + 22, 0.55 * front, '-x')
        return
    s.ring(out, (y0, y1, z0, z1), (y0 + t, y1 - t, z0 + t, z1 - t), front)
    deep = max(limit, out - (depth or r.choice((285, 285, 230, 140))))
    s.inside(deep, out, y0 + t, y1 - t, z0 + t, z1 - t, 0.42 * front, 0.05)
    a, b, low, high = y0 + t, y1 - t, z0 + t, z1 - t
    if kind == 'half':                                      # a shutter that came down halfway
        s.box(out - 22, out - 14, a, b, low + (high - low) * r.uniform(0.35, 0.6), high, 0.55 * front, '-x-y+y+z')
    elif kind == 'low':                                     # a parapet
        s.box(out - 30, out - 6, a, b, low, low + 95, 0.6 * front, '-x-y+y-z')
    elif kind == 'slit':
        s.box(out - 26, out - 10, a, b, low, low + 108, 0.6 * front, '-x-y+y-z').box(out - 26, out - 10, a, b, low + 158, high, 0.6 * front, '-x-y+y+z')
    if what is None:
        what = r.choice(FILLINGS)
    if high - low > 190 or what in ('boxes', 'empty'):
        filling(s, r, what, out, a, b, low, min(high, low + 280), deep, front, tone)
    if high - low > 400 and what != 'none':                                    # two floors in one: half of a floor is left between them, and a ladder up to it
        z = low + 268
        s.part(1000, tone).box(deep, out - 105, a, b, z, z + 16, 0.6 * front, '-x-y+y', 0.06)
        s.part(12, tone)
        y = b - 46
        for q in (y, y + 34):
            s.beam((out - 40, q, low), (out - 98, q, z + 60), 5, 5, 0.4 * front, False)
        for i in range(9):
            t = (i + 0.6) / 9.6
            s.beam((out - 40 - 58 * t, y, low + (z + 60 - low) * t), (out - 40 - 58 * t, y + 34, low + (z + 60 - low) * t), 3.5, 3.5, 0.4 * front, False)
        filling(s, r, r.choice(('bed', 'boxes', 'cloth')), out - 100, a, b, z + 16, high, deep, front, tone)


def sagging(z0, z1, much, lean):
    """Rows of cells between two heights that hang through in the middle or fall to one side. Nothing opens above or below them, the next ones are only a bit lower or higher."""
    def warp(q):
        x, y, z = q
        t = min(max((z - z0) / 300, 0), max(min((z1 - z) / 300, 1), 0), 1)
        belly = 1 - (y / 450) ** 2 if abs(y) < 450 else 0
        return x, y, z + t * (much * belly + lean * math.sin(math.pi * y / 450))
    return warp


def wall(seed, wide=(), high=(), warp=None, filled=True, cables=0):
    """3 x 6 cells. Every column of them was put there on its own: some stand half a floor higher, some stand out. `wide`: (column, row) that is one with its neighbor at +Y,
    `high`: one with that above it. `filled`: with something in the cells, and `cables` from one to another."""
    r = random.Random(seed)
    fill = random.Random(seed * 7 + 1)
    s = Cells().part(1000)
    s.warp = warp
    even = {c for q, _ in wide for c in (q, q + 1)}
    columns = []
    for c in range(3):
        phase = 0 if c in even else r.choice((0, 0, 0, 120, 150, 190))
        cuts = sorted({0, 6 * M, *(phase + M * i for i in range(7) if 40 < phase + M * i < 6 * M - 40)})
        for q, row in high:
            if q == c:
                cuts.pop(row + 1)
        base = 0 if c in even else r.choice((0, 0, -25, 30, 55))
        columns.append([[z0, z1, base + (r.choice((70, 115, -70)) if r.random() < 0.16 else r.choice((0, 0, 0, 6)))] for z0, z1 in zip(cuts, cuts[1:])])
    bag = []
    for c, column in enumerate(columns):
        y0 = (c - 1.5) * M
        for i, (z0, z1, out) in enumerate(column):
            if (c - 1, i) in wide:
                continue
            double = (c, i) in wide
            if double:
                columns[c + 1][i][2] = out

            edge = min(-60, out - 60)                       # the sides of the whole wall, for where the next one stands back. Only here: a second strip in the same plane flickers

            def beside(k):
                if not 0 <= k < 3:
                    return edge
                return min((o for a, b, o in columns[k] if min(b, z1) - max(a, z0) > 5), default=0)
            around = (beside(c - 1), beside(c + 2 if double else c + 1), column[i - 1][2] if i else edge, column[i + 1][2] if i + 1 < len(column) else edge)
            kind = r.choices(('open', 'shut', 'half', 'low', 'slit'), (56, 13, 12, 10, 9))[0]
            if double or z1 - z0 > 400:
                kind = 'open'
            what = 'none'
            if filled:                                      # all of them once before one comes again
                if not bag:
                    bag = list(FILLINGS) + ['empty']
                    fill.shuffle(bag)
                what = bag.pop() if kind != 'shut' else 'empty'
            cell(s, r, y0, y0 + (2 if double else 1) * M, z0, z1, out, kind, around, what=what)
    for n in range(cables):                                 # tied from one cell to another, over all that is between them
        y0, y1 = (fill.choice((-1.5, -0.5, 0.5)) * M + fill.uniform(40, 260) for _ in (0, 1))
        z0 = fill.uniform(700, 1700)
        z1 = z0 - fill.uniform(100, 600)
        sag, w = fill.uniform(60, 220), fill.choice((2.6, 3.4, 4.6))
        s.part(9, n)
        s.rod([(118 * math.sin(math.pi * min(max(t / 6, 0.09), 0.91)) ** 0.35 + 6 if 0 < t < 6 else -50, y0 + (y1 - y0) * t / 6, z0 + (z1 - z0) * t / 6 - 4 * sag * t / 6 * (1 - t / 6)) for t in range(7)], w, 0.2 * FRONT, 5)
    # Pipes run down over several floors, held by a clamp at every one
    for _ in range(2 if filled else 0):
        y, w = r.choice((-1.5, -0.5, 0.5)) * M + r.uniform(4, 30), r.uniform(5, 11)
        z0 = r.randint(0, 2) * M + 20
        z1 = z0 + r.randint(2, 3) * M
        top = 64 + w
        s.part(16, _).box(top, top + 1.6 * w, y - w, y + w, z0, z1, 0.45 * FRONT, '')
        for z in range(int(z0) + 40, int(z1), M):
            s.box(-20, top + 2, y - w - 3, y + w + 3, z, z + 12, 0.4 * FRONT, '-x')
    return s


def face(kind, seed, what='empty', wide=1, high=1):
    r = random.Random(seed)
    s = Cells().part(1000)
    cell(s, r, -M / 2, (wide - 0.5) * M, 0, high * M, 0, kind, (-60,) * 4, depth=DEEP, what=what)          # room for SM_Stacks_Glow
    if wide > 1:                                            # what belongs into the other half
        filling(s, r, 'shelf', 0, M / 2, 1.5 * M - 16, 16, M - 16, -DEEP, FRONT, seed)
    return s


class Lit:
    """The walls of an open cell and what stands in it, as a lamp below its ceiling lights them. For static_mesh() in kit_lib.
    Red is the light, green is random for every part and 1 for the lamp, blue says how the surface lies: 0 floor, 0.05 a wall along X, 0.2 the back wall, 1 a thing."""

    def __init__(self, seed, what, lamp=(-120.0, 0.0, 262.0), long=42.0):
        r = random.Random(seed)
        self.lamp, self.long = lamp, long
        self.x, self.y, self.z = (-DEEP + 4, -4), (-M / 2 + 21, M / 2 - 21), (21, M - 21)
        walls, things = Cells().part(1000), Cells().part(1000)
        walls.inside(*self.x, *self.y, *self.z, 1.0, 1.0)
        filling(things, r, what, -8, *self.y, *self.z, self.x[0], FRONT, seed)
        self.faces = [(1000, 0, points, normal, None) for points, normal, _ in walls.parts[0][2]]
        for size, tone, faces in things.parts:
            tone = 0.05 + 0.7 * random.Random(tone).random()
            self.faces += [(size, tone, points, normal, min(1.6 * sum(shades) / len(shades), 1.0)) for points, normal, shades in faces]
        self.shadows = []                               # triangles that stand in the way of the light
        for _, _, points, _, k in self.faces:
            if k is not None:
                for i in range(1, len(points) - 1):
                    a, b, c = points[0], points[i], points[i + 1]
                    self.shadows.append((a, [b[q] - a[q] for q in range(3)], [c[q] - a[q] for q in range(3)]))

    def separate(self):
        return []

    def hidden(self, p, d):
        """Is there anything between p and p + d?"""
        for a, u, v in self.shadows:
            h = (d[1] * v[2] - d[2] * v[1], d[2] * v[0] - d[0] * v[2], d[0] * v[1] - d[1] * v[0])
            k = u[0] * h[0] + u[1] * h[1] + u[2] * h[2]
            if abs(k) < 1e-6:
                continue
            s = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
            m = (s[0] * h[0] + s[1] * h[1] + s[2] * h[2]) / k
            if not 0 <= m <= 1:
                continue
            q = (s[1] * u[2] - s[2] * u[1], s[2] * u[0] - s[0] * u[2], s[0] * u[1] - s[1] * u[0])
            n = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / k
            if n >= 0 and m + n <= 1 and 0.001 < (v[0] * q[0] + v[1] * q[1] + v[2] * q[2]) / k < 1:
                return True
        return False

    def light(self, p, n):
        corner = 1.0
        for k, sides in enumerate((self.x[:1], self.y, self.z)):
            if abs(n[k]) < 0.5:
                for v in sides:
                    corner *= 1.0 - 0.32 * math.exp(-abs(p[k] - v) / 13.0)
        total = 0.0
        for y in (-self.long * 0.66, 0.0, self.long * 0.66):
            d = [self.lamp[0] - p[0], self.lamp[1] + y - p[1], self.lamp[2] - 6 - p[2]]
            far = math.sqrt(sum(v * v for v in d)) or 1.0
            facing = sum(d[k] * n[k] for k in range(3)) / far
            if facing > 0 and not self.hidden([p[k] + 0.6 * n[k] for k in range(3)], d):
                total += facing * (0.30 + 0.70 * max(d[2] / far, 0)) / (1.0 + far * far / 9500.0) / 3
        return min((1.7 * total + (0.075 if n[2] > -0.5 else 0.11)) * corner, 1.0)

    def mesh(self, error=0.0, meters=False):
        step = max(21.0 + 5.0 * error, 21.0)
        vertices, normals, triangles, colors, known = [], [], [], [], {}

        def add(points, n, tone, plane, k):
            first = len(vertices)
            for q in points:
                at = tuple(round(v, 2) for v in q)
                if (at, n) not in known:
                    known[at, n] = self.light(q, n)
                vertices.append(q)
                normals.append(n)
                colors.append(unreal.LinearColor(known[at, n] * k, tone, plane, 1.0))
            triangles.extend((first, first + i, first + i + 1) for i in range(1, len(points) - 1))

        for size, tone, points, n, k in self.faces:
            if size < error:
                continue
            n = tuple(n)
            plane = 1.0 if k is not None else 0.0 if abs(n[2]) > 0.5 else 0.2 if abs(n[0]) > 0.5 else 0.05
            if len(points) != 4:
                add(points, n, tone, plane, k or 1.0)
                continue
            a, b, c, d = points
            u = max(1, round(max(math.dist(a, b), math.dist(d, c)) / step))
            v = max(1, round(max(math.dist(b, c), math.dist(a, d)) / step))
            at = lambda i, j: tuple((a[q] * (1 - i / u) + b[q] * i / u) * (1 - j / v) + (d[q] * (1 - i / u) + c[q] * i / u) * j / v for q in range(3))
            for i in range(u):
                for j in range(v):
                    add((at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)), n, tone, plane, k or 1.0)
        x, y, z = self.lamp
        case = Cells().part(30).box(x - 9, x + 9, y - self.long - 4, y + self.long + 4, z, z + 9).part(30).box(x - 5, x + 5, y - self.long, y + self.long, z - 5, z, skip='+z')
        for i, (_, _, faces) in enumerate(case.parts):          # what it hangs in, and the lamp itself
            for points, n, _ in faces:
                first = len(vertices)
                vertices += points
                normals += [n] * 4
                colors += [unreal.LinearColor(1.0, 1.0, 1.0, 1.0) if i else unreal.LinearColor(0.02, 0.3, 1.0, 1.0)] * 4
                triangles += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
        m = unreal.new_object(unreal.DynamicMesh)
        append_buffers(m, vertices, normals, triangles)
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m


def blind(seed):
    """Three wide and six high like the others, without a cell: plates that stand out a little, ribs over two or three floors, a row of slits, and boxes that hang on it."""
    r = random.Random(seed)
    s = Cells().part(1000)
    wide, high = 1.5 * M, 6 * M
    s.box(-60, 0, -wide, wide, 0, high, 0.55 * FRONT, '-x')
    z = 0
    for h in (r.sample((420, 360, 540, 480), 4)):
        y = -wide
        for w in r.sample((280, 380, 240), 3):
            out, shade = r.choice((6, 14, 14, 30, 52)), FRONT * r.uniform(0.62, 1.0)
            s.part(1000, int(z + y)).box(0, out, y + 5, y + w - 5, z + 5, z + h - 5, shade, '-x', 0.4 * shade)
            if r.random() < 0.3:                        # a slit in it, black
                s.part(26, 3).box(out, out + 7, y + 30, y + w - 30, z + 0.62 * h, z + 0.62 * h + 34, 0.7 * FRONT, '-x').box(out + 7, out + 7.6, y + 37, y + w - 37, z + 0.62 * h + 7, z + 0.62 * h + 27, 0.05, '-x')
            y += w
        z += h
    for _ in range(3):
        y, z, h = r.uniform(-wide + 40, wide - 40), r.choice((0, 420, 700)), r.choice((600, 900, 1080))
        s.part(20, _).box(40, 66, y - 13, y + 13, z, min(z + h, high), 0.9 * FRONT, '-x', 0.4)
    for _ in range(4):
        y, z = r.uniform(-wide + 60, wide - 60), r.uniform(80, high - 160)
        s.part(40, _ + 9).box(0, r.uniform(60, 92), y - 40, y + 40, z, z + r.uniform(50, 90), 0.8 * FRONT, '-x', 0.4)
    y = r.uniform(-300, 300)
    s.part(12, 5).rod([(70, y, 0), (70, y, high)], 8, 0.4 * FRONT, 6)
    return s


def small_leaf(s, r, at, down, size, shade):
    """One leaf, bent along its middle. `down`: 0 lies on an edge, 1 hangs."""
    turn, tilt = r.uniform(-1.0, 1.0) * (1.0 if down else 3.1), (0.25 + 1.05 * down) * r.uniform(0.75, 1.15) * (1 if down else -0.6)
    e = (-math.sin(turn), math.cos(turn), r.uniform(-0.3, 0.3))
    d = (math.cos(tilt) * math.cos(turn), math.cos(tilt) * math.sin(turn), -math.sin(tilt))
    n = (math.sin(tilt) * math.cos(turn), math.sin(tilt) * math.sin(turn), math.cos(tilt))
    w, h = 0.30 * size * r.uniform(0.8, 1.2), size
    bow = lambda t: 0.30 * t * (1 - t)              # how far its middle line rises
    line = lambda t, side: tuple(at[k] + t * h * d[k] + bow(t) * h * n[k] + side * (w * e[k] + 0.22 * w * n[k]) for k in range(3))
    for side in (-1, 1):                            # a pointed oval in two halves that lean against each other
        points = (tuple(at), line(0.27, side), line(0.62, 0.78 * side), tuple(at[k] + h * d[k] for k in range(3)))
        lean = kit_lib.unit(tuple(n[k] - 0.45 * side * e[k] for k in range(3)))
        s.face(points, lean, [0.5 * shade, 0.85 * shade, shade, min(1.1 * shade, 1.0)])
        s.face(points, tuple(-v for v in lean), 0.5 * shade)


def moss():
    """Small leaves over an edge, and short strings of them that hang down, longest in two or three places."""
    r = random.Random(52)
    s = Cells().part(1000)
    long = lambda y: 9 + 30 * max(math.sin(y / 37 + 1.0), 0) ** 2 + 30 * max(math.sin(y / 71 - 0.6), 0) ** 3

    def leaf(at, down, size, shade):
        small_leaf(s, r, at, down, size, shade)

    for i in range(120):                                # on the edge: many where it hangs far down, few elsewhere
        y = r.uniform(-146, 146)
        reach = 6 + 0.62 * long(y)
        x = 3 - reach * r.random() ** 1.6
        s.part(1000 if i % 3 == 0 else 1.6, i)
        leaf((x, y, r.uniform(0.6, 2.2) + (2.0 if x > -8 else 0)), 0.0 if x < -4 else 0.45, r.uniform(7, 13), r.uniform(0.55, 1.0))
    for i in range(34):
        y = r.uniform(-144, 144)
        h, lean = long(y) * r.uniform(0.6, 1.25), r.uniform(-5, 5)
        s.part(1000 if i % 3 == 0 else 2.6, i)
        for q in range(max(2, round(h / 8))):
            z = -8 * q - r.uniform(0, 5)
            leaf((r.uniform(3, 8), y + lean * z / -40 + r.uniform(-4, 4), z), 1.0, r.uniform(8, 14) * (1 + 0.15 * z / 60), r.uniform(0.45, 1.0) * (1 + 0.3 * z / 70))
    return s


def stripes():
    s = Cells().part(1000)
    for i in range(5):
        y = -260 + 104 * i
        s.face(((0.8, y, -60), (0.8, y + 46, -60), (0.8, y + 104, 60), (0.8, y + 58, 60)), (1, 0, 0), 1.0)
    return s


def frame():
    s, c = Shape(), Shape()
    side = (CLEAR - DOOR_W) / 2
    for y in (-1, 1):
        s.box(0, y * (DOOR_W / 2 + side / 2), CLEAR / 2, WALL - 4, side, CLEAR, bevel=1.5)
        c.box(0, y * (DOOR_W / 2 + side / 2), CLEAR / 2, WALL, side, CLEAR)
        s.box(0, y * (DOOR_W / 2 + 5), DOOR_H / 2 + 4, WALL + 6, 13, DOOR_H + 8, size=8, bevel=1.5)
        s.box(0, y * (DOOR_W / 2 - 9), DOOR_H - 9, WALL - 8, 30, 8, roll=y * 45, size=8)             # the upper corners
        for x in (-1, 1):
            s.box(x * (WALL / 2 - 1), y * (CLEAR / 2 - 16), 62, 5, 14, 96, size=3, bevel=1.0)       # plates, and the box a pipe comes out of
            s.box(x * (WALL / 2), y * (CLEAR / 2 - 16), 150, 7, 16, 22, size=3, bevel=1.0)
    s.box(0, 0, (DOOR_H + CLEAR) / 2, WALL - 5, DOOR_W + 2, CLEAR - DOOR_H, bevel=1.5)
    c.box(0, 0, (DOOR_H + CLEAR) / 2, WALL, DOOR_W, CLEAR - DOOR_H)
    s.box(0, 0, DOOR_H + 6, WALL + 7, DOOR_W + 24, 12, size=8, bevel=1.5)
    s.box(0, 0, 0.6, WALL + 12, DOOR_W, 1.6, size=2)                                            # the sill, worn down by nobody
    return s, c


def shut(window):
    s, c = Shape(), Shape()
    low, high = 118, 172
    edge = CLEAR / 2 - 14
    for y in (-1, 1):
        s.box(0, y * (CLEAR / 2 - 9), CLEAR / 2, WALL - 4, 18, CLEAR, bevel=1.5)
    for z in (9, CLEAR - 9):
        s.box(0, 0, z, WALL - 5, CLEAR - 30, 18, bevel=1.5)
    pieces = ((18, low), (high, CLEAR - 18)) if window else ((18, CLEAR - 18),)
    for a, b in pieces:
        s.box(0, 0, (a + b) / 2, 12, 2 * edge, b - a + 2)
        c.box(0, 0, (a + b) / 2 + (-9 if a == 18 else 9) * bool(window), WALL, CLEAR, b - a + 18 + 18 * (not window))
        n = max(2, round((b - a) / 27))
        for i in range(n):
            z = a + (b - a) * (i + 0.5) / n
            s.box(0, 0, z, 19 + i % 2, 2 * edge - 4, (b - a) / n * 0.55, size=4, bevel=1.5)
    if window:
        for z in (low, high):
            s.box(0, 0, z, WALL + 5, CLEAR - 34, 7, size=6, bevel=1.5)
        for x in (-1, 1):
            c.box(0, x * (CLEAR / 2 - 8), (low + high) / 2, WALL, 16, high - low + 4)
    return s, c


def lining():
    """Against the ceiling and into the corners of a cell. Nothing hangs lower than 250."""
    s = Shape()
    h = CLEAR / 2
    s.box(0, 0, CLEAR - 5, 2 * h - 2, 12, 11, bevel=1.5)
    for y in (-88, 88):
        s.box(0, y, CLEAR - 4, 2 * h - 4, 8, 9, size=9, bevel=1.0)
    for x in (-h + 5, h - 5):
        s.box(x, 0, CLEAR - 7, 11, 2 * h - 3, 15, size=11, bevel=1.5)
        for y in (-h + 5, h - 5):
            s.box(x, y, CLEAR / 2 - 6, 12, 12, CLEAR - 12, size=12, bevel=1.5)
            s.box(x, y, 7, 16, 16, 14, size=12, bevel=1.0)
    s.tube(h - 16, -h + 17, CLEAR / 2 - 4, 2.2, CLEAR - 12, 10, size=4).tube(h - 16, -h + 23, CLEAR / 2 - 4, 1.5, CLEAR - 12, 8, size=3)
    s.tube(0, -h + 17, CLEAR - 13, 2.2, 2 * h - 30, 10, pitch=90, size=4)
    for x in (-70, 10, 80):
        s.box(x, -h + 17, CLEAR - 8, 5, 9, 14, size=4)
    s.box(-40, -h + 18, CLEAR - 16, 18, 14, 12, size=8, bevel=1.0)
    return s


def stair():
    s, c = Shape(), Shape()
    steps = 16
    rise, run = M / steps, 2 * M / steps
    long, angle = math.hypot(M, 2 * M), math.degrees(math.atan2(M, 2 * M))
    w = STAIR_W / 2
    for i in range(steps):
        s.box(run * (i + 0.5), 0, rise * (i + 1) - 3, run + 3, STAIR_W - 6, 6, bevel=1.0, size=20)
        s.box(run * i + 2, 0, rise * (i + 0.5) - 2, 2, STAIR_W - 14, rise - 5, size=20)
    for y in (-1, 1):
        s.box(M, y * (w - 5), M / 2 - 16, long, 9, 34, pitch=angle, bevel=1.5)
        for h in (52, 104):
            s.tube(M, y * (w - 5), M / 2 + h, 2.4, long, 10, pitch=angle + 90, size=8)
        for i in range(5):
            x = 40 + i * 130
            s.box(x, y * (w - 5), x / 2 + 50, 5, 5, 106, size=8)
        c.box(M, y * (w - 5), M / 2 + 45, long, 9, 120, pitch=angle)
    lean = math.radians(angle)
    c.box(M + 10 * math.sin(lean), 0, M / 2 - 10 * math.cos(lean), long, STAIR_W, 20, pitch=angle)
    return s, c


def column():
    """Faces on all four sides, and two empty cells one walks through."""
    r = random.Random(77)
    s, c = Cells(), Shape()
    hx, hy = M / 2 - COLUMN_AIR, M - COLUMN_AIR
    turn = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}

    def side(name, u0, u1, z0, z1, kind, out=0):
        """A cell on one of the sides, made as if it faced +X and turned there."""
        nx, ny = turn[name]
        reach = hx if nx else hy
        one = Cells()
        lit = kind == 'lit'                             # its walls and what is in it is SM_Stacks_Lit_*, place_stacks.py
        cell(one, r, u0, u1, z0, z1, out, 'open' if lit else kind, limit=-2 * hx + 50 if lit else -hx + 6 if nx else -200, depth=DEEP if lit else None, what='empty' if lit else None)
        for size, tone, faces in one.parts:
            s.part(size, tone)
            for points, n, shades in faces:
                s.face([((x + reach) * nx - y * ny, (x + reach) * ny + y * nx, z) for x, y, z in points], (n[0] * nx - n[1] * ny, n[0] * ny + n[1] * nx, n[2]), shades)

    low, high = -COLUMN_BELOW * M - WALL, COLUMN_ABOVE * M + CLEAR
    s.part(1000).box(-hx, hx, -hy, hy, low, low + 1, 0.1, '+z-x+x-y+y').box(-hx, hx, -hy, hy, high - 1, high, 0.8 * FRONT, '-z-x+x-y+y')
    for k in range(-COLUMN_BELOW, COLUMN_ABOVE + 1):
        z0 = k * M - WALL
        for name in ('+x', '-x'):
            for u in (-1, 0):
                if k:
                    kind = r.choice(('open', 'open', 'half', 'low', 'slit', 'shut'))
                    other = ('-x' if name == '+x' else '+x', k, -1 - u)       # behind it
                    side(name, u * hy, (u + 1) * hy, z0, z0 + M, 'lit' if (name, k, u) in COLUMN_LIT else 'shut' if other in COLUMN_LIT else kind)
        for name in ('+y', '-y'):
            if k:
                side(name, -hx, hx, z0, z0 + M, 'shut' if abs(k) < 3 else r.choice(('shut', 'open', 'half')))
    # The two cells of the doorway: walls with a window to both sides, slabs, and the wall between them
    t = 16
    for x in (-1, 1):
        a, b = sorted((x * hx, x * (hx - t)))
        for y0, y1, z0, z1 in ((-hy, hy, -WALL, 118), (-hy, hy, 172, M - WALL), (-hy, -hy + 30, 117, 173), (hy - 30, hy, 117, 173), (-28, 28, 117, 173)):
            s.part(1000, 5).box(a, b, y0, y1, z0, z1, 0.8)
        c.box((a + b) / 2, 0, M / 2 - WALL, t, 2 * hy, M)
    s.part(1000, 6).box(-hx, hx, -hy, hy, -WALL, 0, 0.75, '-z').box(-hx + 1, hx - 1, -hy, hy, CLEAR, CLEAR + 1, 0.5, '+z')
    for y0, y1 in ((-13, 13), (-hy, -hy + 14), (hy - 14, hy)):
        for x in (-1, 1):
            a, b = sorted((x * (DOOR_W / 2 - 4), x * (hx - t + 1)))
            s.part(1000, 7).box(a, b, y0, y1, 0, CLEAR, 0.85)
            c.box((a + b) / 2, (y0 + y1) / 2, CLEAR / 2, b - a, y1 - y0, CLEAR)
        s.part(1000, 8).box(-DOOR_W / 2 + 4, DOOR_W / 2 - 4, y0, y1, DOOR_H, CLEAR, 0.85)
    s.part(6, 9)
    for y in (-hy / 2 - 60, -hy / 2 + 60, hy / 2 - 60, hy / 2 + 60):
        s.box(-hx + t, hx - t, y - 5, y + 5, CLEAR - 10, CLEAR + 0.5, 0.6, '+z')
    c.box(0, 0, (low + 0) / 2, 2 * hx, 2 * hy, -low)
    c.box(0, 0, (CLEAR + high) / 2, 2 * hx, 2 * hy, high - CLEAR)
    return s, c


def fallen():
    """Its cells lie on the side: what was the floor is now a wall."""
    r = random.Random(31)
    s = Cells().part(1000)
    n = 5.5
    s.box(0, FALLEN, -M / 2, M / 2, -M, 0, 0.8, '-y+y')
    for y in (-1, 1):
        x = 0.0
        while x < FALLEN - 10:
            x1 = min(x + M, FALLEN)
            one = Cells()
            cell(one, r, x, x1, -M, 0, 0, r.choice(('open', 'open', 'open', 'shut', 'low')), limit=-M / 2 + 4)
            for size, tone, faces in one.parts:
                s.part(size, tone)
                for points, k, shades in faces:
                    s.face([(q, y * (p + M / 2), z) for p, q, z in points], (k[1], y * k[0], k[2]), shades)
            x = x1
    s.part(6, 3)
    for i in range(1, 6):                       # joints, and edges to hold on to with the feet
        s.box(i * M - 7, i * M + 7, -M / 2 + 4, M / 2 - 4, -1, 3.0, 0.62, '-z')
    s.part(12, 4)
    for y in (-1, 1):
        s.box(2, FALLEN - 2, *sorted((y * (M / 2 - 13), y * (M / 2 + 3))), -30, 5, 0.9)
    return s, Shape().box(FALLEN / 2, 0, -M / 2, FALLEN, M, M)


def tree(ends=None):
    """Black, olive and rusty: returns three shapes. The last one also has the clamps. `ends`: a list that gets the last three points and the radius of every cable that goes into a wall"""
    r = random.Random(9)
    more = random.Random(10)
    black, olive, rust = Shape(), Shape(), Shape()

    def clamps(points, thick, first):
        """Every few meters something holds it."""
        way, due = 0.0, first
        for a, b in zip(points, points[1:]):
            far = math.dist(a, b)
            while due < way + far:
                t = (due - way) / far
                q = [a[k] + (b[k] - a[k]) * t for k in range(3)]
                d = [(b[k] - a[k]) / far for k in range(3)]
                wide = more.choice((3.5, 5.0, 9.0))
                rust.path([tuple(q[k] - d[k] * wide for k in range(3)), tuple(q[k] + d[k] * wide for k in range(3))], thick + 1.6, 8, size=9)
                due += more.uniform(190, 460)
            way += far

    def blocked(side, u, z):
        """Would a cable that meets this wall here be in the way of a head or a foot?"""
        for name, a, b, floor_a, floor_b in TREE_WAY:
            if name == side and min(a, b) - 60 <= u <= max(a, b) + 60:
                f = floor_a + (floor_b - floor_a) * min(max((u - a) / (b - a), 0), 1)
                if f - 60 < z < f + 330:
                    return True
        return False

    out = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}
    n = 0
    while n < 84:
        side = r.choice(list(out))
        nx, ny = out[side]
        u, z = r.uniform(-840, 840), min(r.triangular(1250, TREE_HIGH + 150, 2700), TREE_HIGH)
        if blocked(side, u, z):
            continue
        thick = r.choice((3.5, 3.5, 5, 5, 7, 10, 14)) * (1.0 if n > 8 else 1.4)
        start, spin = r.uniform(0, 360), r.uniform(-90, 90)
        leave = z - r.uniform(350, 900)                 # where it leaves the trunk
        leave = max(leave, 700)
        points = []
        steps = 8
        for i in range(steps + 1):
            t = i / steps
            h = TREE_LOW + (leave - TREE_LOW) * t
            wide = 58 + 55 * abs(1 - 2 * min(max((h + 200) / 1900, 0), 1)) ** 2 + 10 * math.sin(n * 1.7 + 5 * t)
            a = math.radians(start + spin * t)
            points.append((wide * math.cos(a), wide * math.sin(a), h))
        p = points[-1]
        z = z // M * M + min(max(z % M, 46), 246)       # between two floors, not into one
        end = (nx * (HALF_HALL + 60) - ny * u, ny * (HALF_HALL + 60) + nx * u, z)
        far = math.dist(p[:2], end[:2])
        sag = r.uniform(0.02, 0.16) * far
        high = leave + 0.55 * (z - leave)
        for i in range(1, 11):                          # up along the trunk first, then out, then it hangs
            t = i / 10
            q = [(1 - t) ** 2 * p[k] + 2 * t * (1 - t) * ((0.75 * p[k] + 0.25 * end[k]) if k < 2 else high + 0.5 * (z - leave)) + t * t * end[k] for k in range(3)]
            q[2] -= sag * 4 * t * t * (1 - t)
            points.append(tuple(q))
        # Not through the way below or beside its end
        if any(blocked(name, -q[0] * out[name][1] + q[1] * out[name][0], q[2]) for q in points[-5:] for name in out
               if q[0] * out[name][0] + q[1] * out[name][1] > HALF_HALL - 235):
            continue
        torn = n % 8 == 5
        if torn:                                        # it came off its wall, hangs down and shows what is in it
            points = points[:-more.choice((2, 3))]
            q, w = points[-1], points[-2]
            d = [q[k] - w[k] for k in range(3)]
            for k, drop in ((0.5, 40), (0.7, 130), (0.75, more.uniform(210, 330))):
                points.append((q[0] + d[0] * k, q[1] + d[1] * k, q[2] - drop))
            for _ in range(2):                          # it bends there, it is not broken: every corner is cut twice
                bend = [points[-6]]
                for a, b in zip(points[-6:], points[-5:]):
                    bend += [tuple(a[k] + (b[k] - a[k]) * t for k in range(3)) for t in (0.25, 0.75)]
                points = [*points[:-6], *bend, points[-1]]
            q = points[-1]
            for i in range(6):
                t = math.tau * i / 6 + n
                c, k = thick * 0.55 * math.cos(t), thick * 0.55 * math.sin(t)
                long, wide = more.uniform(22, 60), more.uniform(1.6, 4.2)
                rust.path([(q[0] + c, q[1] + k, q[2] + 6), (q[0] + c * wide * 0.6, q[1] + k * wide * 0.6, q[2] - 0.5 * long), (q[0] + c * wide, q[1] + k * wide, q[2] - long * more.uniform(0.7, 1.0))],
                          max(0.16 * thick, 0.8), 5, size=9)
        else:                                           # on to the back wall of its cell
            points.append((nx * (HALF_HALL + DEEP - 6) - ny * u, ny * (HALF_HALL + DEEP - 6) + nx * u, z // M * M + max(z % M - more.uniform(30, 120), 40)))
            if ends is not None:
                ends.append((points[-3:], thick))
        s = olive if n % 5 == 2 else rust if n % 11 == 4 else black
        s.path(points, thick, 12 if thick >= 9 else 8, size=max(2.2 * thick, 12))
        if thick >= 7:
            clamps(points[4:], thick, more.uniform(60, 300))
        n += 1
    for h in (-700, 150, 720):                          # what holds the trunk together
        black.lathe(0, 0, h, [(70, 0), (128, 0), (128, 24), (70, 24)], 16, size=60)
    for h in (-420, 420, 1010, 1300):
        rust.lathe(0, 0, h, [(60, 0), (118, 0), (118, 9), (60, 9)], 16, size=30)
    return black, olive, rust


def gland():
    """A ring around a cable that goes into a wall, for a cable with a radius of 10. The wall is x = 0, +X points out of it"""
    s = Shape().tube(1.0, 0, 0, 23, 3.0, 20, pitch=90, size=30)
    n = 20
    for radius, thick, x in ((15.4, 1.8, 3.0), (21.6, 0.9, 2.4)):
        s.path([(x, radius * math.cos(math.tau * i / n), radius * math.sin(math.tau * i / n)) for i in range(n + 1)], thick, 6, size=14)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        s.tube(3.2, 18.6 * math.cos(a), 18.6 * math.sin(a), 1.5, 2.2, 6, pitch=90, size=4)
    return s


def gland_dark():
    """The dark between that ring and the cable"""
    return Shape().tube(2.4, 0, 0, 15, 0.8, 18, pitch=90, size=30)


def corbel():
    """Under a ledge. Its slope runs down to the wall at x = 0, the ledge lies at z = 0 on it."""
    s = Cells().part(1000)
    a, b = (-8, -168), (172, -30)
    for y in (-1, 1):
        s.face(((a[0], y * 15, 0), (b[0], y * 15, 0), (b[0], y * 15, b[1]), (a[0], y * 15, a[1])), (0, y, 0), [0.75, 0.8, 0.8, 0.6])
    far = math.hypot(b[0] - a[0], b[1] - a[1])
    n = ((b[1] - a[1]) / far, 0, -(b[0] - a[0]) / far)
    s.face(((a[0], -15, a[1]), (a[0], 15, a[1]), (b[0], 15, b[1]), (b[0], -15, b[1])), n, [0.4, 0.4, 0.55, 0.55])
    s.face(((b[0], -15, 0), (b[0], 15, 0), (b[0], 15, b[1]), (b[0], -15, b[1])), (1, 0, 0), 0.85)
    s.part(14).box(-6, 5, -24, 24, -186, 0, 0.7, '-x+z')                    # a plate on the wall, and one below the ledge
    s.box(4, 176, -22, 22, -7, 0, 0.7, '-x+z')
    return s


def vines():
    """Strands with leaves, thick at the edge they grow over and thin further down. Flat faces that are bent, both sides of them drawn."""
    r = random.Random(41)
    s = Cells().part(1000)
    for q in range(5):                                      # what holds together over the edge
        y, w, long = -120 + 58 * q + r.uniform(-12, 12), r.uniform(56, 84), r.uniform(70, 240)
        x = r.uniform(9, 24)
        for i in range(46):                                 # many small leaves, close together at the edge and few further back and further down
            t = r.random() ** 1.7
            lies = i % 3 != 0
            at = (x - 96 * t, y + r.uniform(-0.62, 0.62) * w, r.uniform(0.8, 4.5)) if lies else (x + 4 + 6 * t, y + r.uniform(-0.5, 0.5) * w * (1 - 0.5 * t), 2 - long * t)
            s.part(1000 if i % 4 == 0 else 6, i)
            small_leaf(s, r, at, 0.0 if lies else 1.0, r.uniform(12, 22), r.uniform(0.55, 1.0) * (1 - 0.35 * t))
        s.part(1000)
    for n in range(19):
        y, long = r.uniform(-136, 136), 1150 * r.uniform(0.16, 1.0) ** 1.35
        x, sway = r.uniform(12, 40), r.uniform(-34, 34)
        s.part(16 if n % 3 else 30, n)
        steps = max(2, round(long / 85))
        at = lambda t: (x + 6 * math.sin(5 * t + n), y + sway * t * t, 2 - long * t)
        s.rod([at(i / 3) for i in range(4)], 1.6, 0.35, 3)
        for i in range(steps):
            t = (i + r.uniform(0.1, 0.9)) / steps
            c, w, h, turn = at(t), r.uniform(20, 44) * (1.15 - 0.6 * t), r.uniform(46, 96), r.uniform(-0.9, 0.9)
            e, d = (-math.sin(turn), math.cos(turn), 0.0), (0.28 * math.cos(turn), 0.28 * math.sin(turn), -0.96)
            normal = (math.cos(turn) * 0.96, math.sin(turn) * 0.96, 0.28)
            shade = r.uniform(0.55, 1.0) * (1 - 0.25 * t)
            edge = lambda f, side: tuple(c[k] + f * h * d[k] + side * w / 2 * (e[k] + 0.25 * normal[k]) for k in range(3))
            for side in (-1, 1):
                leaf = (tuple(c), edge(0.26, side), edge(0.60, 0.74 * side), tuple(c[k] + h * d[k] for k in range(3)))
                lean = kit_lib.unit(tuple(normal[k] - 0.4 * side * e[k] for k in range(3)))
                s.face(leaf, lean, [0.6 * shade, 0.85 * shade, shade, min(1.1 * shade, 1.0)])
                s.face(leaf, tuple(-v for v in lean), 0.5 * shade)
    return s


def lamp():
    return Shape().box(-19, 0, 0, 7, 150, 30)


def lamp_case():
    s = Shape().box(-24, 0, 0, 4, 172, 46, bevel=1.0)
    for y in (-1, 1):
        s.box(-17, y * 81, 0, 14, 8, 40, bevel=1.0)
    for z in (-1, 1):
        s.box(-18, 0, z * 19.5, 12, 168, 5, bevel=1.0)
    return s


def load():
    """Hangs 1500 below its trolley. The cell is empty like all others."""
    r = random.Random(5)
    s = Cells().part(1000)
    h = M / 2
    top = -1500
    for turn in range(4):
        c, k = round(math.cos(math.pi / 2 * turn)), round(math.sin(math.pi / 2 * turn))
        one = Cells()
        cell(one, r, -h, h, 0, M, 0, ('open', 'shut', 'open', 'low')[turn], limit=-h + 5)
        for size, tone, faces in one.parts:
            s.part(size, tone)
            for points, n, shades in faces:
                s.face([((x + h) * c - y * k, (x + h) * k + y * c, z + top - M) for x, y, z in points], (n[0] * c - n[1] * k, n[0] * k + n[1] * c, n[2]), shades)
    s.part(1000, 1).box(-h, h, -h, h, top - 1, top, FRONT, '-x+x-y+y-z').box(-h, h, -h, h, top - M, top - M + 1, 0.2, '-x+x-y+y+z')
    for x in (-1, 1):
        for y in (-1, 1):
            s.box(x * 120 - 5, x * 120 + 5, y * 120 - 5, y * 120 + 5, top, -60, 0.12, '-z+z')
    s.box(-150, 150, -150, 150, -66, -40, 0.14)
    for x in (-1, 1):
        s.box(x * 110 - 26, x * 110 + 26, -40, 40, -41, 6, 0.16)
    return s


def model():
    """Somebody had a lot of small boxes and a lot of time."""
    r = random.Random(12)
    s = Shape().box(0, 0, 0.8, 66, 46, 1.6)
    for i in range(-4, 5):
        for j in range(-3, 4):
            x, y = i * 6.4 + r.uniform(-0.3, 0.3), j * 5.8 + r.uniform(-0.3, 0.3)
            if j == -1 and i > -5:
                continue                                    # the cut
            top = 7.5 - 1.05 * abs(i + 0.6) - 1.15 * abs(j) + r.uniform(-0.8, 0.8)
            z = 1.6
            for _ in range(max(0, round(top))):
                s.box(x + r.uniform(-0.5, 0.5), y + r.uniform(-0.5, 0.5), z + 1.95, 5.9, 5.3, 3.8, yaw=r.uniform(-4, 4), size=5)
                z += 3.95
    for x, y, a in ((27, 16, 25), (31, 9, -40), (-30, -14, 10), (22, -19, 70)):
        s.box(x, y, 3.55, 5.9, 5.3, 3.8, yaw=a, size=5)
    return s


LIT = '''
// The light is in the mesh, stored as sRGB. Everything else is only what the walls are made of
const float light = pow(saturate(Shade.r), 2.2);
const float seed = floor(Instance * 255.0 + 0.5) + Room;       // Room: for what is not an instance, custom primitive data 0
const float2 p = Shade.b > 0.37 ? Pos.yz : Shade.b > 0.13 ? Pos.xz : Pos.xy;
const float2 at = p / 270.0 + float2(0.37, 0.59) * seed;
const float3 grain = 2.0 * Texture2DSample(BC, BCSampler, at).rgb;
const float3 cloud = Texture2DSample(Clouds, CloudsSampler, float2(p.x / 170.0, p.y / 520.0) + float2(0.23, 0.71) * seed).rgb;
if (Shade.g > 0.98) return Lamp * 1.15;
float3 color;
if (Shade.b > 0.74)
    color = lerp(float3(0.66, 0.50, 0.36), float3(0.40, 0.50, 0.50), frac(Shade.g * 6.7)) * lerp(0.7, 1.1, grain.g);
else
{
    color = float3(0.74, 0.76, 0.72) * grain * lerp(0.45, 1.15, smoothstep(0.32, 0.62, cloud.r));      // water ran down here
    const float edge = 104.0 + 26.0 * frac(seed * 0.37);
    if (Shade.b > 0.13 && frac(seed * 0.618) > 0.3)                                                     // once painted up to the hips
        color *= Pos.z < edge ? lerp(float3(0.36, 0.52, 0.47), float3(1.0, 1.0, 1.0), 0.7 * smoothstep(0.50, 0.58, cloud.g)) : (float3)(Pos.z < edge + 4.0 ? 0.35 : 1.0);
}
return Lamp * Power * light * color * lerp(0.6, 1.1, frac(seed * 0.279 + 0.5));
'''


def lit_material(name, lamp, power):
    """Unlit, because the light is baked into the mesh."""
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)
    place = node(unreal.MaterialExpressionVertexInterpolator, -700, 0)
    if not mel.connect_material_expressions(node(unreal.MaterialExpressionLocalPosition, -900, 0), '', place, ''):
        raise RuntimeError(f'{name}: local position was not connected')

    def texture(which, kind, y):
        asset = lib.load_asset(f'{kit_lib.TEXTURES}/T_{which}')
        if not asset:
            raise RuntimeError(f'T_{which} is missing. Run build_textures.py first.')
        return node(unreal.MaterialExpressionTextureObject, -900, y, texture=asset, sampler_type=getattr(unreal.MaterialSamplerType, f'SAMPLERTYPE_{kind}')), ''

    light = custom(node, LIT.replace('Power', str(power)), unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=(place, ''), Shade=(node(unreal.MaterialExpressionVertexColor, -900, 200), ''),
                   Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 400), ''),
                   Room=(node(unreal.MaterialExpressionScalarParameter, -900, 450, parameter_name='Room', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0), ''),
                   Lamp=(node(unreal.MaterialExpressionConstant3Vector, -900, 500, constant=unreal.LinearColor(*lamp, 1)), ''),
                   BC=texture('Concrete_BC', 'COLOR', 600), Clouds=texture('Noise', 'LINEAR_COLOR', 800))
    if not mel.connect_material_property(light, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: color was not connected')
    mel.recompile_material(mat)
    lib.save_loaded_asset(mat)
    return mat


# Two more layers of clouds over the surface of kit_lib.py: where it is wet it is dark and shines, and where water stays something grows. Down the walls in streaks, on floors in patches
GROWN = ('return color;', """const float3 streaks = Texture2DSample(Clouds, CloudsSampler, wall > 0.0 ? p / float2(120.0, 700.0) : p / 310.0).rgb;
const float level = 0.04 * saturate(N.z);
const float wet = smoothstep(0.45, 0.63, 0.5 * (clouds.g + clouds2.b) + 0.30 * (streaks.r - 0.5) + level);
float grown = saturate(4.0 * Growth) * smoothstep(0.54, 0.72, 0.5 * (clouds.b + clouds2.r) + 0.45 * (streaks.g - 0.5) + 0.09 * (Growth - 1.0) + level);
grown *= 0.5 + 0.5 * smoothstep(0.80, 1.15, bc.g + 0.6 * (grown - 0.5));        // up close it follows the grain of the concrete
color *= 1.0 - 0.36 * wet;
Rough = lerp(Rough, 0.30, 0.75 * wet);
color = lerp(color, float3(0.058, 0.088, 0.034) * (0.5 + streaks.b) * (0.5 + 0.5 * bc.g), 0.72 * grown);
Rough = lerp(Rough, 0.95, grown);
return color;""")


def own_material(name, growth, **look):
    """kit_lib.material() with GROWN in it. It is checked, because kit_lib.py belongs to everybody."""
    plain = kit_lib.SURFACE
    old, new = GROWN
    if plain.count(old) != 1:
        raise RuntimeError(f'{name}: the surface in kit_lib.py has changed, "{old}" is not there once')
    try:
        kit_lib.SURFACE = plain.replace(old, new.replace('Growth', str(growth)))
        return kit_lib.material(name, **look)
    finally:
        kit_lib.SURFACE = plain


RESULT = None
if __name__ != 'build_kit_stacks':          # place_stacks.py only wants the sizes
    concrete, metal, cable = existing('M_Concrete'), existing('M_Metal'), existing('M_Cable')
    paper = existing('M_Paper')
    trail = material('M_Stacks_Lamp', (0.0, 0.0, 0.0), 1.0, emissive=(4.6, 3.9, 2.9))       # a warm white, so the trail is not one of the cold cells
    cold, warm = lit_material('M_Stacks_Lit', (0.62, 0.80, 0.82), 0.30), lit_material('M_Stacks_Lit_Warm', (1.0, 0.68, 0.40), 0.50)
    material('M_Stacks_Signal', (0.0, 0.0, 0.0), 1.0, emissive=(1.3, 0.40, 0.055))
    paint = material('M_Stacks_Paint', (0.170, 0.046, 0.030), 0.6, texture='Paint', tile=200.0, rust=True)

    meshes = {}

    def add(name, shape, mat, collision=None, **options):
        meshes[name] = static_mesh(name, shape, mat, collision, **options)

    whole = Shape().box(-DEEP / 2 - 5, 0, 3 * M, DEEP - 10, 3 * M, 6 * M)
    for letter, seed, more in (('A', 1, dict(high=((0, 2),), cables=2)), ('B', 6, dict(warp=sagging(150, 1350, -46, 0), cables=3)), ('C', 14, dict(wide=((1, 3),), cables=1)),
                               ('E', 33, dict(warp=sagging(300, 1500, -34, 0), wide=((0, 1),), filled=False))):
        add(f'SM_Stacks_Wall_{letter}', wall(seed, **more), concrete, whole)
    add('SM_Stacks_Wall_Blind', blind(61), concrete, whole)
    single = Shape().box(-DEEP / 2 - 5, 0, M / 2, DEEP - 10, M, M)
    add('SM_Stacks_Face_A', face('open', 3), concrete, single)
    for what, seed in (('Bed', 4), ('Shelf', 11), ('Cloth', 5), ('Pipes', 8), ('Broken', 2)):
        add(f'SM_Stacks_Face_{what}', face('open', seed, what.lower()), concrete, single)
    add('SM_Stacks_Face_Wide', face('open', 21, 'bed', wide=2), concrete, Shape().box(-DEEP / 2 - 5, M / 2, M / 2, DEEP - 10, 2 * M, M))
    add('SM_Stacks_Face_High', face('open', 23, 'table', high=2), concrete, Shape().box(-DEEP / 2 - 5, 0, M, DEEP - 10, M, 2 * M))
    add('SM_Stacks_Face_B', face('shut', 4), concrete, single)
    for what, seed, *where in (('Bed', 4), ('Shelf', 12), ('Cloth', 5, (-205.0, 20.0, 262.0)), ('Table', 16), ('Stove', 13, (-105.0, 30.0, 262.0))):
        add(f'SM_Stacks_Lit_{what}', Lit(seed, what.lower(), *where), cold)
    add('SM_Stacks_Lit_Home', Lit(7, 'home', (-150.0, 10.0, 232.0), 16.0), warm)
    add('SM_Stacks_Frame', *(lambda s, c: (s, concrete, c))(*frame()))
    add('SM_Stacks_Shut', *(lambda s, c: (s, concrete, c))(*shut(False)))
    add('SM_Stacks_Slit', *(lambda s, c: (s, concrete, c))(*shut(True)))
    add('SM_Stacks_Lining', lining(), concrete)
    add('SM_Stacks_Stair', *(lambda s, c: (s, metal, c))(*stair()), thin=5.0)
    add('SM_Stacks_Column', *(lambda s, c: (s, concrete, c))(*column()), lod_scale=1.0)
    add('SM_Stacks_Fallen', *(lambda s, c: (s, concrete, c))(*fallen()))
    for part, shape, mat in zip(('', '_Olive', '_Rust'), tree(), (cable, existing('M_Paint_Olive'), existing('M_Door'))):
        add(f'SM_Stacks_Tree{part}', shape, mat, thin=6.0)
    add('SM_Stacks_Gland', gland(), metal)
    add('SM_Stacks_Gland_Dark', gland_dark(), material('M_Stacks_Gland_Dark', (0.004, 0.004, 0.005), 0.95))
    add('SM_Stacks_Corbel', corbel(), concrete)
    add('SM_Stacks_Lamp', lamp(), trail, lods=False)
    add('SM_Stacks_Lamp_Case', lamp_case(), metal)
    add('SM_Stacks_Load', load(), concrete, lod_scale=1.0)
    add('SM_Stacks_Model', model(), paper, lod_scale=1.0)
    leaves = material('M_Stacks_Leaves', (0.066, 0.100, 0.036), 0.8)
    add('SM_Stacks_Vines', vines(), leaves, lod_scale=1.4)
    add('SM_Stacks_Moss', moss(), leaves, lod_scale=1.4)
    add('SM_Stacks_Stripes', stripes(), paint, lods=False)
    for name, (color, growth) in TINTS.items():
        own_material(f'M_Stacks_{name}', growth, color=color, roughness=0.93 if name == 'Burnt' else 0.72, texture='Concrete', tile=800.0, slabs=4, world=True)       # also for SM_Block
    RESULT = report(meshes)
