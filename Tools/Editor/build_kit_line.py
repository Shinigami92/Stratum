"""Builds the meshes for the place `line` in /Game/Stratum/Greybox: rows of wagons, the dark station, what passes the windows of the train, the vault at the end.
Units are cm. Safe to run again. Needs build_textures.py, build_kit.py, build_kit_things.py (olive paint), build_kit_maglev.py and build_surfaces.py (plaster).
place_line.py puts everything into the map and takes the numbers from here.

  SM_Line_Deck_Row_1.._3   seven wagons as one piece along Y. Origin: middle of wagon 0 at the height of its floor, wagon n stands at y = -900 n
  SM_Line_Deck_Wagon       one closed wagon of the same kind, _Wagon_B: another one, _Wagon_Open: one without a roof, its door towards +X
  SM_Line_Wheels           a stack of axles with wheels, 250 wide along X, stands on z 0
  SM_Line_Garden           what grows in wagon 1 of the first row, SM_Line_Things: what somebody has left in the third row. Origins as the rows
  SM_Line_Deck_Leaf        a sliding door for the side of a wagon towards +X, SM_Line_Grille: half of a barred door in its end, the half at +X. Origins: middle of the floor in the opening
  SM_Line_Deck_Drawbridge  5 m of bridge along +X from its hinge, its top at z 0
  All others are in the coordinates of a standing train: middle of its cabin floor, +X is the way to station B, platforms at -Y (see build_kit_maglev.py)
  SM_Line_Station(_Metal)  44 m of platform under heavy columns. Solid, lit by lamps
  SM_Line_Works            264 m of a foundry that is only seen from the train, from line_works.py. Origin at its beginning. Closed towards -Y, because the yard lies there. _Molten: what glows
                           in it, _Sparks: what flies, moved by its material
  SM_Line_Chasm            the two walls with the tunnel mouths, 720 m apart. Origin at the beginning of the bridge
  SM_Line_Space_Light, _Dark   what stands in the open on both sides of the bridge, up to 2.4 km away. Same origin. _Sky: the mist behind all of it, a closed box
  SM_Line_Hoist, _Jib, _Climber, _Float   what is still being built out there: a block on ropes, a crane that turns, a machine on a tower, a load that goes down into the dark
  SM_Line_Bridge           120 m of bridge, six of them follow each other
  SM_Line_Tower            the building through which the bridge goes, one shaft on each side. Origin: the train in its middle
  SM_Line_Vault(_Metal)    the platform at the end and the round vault below it
  SM_Line_Lift             the small lift at the tower. Origin: middle of its floor
  SM_Line_Mound            what the dripping water has built in the basin and over its rim. Origin as the vault

Everything except the wagons moves past the standing train, so nothing here may use a material mapped by world position.
"""
import ast
import bisect
import importlib
import math
import os
import random
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import country
import far_gothic
import far_shapes
import kit_lib
import build_kit_maglev as kit
import line_works
importlib.reload(country)
importlib.reload(far_shapes)
importlib.reload(far_gothic)
importlib.reload(kit)
importlib.reload(line_works)
from build_kit_maglev import Boxes, Painted, existing, report, static_mesh

# --- The yard -------------------------------------------------------------------------------------

PITCH, LONG, HALF = 900, 850, 145           # from wagon to wagon, length of one, half of its width
ROOF, SILL = 290, -105                      # top of a wagon and of the rails, seen from its floor
DOOR, GAP, FLAT = 125, 150, 160             # half of the opening: open doors, a plank between two closed ends, the free middle of a flat wagon
WAGONS = range(-1, 6)
# What can be walked through. All others are closed. place_line.py proves that this can always be solved, so change it only together with LANES and LEVERS there
OPEN = ({0: 'box', 1: 'garden', 4: 'box'}, {2: 'flat', 3: 'box', 4: 'gap'}, {4: 'porch'})
# The third row is hollow: one walks along inside of it. Somebody lived in `home`, many slept in `bunks`. `porch` is open towards -X and has a door towards +X, `end` has no wall towards -Y
ROOMS = ({}, {}, {2: 'home', 3: 'bunks', 5: 'end'})
DOORWAY, LINTEL = 55, 214                   # half of the width, and the height, of a door in the end of a wagon
HATCH, SLIDE = 78, 182                      # half of an opening in a side with a door, and how far that door slides
LAST = (80, -5 * PITCH - LONG / 2 + 46, 125)  # x, y, yaw of the lever on board of `end`, seen from the origin of the row. In its corner, so that nothing stands between the player and the depth
BRIDGE = (488, 130, 86)                     # drawbridge in front of the way out: length, half of its width, how many degrees it is raised

# --- The station, seen from the train ---------------------------------------------------------------

ST_X0, ST_X1, ST_FAR, ST_TOP = -4300, 1100, 640, 560
EDGE, BACK = kit.EDGE, kit.BACK
ENTRY = (-4120, -3880, 260)                 # opening in the back wall: x0, x1, height
COLUMNS = [-3150 + 900 * i for i in range(5)]
LAMPS = [-3600 + 900 * i for i in range(5)]     # x of the lamps on the back wall, one after another
LAMP_Z = 300
BAY = 3                                     # this field of the far wall has fallen in, a cold hall lies behind it. No lamp there
BAY_X = (LAMPS[BAY] - 410, LAMPS[BAY] + 410)

# --- The way: what is scenery of the stations, and how long it is -----------------------------------

TUNNEL_A, PIECES_A = 1120, 3                # first piece of tunnel behind the station, and how many until the hall
WORKS = line_works.kit_long()
MOUTH_A = TUNNEL_A + PIECES_A * kit.PIECE + WORKS
CHASM = 6 * kit.PIECE                       # 35 s of view: 24 until the tower, 11 after it. The train brakes softly, so nothing passes faster than at the beginning
TUNNEL_B = -1520                            # where the last piece of tunnel ends, seen from the train in the vault
CHASM_B = TUNNEL_B - kit.PIECE - CHASM
MOUTH_B = -CHASM_B
TOWER = CHASM - 17000                       # from the beginning of the bridge to the building on both sides of it
TOWER_Y = {1: 13200, -1: -11800}            # middle of its two shafts
TOWER_HALF = {1: (3900, 2500), -1: (3300, 2100)}
STOREY = 430
WALK_Z = (-1190, 1390)                      # two walkways outside of the tower, below and above the eyes of whoever passes
LIFT_X, LIFT_OUT, LIFT_Z = 1500, 3040, (-2400, 3400)        # the lift between them: x, distance from the middle of the shaft on the side of +Y, the floor of its cabin low and high
FORGE = (-5900, 14600, -700)                # a gate with fire behind it, beside the tower: where the warm light in the mist comes from

# --- The vault, seen from the train -------------------------------------------------------------------

VAULT_X, VAULT_FAR, VAULT_TOP = 1500, 640, 560      # hall of the train: half length, wall behind it, ceiling
VAULT_Y, VAULT_R, VAULT_LOW = -2450, 1800, -300     # middle of the round room, its radius, its floor
BASIN, BASIN_LOW, WATER = 880, -330, -314
SPRING, CROWN, EYE = 400, 1350, 300                 # where the dome begins, its opening, radius of that
CHORD = 700                                         # half of the opening between both
STAIR = (500, 600, 20)                              # half width, run, steps
OUT_X, OUT_Y, OUT_TOP = (1830, 2330), 250, 330      # the last room: x0, x1, half width, height of its ceiling
OUT_WALL = 100                                      # the wall in which the exit lies
EXIT = OUT_X[1] + OUT_WALL
SEGMENTS = 36


# --- Surfaces with a color at every corner ---------------------------------------------------------------

class Grown(Painted):
    """Painted with two more things: raw colors for a part, and surfaces whose color changes from corner to corner."""

    def __init__(self):
        super().__init__()
        self.corners = {}

    def paint(self, red, glow, green=None):
        """Like brush(), but the vertex color as the material gets it."""
        self.marks.append((len(self.parts), red ** (1 / 2.2), glow, green))
        return self

    def green(self, part):
        """The number every part gets by itself. Two parts with the same one have the same dirt and the same joints."""
        return random.Random(part * 7 + 3).random() ** 2.2

    def made_of(self, part):
        """The fourth number of the vertex color, for materials that ask for it"""
        return 1.0

    def surface(self, nu, nv, point, closed=False, size=100.0):
        """`point(u, v)`, both from 0 to 1, returns a position and a color. It faces towards (along u) x (along v). `closed`: the last column is the first one again."""
        grid = [[point(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu if closed else nu + 1)]
        n = len(grid)
        vertices, normals, triangles, colors = [], [], [], []
        for i in range(n):
            after, before = (grid[(i + 1) % n], grid[i - 1]) if closed else (grid[min(i + 1, nu)], grid[max(i - 1, 0)])
            for j in range(nv + 1):
                du = kit_lib.sub(after[j][0], before[j][0])
                dv = kit_lib.sub(grid[i][min(j + 1, nv)][0], grid[i][max(j - 1, 0)][0])
                vertices.append(grid[i][j][0])
                normals.append(kit_lib.unit(kit_lib.cross(du, dv)))
                colors.append(grid[i][j][1])
        for i in range(n if closed else nu):
            k = (i + 1) % n
            for j in range(1, nv + 1):
                a, b, c, d = i * (nv + 1) + j - 1, i * (nv + 1) + j, k * (nv + 1) + j - 1, k * (nv + 1) + j
                triangles += [(a, b, d), (a, d, c)]
        self.corners[len(self.parts)] = colors
        self.parts.append((size, lambda m, error: kit_lib.append_buffers(m, vertices, normals, triangles)))
        return self

    def mesh(self, error=0.0, meters=False):
        m = unreal.new_object(unreal.DynamicMesh)
        colors = []
        for i, (size, build) in enumerate(self.parts):
            if i and size < error:
                continue
            build(m, error)
            new = kit_lib.QUERIES.get_vertex_count(m) - len(colors)
            if i in self.corners:
                found = [unreal.LinearColor(*c, self.made_of(i)) for c in self.corners[i]]
                colors += (found + found[-1:] * new)[:new]
                continue
            _, shade, glow, green = (*[mark for mark in self.marks if mark[0] <= i][-1], None)[:4]
            colors += [unreal.LinearColor(shade ** 2.2, self.green(i) if green is None else green, glow, self.made_of(i))] * new
        unreal.GeometryScript_VertexColors.set_mesh_per_vertex_colors(m, unreal.GeometryScript_List.convert_array_to_color_list(colors))
        return m


def turned(center, yaw, pitch, roll):
    """A function from coordinates of a turned box to those around it, as the engine turns."""
    p, y, o = (math.radians(v) for v in (pitch, yaw, roll))
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(o), math.cos(o)
    axes = (cp * cy, cp * sy, sp), (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp), (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    return lambda a, b, c: tuple(center[k] + a * axes[0][k] + b * axes[1][k] + c * axes[2][k] for k in range(3))


# --- Wagons ---------------------------------------------------------------------------------------------

# The lamps of the garden, from the middle of its wagon: x, y, z of the strip, half length of the hood, intensity. One for the tree, one for the vegetables, one above the crown
GARDEN_LAMPS = (0, -95, 256, 50, 15), (0, 150, 256, 66, 13), (6, -258, 412, 46, 14)

# What a part is made of, as the brightness it is painted with. WAGON below tells them apart
COAT, IRON, BARE, PLANK = 1.0, 0.15, 0.50, 0.78
LEAF = 100                                  # half of the width of a sliding door


def wagon(s, c, y, kind, bars, r, look=0, doors=None, hatch=0):
    """One wagon around `y`. `doors`: in the ends towards -Y and +Y, for hollow ones. `hatch`: the side with a door that slides, SM_Line_Deck_Leaf hangs there. Nothing sticks out farther than HALF, and what one walks beside is a flat hull, so that it pushes nobody along.
    The sheets lie 11 cm behind the ribs. `look`: how they are made stiff, 0: many ribs, 1: beads along them, 2: slanting braces."""
    a, b = y - LONG / 2, y + LONG / 2
    # What carries it
    s.brush(COAT).span(-HALF, HALF, a, b, -16, -1.5)
    s.brush(IRON).span(-90, 90, a + 8, b - 8, -46, -15)
    for side in (-1, 1):
        s.span(side * 128, side * 138, a + 30, b - 30, -34, -15)
        s.path([(side * 112, y - 218, -15), (side * 112, y - 72, -68), (side * 112, y + 72, -68), (side * 112, y + 218, -15)], 2.2, 6)      # rods that hold the middle up
        for q in (-72, 72):
            s.span(side * 109, side * 115, y + q - 4, y + q + 4, -70, -14)
        for bogie in (-285, 285):
            m = y + bogie
            s.span(side * 88, side * 96, m - 100, m + 100, -66, -51, bevel=1.5).span(side * 86, side * 98, m - 24, m + 24, -52, -46).span(side * 86, side * 98, m - 24, m + 24, -26, -20)
            for q in (-14, 0, 14):          # springs
                s.tube(side * 92, m + q, -36, 5.5, 22, 8)
            for axle in (-62, 62):
                s.brush(BARE).tube(side * 75, m + axle, SILL + 45, 45, 13, 24, pitch=90)
                s.brush(IRON).tube(side * 67, m + axle, SILL + 45, 49, 3, 24, pitch=90).tube(side * 82, m + axle, SILL + 45, 14, 5, 12, pitch=90)
                s.span(side * 87, side * 107, m + axle - 13, m + axle + 13, -75, -48, bevel=2).tube(side * 108, m + axle, SILL + 45, 8, 4, 10, pitch=90)
                for shoe in (-50, 50):      # brakes
                    s.span(side * 69, side * 81, m + axle + shoe - 3, m + axle + shoe + 3, -76, -52)
    for bogie in (-285, 285):
        for axle in (-62, 62):
            s.tube(0, y + bogie + axle, SILL + 45, 6, 140, 8, pitch=90)
    for end, out in ((a, -1), (b, 1)):      # buffers. 5 cm of air are left between those of two wagons
        for x in (-80, 80):
            s.brush(IRON).span(x - 15, x + 15, end - out, end + out * 3, -47, -17, bevel=1).tube(x, end + out * 10, -32, 8.5, 18, 10, roll=90)
            s.brush(BARE).tube(x, end + out * 20, -32, 21, 5, 16, roll=90)

    def smooth(side, y0, y1):
        """Nothing may stick out here: the door of this side slides over it"""
        return side == hatch and y0 < y + HATCH + SLIDE + 26 and y1 > y - LEAF - 6

    def ribs(places, z1=263):
        for at in places:
            for side in (-1, 1):
                if not smooth(side, at - 5, at + 5):
                    s.span(side * 133, side * HALF, at - 5, at + 5, 9, z1)

    def beads(end, out, sheet, door=False):
        """What stiffens the end of a box, and on one of them a pipe down from the roof. No ladder and no rungs anywhere on a wagon: over the roofs one would come to the way out without
        a single lever, and whoever sees a ladder wants to climb it. `sheet`: where its outer side is"""
        s.brush(COAT)
        for z in (62, 131, 200):
            for x0, x1 in ((-125, -DOORWAY - 7), (DOORWAY + 7, 125)) if door else ((-125, 125),):
                s.span(x0, x1, sheet - out, sheet + out * 6, z - 7, z + 7, bevel=2)
        if out > 0:
            s.brush(BARE)
            s.tube(112, end + 4.5, (ROOF - 34) / 2, 3.4, ROOF + 10, 12, size=12)
            for z in (4, 97, 166, 262):
                s.span(107, 117, sheet - 1, end + 5, z - 2, z + 2, size=5)

    def around(out, plane, x):
        """The wall in the end of a hollow wagon with a door in it, 8 thick. `plane`: its outer side, `x`: half of its width"""
        at = plane, plane - out * 8
        s.brush(COAT).span(-x, x, *at, LINTEL, 259)
        for side in (-1, 1):
            s.span(side * DOORWAY, side * x, *at, -2, LINTEL + 1)
            s.brush(BARE).span(side * (DOORWAY - 1), side * (DOORWAY + 6), plane + out * 3, plane - out * 11, 0, LINTEL + 5).brush(COAT)
        s.brush(BARE).span(-DOORWAY, DOORWAY, plane + out * 2.5, plane - out * 10.5, LINTEL - 1, LINTEL + 5)
        c.span(-138, 138, *at, LINTEL, 262)
        for side in (-1, 1):
            c.span(side * DOORWAY, side * 138, *at, 0, LINTEL)

    def boards(y0, y1, parts):
        """The inside of a hollow wagon: a floor of planks and laths on the walls. `parts`: (side, from, to) of the walls"""
        s.brush(PLANK)
        n = round((y1 - y0) / 50)
        for i in range(n):
            at = y0 + (y1 - y0) * i / n
            s.span(-134, 134, at + 1, at + (y1 - y0) / n - 1, -5, r.uniform(-0.6, 0.0))
        for side, y2, y3 in parts:
            for h in (30, 76, 122, 168, 214):
                s.span(side * 121 + r.uniform(-0.6, 0.6), side * 127, y2 + 4, y3 - 4, h - 19, h + 19)
            s.brush(IRON)
            for i in range(1, round((y3 - y2) / 135)):
                at = y2 + (y3 - y2) * i / round((y3 - y2) / 135)
                s.span(side * 118.5, side * 125, at - 3, at + 3, 0, 258)
            s.brush(PLANK)

    def shut(y0, y1, bays):
        """A closed box. `bays`: [(from, to)], what lies between two ribs."""
        in0, in1 = 9 if y0 == a else 3, 9 if y1 == b else 3
        s.brush(COAT).span(-HALF, HALF, y0, y1, 262, 277).span(-139, 139, y0 + 1, y1 - 1, 276, 284).span(-70, 70, y0 + 6, y1 - 6, 283, ROOF)
        if doors:
            sides = [(side, *part) for side in (-1, 1) for part in (((y0 + in0, y - HATCH), (y + HATCH, y1 - in1)) if side == hatch else ((y0 + in0, y1 - in1),))]
            for side, y2, y3 in sides:
                s.brush(COAT).span(side * 126, side * 134, y2, y3, -2, 261).span(side * 126, side * (HALF - 0.6), y2 - 8 * (y2 == y0 + in0), y3 + 8 * (y3 == y1 - in1), -2, 3.4 if side == hatch else 10)
                c.span(side * 121, side * HALF, y2, y3, 0, 262)
            if hatch:
                s.span(hatch * 126, hatch * 134, y - HATCH - 1, y + HATCH + 1, 240, 261)
                c.span(hatch * 121, hatch * HALF, y - HATCH, y + HATCH, 238, 262)
                for q in (-1, 1):           # its frame
                    s.brush(BARE).span(hatch * 119, hatch * 134.5, y + q * (HATCH - 1), y + q * (HATCH + 6), 0, 240).brush(COAT)
            s.span(-133, 133, y0 + in0, y1 - in1, 258, 263)
            boards(y0 + in0, y1 - in1, sides)
            for plane, out, door in ((y0 + in0, -1, doors[0]), (y1 - in1, 1, doors[1])):
                if door:
                    around(out, plane, 134)
                elif door is False:
                    s.brush(COAT).span(-134, 134, plane, plane - out * 8, -2, 261)
                    c.span(-138, 138, plane, plane - out * 8, 0, 262)
            c.span(-HALF, HALF, y0, y1, -16, 0).span(-HALF, HALF, y0, y1, 258, ROOF)
            s.brush(COAT)
        else:
            s.span(-134, 134, y0 + in0, y1 - in1, -2, 273).span(-HALF + 0.6, HALF - 0.6, y0 + 1, y1 - 1, -2, 10)
        n = max(2, round((y1 - y0) / 140))
        for i in range(1, n):               # seams of the roof
            at = y0 + (y1 - y0) * i / n
            s.span(-138, 138, at - 3, at + 3, 283, 286.5)
        for side in (-1, 1):
            for at in (y0 + 6, y1 - 6):
                s.span(side * 122, side * HALF, at - 6, at + 6, 9, 263)
        ribs(sorted({q for bay in bays for q in bay} - {y0 + 6, y1 - 6}))
        for y2, y3 in bays:
            m, long = (y2 + y3) / 2, y3 - y2 - 10
            for side in (-1, 1):
                if smooth(side, y2, y3):
                    continue
                if look == 1:
                    for z in (54, 103, 152, 201):
                        s.tube(side * 134, m, z, 5.5, long - 10, 8, roll=90)
                elif look == 2 and long > 60:
                    angle = math.degrees(math.atan2(236, long))
                    s.box(side * 137, m, 136, 8, math.hypot(236, long) - 6, 9, roll=angle if m < y else -angle)
                elif look == 0 and long > 100:
                    s.span(side * 133, side * 142, m - 3.5, m + 3.5, 9, 263)
        if not doors:
            c.span(-HALF, HALF, y0, y1, -16, ROOF)

    def leaf(side, m, z=10):
        """A sliding door that hangs on two rollers, its middle at m."""
        s.brush(COAT).span(side * 134, side * 139.5, m - LEAF, m + LEAF, z, 247)
        for q in (-LEAF + 4.5, -34, 34, LEAF - 4.5):
            s.span(side * 138.5, side * 142.6, m + q - 4.5, m + q + 4.5, z + 0.5, 246.5)
        for h in (z + 6, 128, 241):
            s.span(side * 138.5, side * 142, m - LEAF + 1, m + LEAF - 1, h - 5, h + 5)
        s.brush(IRON)
        for q in (-68, 68):
            s.span(side * 139, side * 144.2, m + q - 6, m + q + 6, 232, 259).tube(side * 142.6, m + q, 258.5, 5.5, 4.4, 10, pitch=90)
        s.brush(BARE).span(side * 139, side * 144.6, m - 84, m + 84, 97, 104).span(side * 139, side * 144.8, m + 62, m + 72, 82, 119)       # the bar that locks it

    def bed(at, x0, x1, y0, y1):
        """Boards on irons, `at` above the floor"""
        s.brush(PLANK)
        for i in range(3):
            s.span(x0 + (x1 - x0) * i / 3 + 0.8, x0 + (x1 - x0) * (i + 1) / 3 - 0.8, y0, y1, at - 3, at + r.uniform(-0.4, 0.4))
        s.brush(IRON).span(x0, x1, y0 + 6, y0 + 10, at - 8, at - 2.5).span(x0, x1, y1 - 10, y1 - 6, at - 8, at - 2.5)

    if kind in ('closed', 'home', 'bunks', 'end'):
        cuts = {0: (112, 187, 264, 341), 1: (112, 264, 361), 2: (112, 264, 361)}[look]
        bays = [(y + p, y + q) for p, q in zip(cuts, (*cuts[1:], LONG / 2 - 6))]
        shut(a, b, [(2 * y - q, 2 * y - p) for p, q in bays] + bays)
        for side in (-1, 1):
            if side != hatch:
                leaf(side, y)
            s.brush(BARE).span(side * 140, side * 144.8, y - 116, y + (HATCH + SLIDE + 26 if side == hatch else 226), 250, 256)       # its rail
            s.span(side * 133, side * 135.5, y - 236, y - 196, 150, 178)                   # a plate with its number
            s.brush(IRON).span(side * 126, side * 143, y - 30, y + 30, -62, -58)           # a step below the door
            for q in (-28, 28):
                s.span(side * 127, side * 130, y + q - 2, y + q + 2, -60, -15)
                if not smooth(side, y + 290 * q / 28 - 15, y + 290 * q / 28 + 15):
                    s.span(side * 133, side * 144.2, y + 290 * q / 28 - 15, y + 290 * q / 28 + 15, 20, 52)      # place_line.py puts small lamps on some of these
        if kind != 'end':
            beads(a, -1, a + 9, bool(doors and doors[0]))
        beads(b, 1, b - 9, bool(doors and doors[1]))
        if kind == 'bunks':                 # three above each other on both sides, two of them have come down. The way between them is 112 wide
            for side in (-1, 1):
                c.span(side * 57, side * 122, a + 17, b - 17, 0, 262)
                for i in range(5):
                    at = a + 24 + (LONG - 48) * i / 4
                    s.brush(IRON).span(side * 57, side * 61, at - 2, at + 2, 0, 258).span(side * 60, side * 121, at - 1.5, at + 1.5, 244, 248)
                    if i:
                        for n, h in enumerate((36, 108, 180)):
                            if (side, i, n) not in ((1, 2, 2), (-1, 3, 1)):
                                bed(h, *sorted((side * 61.5, side * 120)), at - (LONG - 48) / 4 + 3, at - 3)
                            elif n == 2:    # one end still hangs
                                s.brush(PLANK).box(side * 91, at - 102, h - 34, 57, 190, 3, roll=side * 20)
        elif kind == 'home':
            bed(44, -118, 118, b - 95, b - 19)
            s.brush(PLANK)
            for x in (-114, 114):
                s.span(x - 4, x + 4, b - 94, b - 86, 0, 40).span(x - 4, x + 4, b - 28, b - 20, 0, 40)
            c.span(-122, 122, b - 96, b - 17, 0, 56)
            for i in range(3):              # a bench along the wall across from the door, and a shelf over it
                s.span(63 + 19 * i + 0.7, 63 + 19 * (i + 1) - 0.7, y - 190, y + 160, 77, 81 + r.uniform(-0.4, 0.4))
            s.span(94, 120, y - 185, y + 150, 158, 161)
            for q in (-180, -15, 150):
                s.span(65, 71, q + y - 3, q + y + 3, 0, 77).span(114, 120, q + y - 3, q + y + 3, 0, 77).span(66, 118, q + y - 2.5, q + y + 2.5, 68, 77).span(100, 121, q + y - 2, q + y + 2, 148, 158)
            c.span(62, 122, y - 192, y + 162, 0, 82)
        elif kind == 'end':                 # open, only bars in front of the depth
            s.brush(COAT)
            for side in (-1, 1):
                s.span(side * 117, side * 134, a + 9, a + 19, -2, 259)
            s.span(-117, 117, a + 9, a + 19, 238, 259)
            s.brush(BARE)
            for h in (38, 74, 108):
                s.tube(0, a + 14, h, 2.2, 236, 10, pitch=90)
            for x in (-39, 39):
                s.tube(x, a + 14, 54, 1.8, 108, 8)
            c.span(-122, 122, a + 9, a + 19, 0, 110)
            x, front, yaw = LAST[0], y + LAST[1] + 5 * PITCH, math.radians(LAST[2])          # what the last lever sits on, like Place.stand()

            def iron(shape, back, aside, high, deep, broad, tall):
                shape.box(x - back * math.cos(yaw) - aside * math.sin(yaw), front - back * math.sin(yaw) + aside * math.cos(yaw), high, deep, broad, tall, yaw=LAST[2])
            s.brush(IRON)
            iron(s, 1.5, 0, 121, 3, 42, 66)
            for q in (-14, 14):
                iron(s, 6.2, q, 74.5, 6.7, 5, 149)
                iron(s, 6.3, q, 1.2, 12, 12, 2.4)
            iron(s, 7, 0, 73.5, 8, 22, 27)
            iron(s, 8.5, 1, 30, 3, 3, 61)
            iron(c, 6, 0, 77, 12, 42, 154)
    elif kind == 'gap':
        for y0, y1 in ((a, y - GAP), (y + GAP, b)):
            shut(y0, y1, [(y0 + 6 + (y1 - y0 - 12) * i / 3, y0 + 6 + (y1 - y0 - 12) * (i + 1) / 3) for i in range(3)])
        beads(a, -1, a + 9)
        beads(b, 1, b - 9)
        s.brush(PLANK)
        for i in range(7):
            s.span(-HALF + 41.4 * i + 0.6, -HALF + 41.4 * (i + 1) - 0.8, y - GAP - 4, y + GAP + 4, -4, r.uniform(-0.6, 0.0))
        s.brush(BARE)
        for side in (-1, 1):                                                                # chains hang where a railing was
            for end in (-1, 1):
                s.span(side * 60 - 3, side * 60 + 3, y + end * (GAP - 5), y + end * (GAP + 4), 96, 108)
        c.span(-HALF, HALF, y - GAP, y + GAP, -16, 0)
    elif kind == 'flat':
        s.brush(PLANK)
        for i in range(17):
            s.span(-HALF + 1, HALF - 1, a + 50 * i + 1, a + 50 * (i + 1) - 1, -5, r.uniform(-0.6, 0.0))
        s.brush(BARE)
        for side in (-1, 1) if bars else ():
            if bars == 1:           # pipes across the wagon
                for row, n in enumerate((5, 4, 3)):
                    for i in range(n):
                        s.tube(r.uniform(-3, 3), y + side * (FLAT + 32 + 46.5 * (i + row / 2)), 23.5 + 40.5 * row, 23, 270, 14, pitch=90)
                for x in (-100, 100):
                    s.span(x - 5, x + 5, y + side * (FLAT + 1), y + side * (FLAT + 8), 0, 142).span(x - 5, x + 5, y + side * 415, y + side * 422, 0, 142)
            else:                   # crates of steel
                s.brush(IRON).span(-128, 128, y + side * (FLAT + 2), y + side * 418, 0, 12)
                s.brush(COAT)
                for x0, x1, v0, v1, top in ((-124, -4, FLAT + 6, 290, 148), (4, 126, FLAT + 10, 300, 136), (-120, 122, 306, 414, 150)):
                    v0, v1 = sorted((y + side * v0, y + side * v1))
                    s.span(x0 + 3, x1 - 3, v0 + 3, v1 - 3, 12, top - 3)
                    for x in (x0, x1 - 9):  # a frame around each
                        s.span(x, x + 9, v0, v0 + 9, 11, top).span(x, x + 9, v1 - 9, v1, 11, top).span(x, x + 9, v0, v1, top - 9, top).span(x, x + 9, v0, v1, 11, 20)
                    for v in (v0, v1 - 9):
                        s.span(x0, x1, v, v + 9, top - 9, top).span(x0, x1, v, v + 9, 11, 20)
                    s.box((x0 + x1) / 2, v0 + 1.8, 11 + top / 2, math.hypot(x1 - x0 - 16, top - 30), 3.4, 8, pitch=math.degrees(math.atan2(top - 30, x1 - x0 - 16)))
                    s.box((x0 + x1) / 2, v1 - 1.8, 11 + top / 2, math.hypot(x1 - x0 - 16, top - 30), 3.4, 8, pitch=-math.degrees(math.atan2(top - 30, x1 - x0 - 16)))
            c.span(-140, 140, y + side * FLAT, y + side * 422, 0, 150)
        c.span(-HALF, HALF, a, b, -16, 0)
    else:                           # doors open on both sides, one of a porch is a hatch
        s.brush(PLANK)
        for i in range(17):
            s.span(-134, 134, a + 50 * i + 1, a + 50 * (i + 1) - 1, -5, r.uniform(-0.6, 0.0))
        # Most of the roof is gone, so its light shows from above which wagons are open. The hull stays closed there
        s.brush(COAT).span(-HALF, HALF, b - 190, b, 262, 277).span(-139, 139, b - 189, b - 1, 276, 284).span(-HALF, HALF, a, a + 26, 262, 278).span(-13, 13, a + (20 if kind != 'garden' else 405), b - 180, 263, 274)
        for i in range(1, 4):
            if kind == 'garden' and i == 1:         # sawn off for the tree
                for side in (-1, 1):
                    s.span(side * 101, side * (HALF - 20), a + 158, a + 172, 264, 276)
                continue
            s.span(-HALF + 20, HALF - 20, a + 165 * i - 7, a + 165 * i + 7, 264, 276)
        for side in (-1, 1):
            s.span(side * 118, side * HALF, a + 20, b - 180, 262, 277.5)
        for (end, out), door in zip(((a, -1), (b, 1)), doors or (False, False)):
            if door:
                around(out, end, 138)
            else:
                s.brush(COAT).span(-138, 138, end, end - out * 7, -2, 263)
            beads(end, out, end, door)
        if kind == 'garden':                # boards that hold the earth on both sides of the way, and hoods of tin for the lamps, see GARDEN_LAMPS
            s.brush(IRON)
            for x, v, z, half, _ in GARDEN_LAMPS:
                s.span(x - half, x + half, y + v - 9, y + v + 9, z + 1.5, z + 3.5)
                for side in (-1, 1):        # the side towards the way hides the light itself
                    s.span(x - half, x + half, y + v + side * 9, y + v + side * 10.5, z - (10 if side * v < 0 else 6), z + 3.5)
            s.tube(0, y + 150, 263, 2, 272, 8, pitch=90)
            for x in (-50, 50):
                s.span(x - 1.5, x + 1.5, y + 147, y + 153, 259, 262.5)
            for x in (-34, 34):             # the one for the tree hangs on a beam of the roof, high above whoever looks at it
                s.span(x - 1.5, x + 1.5, y - 96.5, y - 93.5, 259, 265)
            # The third one hangs over the crown, on a pipe from the end of the roof
            x, v, z = GARDEN_LAMPS[2][:3]
            s.path(kit.rounded([(62, a + 13, 270), (62, a + 13, z + 9), (x, y + v, z + 9)], 26), 2.2, 10).tube(62, a + 13, 280, 5, 4, 12).span(x - 2, x + 2, y + v - 2, y + v + 2, z + 3, z + 8)
            s.path([(62, a + 13, z - 46), (47, a + 48, z + 8)], 1.1, 6)
            for q in (-1, 1):
                for side in (-1, 1):        # the posts of the open doors, the battens end there
                    s.brush(COAT).span(side * 122, side * 136, y + q * (DOOR + 0.7), y + q * (DOOR + 9), 34, 262.5)
            s.brush(PLANK)
            for q in (-1, 1):
                s.span(-133, 133, y + q * (DOOR + 1), y + q * (DOOR + 6), 0, 31).span(-132, 132, y + q * (DOOR + 0.5), y + q * (DOOR + 8), 28, 33)
                c.span(-136, 136, y + q * (DOOR + 1), y + q * (LONG / 2 - 7), 0, 31)
        for side in (-1, 1):
            s.brush(COAT)
            half = HATCH if side == hatch else DOOR
            for y0, y1, places in ((a, y - half, (-419, -310, -half - 6)), (y + half, b, (half + 6, 226, 322, 419))):
                s.span(side * 134, side * 138, y0 + 1, y1 - 1, -2, 263).span(side * 135, side * 144.4, y0 + 1, y1 - 1, -2, 3.4 if side == hatch else 10)
                for q in places:
                    if not smooth(side, y + q - 5, y + q + 5):
                        s.span(side * 135, side * HALF, y + q - 5, y + q + 5, 9, 263)
                for h in (62, 138, 214):                                                    # laths inside
                    s.brush(PLANK).span(side * 131, side * 135, y0 + 8, y1 - 4, h - 7, h + 7).brush(COAT)
                c.span(side * 136, side * HALF, y0, y1, 0, 262)
            if side == hatch:
                s.span(side * 134, side * 138.5, y - half - 1, y + half + 1, 240, 263)
                s.brush(BARE).span(side * 140, side * 144.8, y - 116, y + HATCH + SLIDE + 26, 250, 256)
                c.span(side * 134, side * HALF, y - half, y + half, 238, 262)
                continue
            s.span(side * 136, side * 142, y - DOOR - 1, y + DOOR + 1, 250, 263)
            m = y - DOOR - 8 - 84                                                           # the door, pushed aside
            s.span(side * 137, side * 141, m - 84, m + 84, 11, 247)
            for q in (-80, -27, 27, 80):
                s.span(side * 140, side * 144.2, m + q - 4, m + q + 4, 11.5, 246.5)
            for h in (17, 128, 241):
                s.span(side * 140, side * 143.6, m - 83, m + 83, h - 5, h + 5)
            s.brush(IRON)
            for q in (-60, 60):
                s.span(side * 140, side * 144.7, m + q - 6, m + q + 6, 232, 259)
            s.brush(BARE).span(side * 141, side * 144.8, y - DOOR - 182, y + DOOR + 14, 251, 257)
        for end, door in zip((a, b - 7), doors or (False, False)):
            if not door:
                c.span(-138, 138, end, end + 7, 0, 262)
        c.span(-HALF, HALF, a, b, -16, 0).span(-HALF, HALF, a, b, 250, ROOF)
    if kind != 'flat':              # one to three bars on the roof: which row this is, the same as at its lever
        s.brush(COAT)
        for i in range(bars):
            at = b - 60 - 38 * i
            s.span(-132, 132, at - 8, at + 8, 282, ROOF + 7)


def row(number):
    r, looks = random.Random(400 + number), random.Random(70 + number)
    s, c = Painted(), Boxes()
    rooms = ROOMS[number]
    inside = {*rooms, *(j for j, kind in OPEN[number].items() if kind == 'porch')}         # all of these are connected
    for j in WAGONS:
        kind = rooms.get(j) or OPEN[number].get(j, 'closed')
        doors = (None if kind == 'end' else j + 1 in inside, j - 1 in inside) if j in inside else None
        wagon(s, c, -PITCH * j, kind, number + 1, r, looks.choice((0, 1, 1, 2, 2)), doors, {'home': -1, 'porch': 1}.get(kind, 0))
        if j != WAGONS[-1]:         # coupled
            y = -PITCH * (j + 0.5)
            s.brush(IRON).span(-7, 7, y - 30, y + 30, -37, -27, bevel=2).span(-12, 12, y - 9, y + 9, -42, -22, bevel=2)
            if {j, j + 1} <= inside:        # a plate to walk over, and chains beside it. Whoever looks past them sees how deep it is
                s.brush(BARE).span(-50, 50, y - 40, y + 40, -3, 0.7)
                for i in (-1, 0, 1):
                    s.span(-49, 49, y + 26 * i - 1, y + 26 * i + 1, 0.5, 1.3)
                for side in (-1, 1):
                    for h in (62, 108):
                        s.path([(side * 63, y + 25 * t, h - 9 * (1 - t * t)) for t in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0)], 1.1, 6)
                    c.span(side * DOORWAY, side * (DOORWAY + 5), y - 27, y + 27, 0, LINTEL)
                c.span(-60, 60, y - 27, y + 27, -16, 0)
    return s, c


def side_door():
    """Like the static ones in wagon(), but it slides"""
    s, c = Painted(), Boxes()
    s.brush(COAT).span(134.6, 139.5, -LEAF, LEAF, 4, 247)
    for q in (-LEAF + 4.5, -34, 34, LEAF - 4.5):
        s.span(138.5, 142.6, q - 4.5, q + 4.5, 4.5, 246.5)
    for h in (10, 128, 241):
        s.span(138.5, 142, -LEAF + 1, LEAF - 1, h - 5, h + 5)
    s.brush(IRON)
    for q in (-68, 68):
        s.span(139, 144.2, q - 6, q + 6, 232, 259).tube(142.6, q, 258.5, 5.5, 4.4, 10, pitch=90)
    s.brush(BARE).span(139, 144.6, -84, 84, 97, 104).span(139, 144.8, 62, 72, 82, 119)
    c.span(134, 145, -LEAF, LEAF, 4, 247)
    return s, c


def grille():
    """One looks through it: what lies behind is seen before it can be reached"""
    s, c = Painted(), Boxes()
    s.brush(IRON)
    for x0, x1 in ((0.5, 5), (DOORWAY - 1, DOORWAY + 3)):
        s.span(x0, x1, -2.2, 2.2, 2, LINTEL - 2)
    for h in (4.5, 74, 144, LINTEL - 4.5):
        s.span(4, DOORWAY, -1.8, 1.8, h - 2.5, h + 2.5)
    s.brush(BARE)
    for i in range(1, 5):
        s.tube(4 + 10 * i, 0, LINTEL / 2, 0.9, LINTEL - 8, 8)
    c.span(0.5, DOORWAY + 3, -2.5, 2.5, 2, LINTEL - 2)
    return s, c


def drawbridge():
    """Raised, one sees its top. Two toothed quarters turn with it"""
    s, c, (long, half, _) = Painted(), Boxes(), BRIDGE
    r, n, joints = random.Random(5), 9, [(long - 10) * i / 5 + 3 for i in range(1, 6)]
    wide = 2 * (half - 10) / n
    for i in range(n):                      # planks along it, each one ends on a beam
        y, cut = -half + 10 + wide * i, joints[(3 * i + 1) % 4]
        for x0, x1 in ((6, cut - 0.5), (cut + 0.5, long - 1)):
            s.brush(PLANK).span(x0, x1, y + 0.6, y + wide - 0.6, -2.5, r.uniform(-0.5, 0.0), bevel=0.5)
    s.brush(IRON).span(6, long - 1, -half + 9.5, half - 9.5, -3.5, -2.9)        # dark below the gaps, or from far away light flickers through them
    for x in (*joints, 12):                 # bars against slipping, over the ends of the planks
        s.brush(BARE).span(x - 4, x + 4, -half + 11, half - 11, -1, 0.9, bevel=0.5)
        for q in range(n):
            s.brush(IRON).tube(x, -half + 10 + wide * (q + 0.5), 1.0, 1.4, 1.0, 6, size=2)
    s.brush(COAT)
    for side in (-1, 1):
        s.span(0, long, side * (half - 10), side * half, -20, 5, bevel=1.5)
        s.span(4, long - 2, side * 42, side * 52, -16, -2.8)
        for h in (52, 92):                  # a low railing
            s.span(18, long - 14, side * (half - 7), side * (half - 3), h - 2, h + 2)
        for i in range(6):
            x = 20 + (long - 40) * i / 5
            s.span(x - 2.5, x + 2.5, side * (half - 7.5), side * (half - 2.5), 4, 93.5)
        y = side * (half + 12)              # a quarter of a toothed wheel, it never gets below the floor
        s.brush(IRON).path([(52 * math.cos(t), y, 52 * math.sin(t)) for t in (math.radians(6 + 78 * q / 9) for q in range(10))], 4.2, 8)
        for t in (8, 45, 82):
            s.box(30 * math.cos(math.radians(t)), y, 30 * math.sin(math.radians(t)), 44, 5, 5, pitch=t)
        for i in range(10):                 # teeth
            t = 7 + 76 * i / 9
            s.box(57 * math.cos(math.radians(t)), y, 57 * math.sin(math.radians(t)), 7, 7.4, 4.4, pitch=t, size=7)
        s.brush(BARE).tube(0, y, 0, 11, 13, 14, roll=90)
        s.brush(COAT)
        c.span(0, long, side * (half - 9), side * half, 0, 94)
    for i in range(1, 6):
        s.span((long - 10) * i / 5 - 1, (long - 10) * i / 5 + 7, -half + 9.5, half - 9.5, -17, -2.6)
    c.span(0, long, -half, half, -18, 0)
    return s, c


# --- What somebody left in the rows ---------------------------------------------------------------------------

EARTH, STRAW, WOOD, BARK, TIN = (0.030, 0.021, 0.014), (0.170, 0.130, 0.060), (0.105, 0.072, 0.042), (0.060, 0.047, 0.035), (0.150, 0.155, 0.150)
LEAVES = (0.055, 0.130, 0.026), (0.085, 0.165, 0.032), (0.035, 0.095, 0.024), (0.120, 0.170, 0.040)
BRIGHT = 3.0                                # vertex colors have 8 bits, so what is dark is stored brighter


class Things(Grown):
    """Colors as they are, each part has one"""

    def color(self, rgb):
        return self.paint(rgb[0] * BRIGHT, rgb[2] * BRIGHT, rgb[1] * BRIGHT)

    def leaves(self, blades, size=100.0):
        """`blades`: [(at, along, side, up, length, width, bend, color)], each is a pointed oval that is folded along its middle. The halves are lit differently, the rib is paler"""
        vertices, normals, triangles, colors, uvs = [], [], [], [], []
        for at, d, e, n, long, wide, bend, color in blades:
            first = len(vertices)
            # along the leaf, half of its width there, how far that part lies above the straight line, brightness of rib and edge
            for t, half, lift, rib, edge in ((0.0, 0.0, 0.0, 0.55, 0.55), (0.24, 0.40, 0.07, 1.05, 0.72), (0.52, 0.50, 0.09, 1.25, 0.92), (0.80, 0.27, 0.04, 1.25, 1.02), (1.0, 0.0, 0.0, 1.1, 1.1)):
                line = [at[k] + t * long * d[k] + (lift * long - bend * t * t) * n[k] for k in range(3)]
                for side, shade in ((0, rib),) if half == 0 else ((1, edge), (0, rib), (-1, 0.93 * edge)):
                    vertices.append(tuple(line[k] + side * half * wide * e[k] + (0.16 * half * wide * n[k] if side else 0.0) for k in range(3)))
                    normals.append(kit_lib.unit(tuple(n[k] - 0.38 * side * e[k] for k in range(3))))
                    colors.append(tuple(min(v * shade * BRIGHT, 1.0) for v in color))
                    uvs.append((side * half * wide, t * long))      # cm from the rib and from the stem
            # 0 is where it begins, 10 its tip, between them three rows of left edge, rib, right edge
            for a, b, c in ((0, 1, 2), (0, 2, 3), (1, 4, 5), (1, 5, 2), (2, 5, 6), (2, 6, 3), (4, 7, 8), (4, 8, 5), (5, 8, 9), (5, 9, 6), (7, 10, 8), (8, 10, 9)):
                triangles.append((first + a, first + b, first + c))
        self.corners[len(self.parts)] = colors
        self.parts.append((size, lambda m, error: kit_lib.append_buffers(m, vertices, normals, triangles, uvs)))
        return self


def blade(r, at, d, center, long, wide, bend=0.0, kinds=LEAVES):
    """A leaf for Things.leaves(). Its light comes from outside of the plant, `center`, so that the whole of it looks round"""
    d = kit_lib.unit(d)
    e = kit_lib.unit(kit_lib.cross(d, (r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 1.0)))
    n = kit_lib.cross(e, d)
    out = kit_lib.unit(kit_lib.sub(at, center))
    n = kit_lib.unit(tuple(0.6 * (n[k] if n[2] > 0 else -n[k]) + 0.7 * out[k] + (0, 0, 0.35)[k] for k in range(3)))
    shade = r.uniform(0.7, 1.2)
    return at, d, e, n, long, wide, bend, tuple(v * shade for v in r.choice(kinds))


def lumps(x, y, size, seed=0):
    """Smooth noise from -1 to 1 with a new value every `size` cm, always the same at the same place"""
    i, j = math.floor(x / size), math.floor(y / size)
    u, v = x / size - i, y / size - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

    def at(a, b):
        h = (a * 374761393 + b * 668265263 + seed * 1274126177) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        return ((h ^ (h >> 16)) & 0xffff) / 32767.5 - 1

    return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v


class Living(Things):
    """Things that also tell their material what a part is made of, see GARDEN_LOOK. Everything that grows has more shape here"""
    BARK, EARTH, WOOD, TIN, PLAIN, MOTE, DROP, LEAF, GRAIN = range(9)       # GRAIN is wood that lies along X, the grain of WOOD runs up or along Y
    KIND = 0.08                             # from one kind to the next in the alpha of the vertex color

    def __init__(self):
        super().__init__()
        self.kinds = [(0, self.PLAIN)]

    def of(self, kind, rgb=(0.1, 0.1, 0.1)):
        """Like color(), for a part of this kind"""
        self.kinds.append((len(self.parts), kind))
        return self.color(rgb)

    def made_of(self, part):
        return self.KIND * [kind for first, kind in self.kinds if first <= part][-1]

    def limb(self, points, radii, nu, nv, rgb, ridges=0.0, size=100.0):
        """What has grown along a line, thinner or thicker at each of its points. `ridges`: how deep its bark is torn, in cm"""
        last = len(points) - 1

        def middle(t):
            t = max(0.0, min(1.0, t)) * last
            i = min(int(t), last - 1)
            f, (a, b, c, d) = t - i, [points[max(0, min(last, i + k))] for k in (-1, 0, 1, 2)]
            return tuple(b[k] + 0.5 * f * (c[k] - a[k] + f * (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k] + f * (3 * (b[k] - c[k]) + d[k] - a[k]))) for k in range(3))

        heads = lambda v: kit_lib.unit(kit_lib.sub(middle(v + 0.02), middle(v - 0.02)))
        # Rings are counted from the axis that it never runs along, so it does not twist
        axis = min(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), key=lambda e: max(abs(kit_lib.dot(e, heads(i / 8))) for i in range(9)))

        def point(u, v):
            here, along, turn = middle(v), heads(v), math.tau * u
            right = kit_lib.unit(kit_lib.cross(axis, along))
            over = kit_lib.cross(along, right)
            i = min(int(v * last), last - 1)
            r = radii[i] + (radii[i + 1] - radii[i]) * (v * last - i)
            shade = 1.0
            if ridges:                      # ribs that wander, split and break, and are darkest between them
                c, s, way = math.cos(turn), math.sin(turn), v * math.dist(points[0], points[-1])
                rib = abs(math.sin(5.5 * (turn + 0.30 * lumps(way, 2.0 * c, 21, 1) + 0.16 * lumps(way, 3.0 * s, 8, 2)))) ** 0.6
                rib *= 0.72 + 0.28 * lumps(way + 9 * c, 14 * s, 6.5, 3)
                r += ridges * min(1.0, r / 5) * (rib - 0.6) + 0.07 * r * math.sin(3 * turn + 0.03 * way) + 0.06 * r * lumps(way, 5 * c, 26, 4)
                shade = 0.35 + 0.95 * rib
            place = tuple(here[k] + r * (math.cos(turn) * right[k] + math.sin(turn) * over[k]) for k in range(3))
            return place, tuple(min(v * shade * BRIGHT, 1.0) for v in rgb)

        return self.surface(nu, nv, point, closed=True, size=size)

    def crumbs(self, pieces, size):
        """Small things as one part: [(middle, half sizes, yaw, pitch, color)], eight triangles each and shaded round"""
        vertices, normals, triangles, colors = [], [], [], []
        for middle, half, yaw, pitch, color in pieces:
            to, first = turned(middle, yaw, pitch, 0.0), len(vertices)
            for p in ((1, 0.15, 0), (-1, -0.15, 0), (0.2, 1, 0), (-0.2, -1, 0), (0, 0, 1), (0, 0, -1)):
                vertices.append(to(*(p[k] * half[k] for k in range(3))))
                normals.append(kit_lib.unit(kit_lib.sub(to(*(p[k] / half[k] for k in range(3))), middle)))
                colors.append(tuple(min(v * BRIGHT, 1.0) for v in color))
            triangles += [(first + x, first + y, first + z) for x in (0, 1) for y in (2, 3) for z in (4, 5)]
        self.corners[len(self.parts)] = colors
        self.parts.append((size, lambda m, error: kit_lib.append_buffers(m, vertices, normals, triangles)))
        return self

    def stroke(self, to, line, wide, rgb, size=1.2):
        """Paint on the front of a board. `to`: from turned(), `line`: [(across, up)]"""
        vertices, triangles = [], []
        for i, (a, c) in enumerate(line):
            p, q = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
            long = math.dist(p, q) or 1.0
            half = 0.5 * wide * (0.55 if i in (0, len(line) - 1) else 1.0)
            for side in (-half, half):
                vertices.append(to(a - side * (q[1] - p[1]) / long, -1.0, c + side * (q[0] - p[0]) / long))
            if i:
                triangles += [(2 * i - 2, 2 * i - 1, 2 * i + 1), (2 * i - 2, 2 * i + 1, 2 * i)]
        self.corners[len(self.parts)] = [tuple(v * BRIGHT for v in rgb)] * len(vertices)
        normals = [kit_lib.sub(to(0, -1, 0), to(0, 0, 0))] * len(vertices)
        self.parts.append((size, lambda m, error: kit_lib.append_buffers(m, vertices, normals, triangles)))
        return self


def drawings():
    """What stands on the signs, drawn by hand with a thick brush: [(line, width, color)], cm from the middle of the board"""
    pale, green, orange, yellow = (0.250, 0.300, 0.170), (0.110, 0.220, 0.050), (0.330, 0.140, 0.025), (0.330, 0.250, 0.050)
    ring = lambda x, z, r, n=11, wave=0.0: [(x + (r + wave * math.sin(5 * t)) * math.cos(t), z + (r + wave * math.sin(5 * t)) * math.sin(t)) for t in (math.tau * i / n for i in range(n + 1))]
    leaf = lambda x, z, a, long: [(x + long * t * math.cos(a) - s * 0.28 * long * math.sin(math.pi * t) * math.sin(a), z + long * t * math.sin(a) + s * 0.28 * long * math.sin(math.pi * t) * math.cos(a))
                                  for s, t in ((1, 0.0), (1, 0.25), (1, 0.55), (1, 0.8), (1, 1.0), (-1, 0.8), (-1, 0.55), (-1, 0.25), (-1, 0.0))]
    head = [(ring(0, -0.2, 3.9, 16, 0.25), 0.55, green), ([(-3.0, -1.6), (-2.2, 0.8), (0.1, 2.6)], 0.45, pale), ([(3.0, -1.4), (2.0, 1.0), (0.1, 2.6)], 0.45, pale), ([(0.1, -3.7), (0.0, -1.0), (0.1, 2.4)], 0.5, pale)]
    climber = [([(0.4, -4.8), (0.4, 4.9)], 0.45, pale), ([(0.4 + 0.9 * math.sin(1.5 * z), z) for z in (-4.6 + 0.7 * i for i in range(14))], 0.4, green),
               (leaf(1.2, 1.4, 0.5, 3.8), 0.42, green), (leaf(-0.4, 3.0, 2.7, 3.6), 0.42, green), ([(-0.5, -0.4), (-1.9, -1.2), (-2.6, -3.2)], 0.75, green), ([(1.2, -1.2), (2.5, -2.0), (3.0, -3.8)], 0.75, green)]
    sprout = [([(-5.0, -3.4), (-1.5, -3.0), (1.8, -3.3), (5.2, -3.1)], 0.55, orange), ([(0.0, -3.1), (0.3, -0.8), (0.0, 1.0)], 0.5, green), (leaf(0.0, 1.0, 0.65, 4.4), 0.45, green), (leaf(0.0, 0.8, 2.5, 4.2), 0.45, green)]
    tree = [([(-3.4, -4.6), (-2.9, -2.0), (-3.2, 0.2)], 0.8, orange), (ring(-3.1, 1.6, 2.7, 16, 0.35), 0.5, green), (ring(-4.0, 1.4, 0.35, 5), 0.5, orange), (ring(-2.2, 2.3, 0.35, 5), 0.5, orange), (ring(-2.6, 0.6, 0.35, 5), 0.5, orange),
            (ring(4.2, 2.2, 1.3, 10), 0.5, yellow)] + [([(4.2 + 2.0 * math.cos(t), 2.2 + 2.0 * math.sin(t)), (4.2 + 2.9 * math.cos(t), 2.2 + 2.9 * math.sin(t))], 0.4, yellow) for t in (math.tau * i / 8 for i in range(8))]
    return head, climber, sprout, tree


def garden():
    """Two beds of earth in a wagon, beside the way through it. In one a tree has grown out through the open roof, in the other vegetables stand in rows.
    Somebody looks after them. Returns the shape and what stops a hand: whatever is hard, no leaves."""
    s, c, r, m = Living(), Boxes(), random.Random(77), -PITCH
    own = random.Random(5)                  # where the vegetables stand: (x, along the bed, size, climbs). Earth is heaped up around each, and dark where the stem goes in
    beds = [(-100 + 50 * i + own.uniform(-4, 4), DOOR + 34 + 44 * k + own.uniform(-4, 4), own.uniform(0.5, 1.3), i in (1, 3)) for i in range(5) for k in range(6) if (k % 2 if i in (1, 3) else own.random() < 0.86)]
    front, end, stem = DOOR + 5.5, LONG / 2 - 6.6, (40, 285)            # `stem`: where the tree comes out of the earth, along the bed like `beds`
    hoses = (-91, 9, 109)                   # x of the thin hoses, one beside each row of heads

    def rod(a, b, radius):
        """Stops hands. A path would not do, its ends hang loose and would become hulls of their own"""
        d = kit_lib.sub(b, a)
        c.tube(*(0.5 * (a[k] + b[k]) for k in range(3)), radius, math.dist(a, b), 8, pitch=-math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2])), yaw=math.degrees(math.atan2(d[1], d[0])))

    def earth(q, x, y):
        """Height and brightness of the ground, `y` from the middle of the wagon outwards. `q`: -1 is the bed of the tree"""
        h = 27.5 + 2.6 * lumps(x, y, 58, q) + 1.5 * lumps(x, y, 17, q + 5) + 0.9 * lumps(x, y, 6.5, q + 9)
        shade = 0.95 + 0.22 * lumps(x, y, 6.5, q + 9) + 0.18 * lumps(x, y, 23, q + 14)
        if q < 0:                           # a low wall of earth around the tree keeps the water where it is needed
            d = math.dist((x, y), stem)
            h += 4.0 * math.exp(-((d - 47) / 8) ** 2) + 5.5 * math.exp(-(d / 15) ** 2) - 1.5 * math.exp(-((d - 30) / 10) ** 2)
            shade *= 1.0 - 0.45 * math.exp(-(d / 38) ** 2)
        else:                               # drawn up into rows, with furrows between them
            near = min((x - plant[0]) ** 2 + (y - plant[1]) ** 2 for plant in beds)
            h += 3.6 * math.cos(math.tau * (x + 100) / 50) + 3.5 * math.exp(-near / 110)
            shade *= 1.12 - 0.62 * math.exp(-near / 120) - 0.30 * max(math.exp(-((x - at) / 6) ** 2) for at in hoses)
        # It leans against the walls, and ends below the edge of the board in front
        h = min(h + 5.0 * math.exp((abs(x) - 134) / 6) + 5.0 * math.exp((y - end) / 6), 26.0 + 0.8 * max(0.0, y - front - 2.5), 41.0)
        return h, max(shade, 0.25)

    def ground(q, lower=0.0):
        def point(u, v):
            x, y = (-134.3 + 268.6 * u) * q, front + (end - front) * v              # turned for one of them, or it would face down
            h, shade = earth(q, x, y)
            return (x, m + q * y, h - lower), tuple(v * shade * BRIGHT for v in EARTH)
        return point

    s.of(s.EARTH, EARTH)                    # a coarse one for afar, and right above it the one with all its clods
    for q in (-1, 1):
        s.surface(20, 22, ground(q, 3.0))
    for q in (-1, 1):
        s.surface(84, 92, ground(q), size=2.0)
    top = lambda q, x, y: earth(q, x, abs(y - m))[0]            # `y` as in the mesh
    clods, stones, chips = [], [], []
    for i in range(1250):
        q, x, y = r.choice((-1, 1)), r.uniform(-131, 131), r.uniform(front + 5, end - 2)
        h, shade = earth(q, x, y)
        a = 0.35 + 1.15 * r.random() ** 2.5
        clods.append(((x, m + q * y, h + 0.25 * a), (a, a * r.uniform(0.7, 1.0), a * r.uniform(0.6, 0.9)), r.uniform(0, 360), r.uniform(-30, 30), tuple(v * shade * r.uniform(0.8, 1.5) for v in EARTH)))
    for i in range(130):
        q, x, y = r.choice((-1, 1)), r.uniform(-130, 130), r.uniform(front + 6, end - 3)
        a, light = 0.6 + 1.7 * r.random() ** 3, r.uniform(0.6, 1.3)
        stones.append(((x, m + q * y, earth(q, x, y)[0] + 0.1 * a), (a, a * r.uniform(0.6, 0.9), a * r.uniform(0.4, 0.6)), r.uniform(0, 360), r.uniform(-15, 15), tuple(v * light for v in (0.085, 0.080, 0.070))))
    for i in range(520):                    # chips of bark in the ring around the tree
        t, d, light = r.uniform(0, math.tau), 9 + 33 * r.random() ** 0.7, r.uniform(0.6, 1.5)
        x, y = stem[0] + d * math.cos(t), stem[1] + d * math.sin(t)
        chips.append(((x, m - y, earth(-1, x, y)[0] + r.uniform(0.1, 1.0)), (r.uniform(1.3, 3.4), r.uniform(0.5, 1.1), r.uniform(0.18, 0.4)), r.uniform(0, 360), r.uniform(-24, 24), tuple(v * light for v in (0.075, 0.048, 0.028))))
    s.crumbs(clods, 1.0).crumbs(stones, 1.4).of(s.WOOD).crumbs(chips, 1.6)

    # The tree. Its trunk leans to the light in the middle and goes up through the roof, where one beam was sawn off for it
    trunk = [(41, m - 286, 10), (39.5, m - 284.5, 40), (36, m - 281, 78), (27, m - 272, 122), (22, m - 262, 170), (10, m - 252, 215), (4, m - 250, 262), (-4, m - 254, 300), (-8, m - 257, 326)]
    thick = (12.5, 9.2, 7.8, 6.8, 6.0, 4.9, 3.7, 2.2, 0.2)
    bark = tuple(1.15 * v for v in BARK)
    s.of(s.BARK, BARK).limb(trunk, thick, 48, 76, bark, ridges=1.7)
    for (a, b), wide in zip(zip(trunk, trunk[1:6]), thick):
        rod(a, b, wide - 1.0)
    for q in range(7):                      # roots come out of its foot and go down into the earth, none of them straight
        t, reach, line = math.tau * q / 7 + r.uniform(-0.25, 0.25), r.uniform(34, 66), []
        for d, over in ((0.05, 13), (0.17, 6.5), (0.34, 2.2), (0.55, 0.9), (0.78, -0.3), (1.0, -4.5)):
            a = t + 0.35 * math.sin(4.0 * d + 1.7 * q)
            x, y = stem[0] + d * reach * math.cos(a), stem[1] + d * reach * math.sin(a)
            line.append((x, m - y, earth(-1, x, y)[0] + over))
        s.limb(line, (6.0, 4.6, 3.3, 2.4, 1.6, 0.5), 12, 18, bark, ridges=0.7, size=8.0)
    crown, tips = (4, m - 255, 268), []
    for i in range(19):
        k = 4 + i % 4
        a = trunk[k]
        t = 2.4 * i + r.uniform(-0.3, 0.3)
        reach, up = r.uniform(55, 104), r.uniform(12, 74)
        end_ = (max(-112, min(112, a[0] + reach * math.cos(t))), max(m - 400, min(m - 150, a[1] + reach * math.sin(t))), min(a[2] + up, 342))
        bow = tuple(0.5 * (a[j] + end_[j]) + (r.uniform(-7, 7), r.uniform(-7, 7), -9)[j] for j in range(3))
        s.limb([a, bow, end_], (0.62 * thick[k], 0.30 * thick[k] + 0.35, 0.35), 8, 9, bark, size=3.0)
        for v in (0.42, 0.6, 0.76, 0.9, 1.0):       # on the bent line, not beside it
            v *= 2
            j = min(int(v), 1)
            p, q, f = (a, bow, end_)[j], (a, bow, end_)[j + 1], v - j
            tips.append(tuple(p[n] + (q[n] - p[n]) * f for n in range(3)))
    groups, fruit = [[], [], []], []
    for i, tip in enumerate(tips):
        for k in range(4):                  # twigs, with leaves on both sides in turn and one at the end. Young ones are lighter
            out = kit_lib.unit(kit_lib.sub(tip, crown))
            way = kit_lib.unit((0.6 * out[0] + r.gauss(0, 0.6), 0.6 * out[1] + r.gauss(0, 0.6), 0.35 * out[2] + r.gauss(0.1, 0.4)))
            long = r.uniform(15, 30)
            last = tuple(tip[j] + long * way[j] - (4.0 if j == 2 else 0.0) for j in range(3))
            if abs(last[0]) > 118 or not m - 402 < last[1] < m - 143 or last[2] > 354:         # not too close to a lamp
                continue
            s.of(s.BARK, BARK).path([tip, tuple(0.5 * (tip[j] + last[j]) + (1.5 if j == 2 else 0.0) for j in range(3)), last], 0.26, 4, size=1.5)
            if k == 0 and i % 7 == 3 and tip[2] < 320:
                fruit.append(tip)
            beside = kit_lib.unit(kit_lib.cross(way, (0.0, 0.0, 1.0)))
            for q in range(8):
                t, side = (0.16 + 0.12 * q, 1 if q % 2 else -1) if q < 7 else (1.0, 0)
                at = tuple(tip[j] + (last[j] - tip[j]) * t for j in range(3))
                d = tuple((0.55 if side else 1.0) * way[j] + 0.85 * side * beside[j] + r.gauss(0, 0.16) - (0.30 if j == 2 else 0.0) for j in range(3))
                size = r.uniform(0.75, 1.15) * (1.0 - 0.25 * t)
                leaf = blade(r, at, d, crown, 14.0 * size, 7.4 * size, r.uniform(1, 4), LEAVES if t < 0.7 else (LEAVES[1], LEAVES[3], LEAVES[0]))
                warm, fresh = r.uniform(0.75, 1.35), r.uniform(0.92, 1.10)      # no two of them have the same green
                groups[(i + k + q) % 3].append((*leaf[:7], (leaf[7][0] * warm, leaf[7][1] * fresh, leaf[7][2] * r.uniform(0.7, 1.3))))
    for x, y, z in fruit:                   # it carries
        s.of(s.PLAIN, (0.060, 0.080, 0.030)).path([(x, y, z), (x + 0.6, y, z - 3.5), (x + 0.3, y, z - 6)], 0.18, 4, size=1.5)
        s.of(s.PLAIN, (0.330, r.uniform(0.105, 0.170), 0.022)).lathe(x + 0.3, y, z - 8.6, [(0.2, -2.7), (1.7, -2.2), (2.7, -0.8), (2.8, 0.6), (1.9, 2.1), (0.5, 2.4), (0.1, 1.9)], 12, smooth=True, size=2.5)
    # What has fallen, most of it below the crown
    for q in range(95):
        x, y = max(-126, min(126, r.gauss(10, 70))), m + max(-404, min(112, r.gauss(-250, 105)))
        on = y < m - DOOR - 8
        if not on and y < m - DOOR + 2:
            continue
        h = top(-1, x, y) if on else 1.7 if abs(y - m) < 63 else 0.3
        groups[q % 3].append(((x, y, h + r.uniform(0.4, 2.2)), kit_lib.unit((r.gauss(0, 1), r.gauss(0, 1), 0.05)), (0.7, -0.7, 0), (0, 0, 1), r.uniform(8, 13), r.uniform(5, 7), 0.4, r.choice(((0.170, 0.105, 0.030), (0.120, 0.060, 0.022), LEAVES[3]))))
    # Grass in tufts: thick around the ring of the tree, thin towards the walls
    tufts = []
    while len(tufts) < 125:
        x, y = r.uniform(-129, 129), r.uniform(front + 6, end - 4)
        d = math.dist((x, y), stem)
        if d > 43 and r.random() < 0.16 + math.exp(-(d - 43) / 34):
            tufts.append((x, y))
            high = r.uniform(0.65, 1.0) * (1.25 if d < 80 else 0.9)
            for i in range(r.randint(6, 11)):
                t, out = r.uniform(0, math.tau), r.uniform(0.05, 0.55)
                at = (x + 5 * out * math.cos(t), m - y + 5 * out * math.sin(t))
                groups[i % 3].append(blade(r, (*at, earth(-1, x, y)[0] - 0.8), (out * math.cos(t), out * math.sin(t), 1), (x, m - y, -60), high * r.uniform(12, 25), r.uniform(1.1, 2.0), r.uniform(1.5, 8), (LEAVES[0], LEAVES[1], LEAVES[2], (0.125, 0.130, 0.040))))
    for x, y in r.sample(tufts, 17):        # and between it some small white flowers
        x, y = x + r.uniform(-5, 5), y + r.uniform(-5, 5)
        z = earth(-1, x, y)[0]
        head = (x + r.uniform(-3, 3), m - y + r.uniform(-3, 3), z + r.uniform(13, 21))
        s.of(s.PLAIN, (0.060, 0.110, 0.030)).path([(x, m - y, z - 1), (0.4 * x + 0.6 * head[0], 0.4 * (m - y) + 0.6 * head[1], 0.5 * (z + head[2])), head], 0.2, 4, size=1.5)
        for i in range(7):
            t = math.tau * i / 7
            groups[i % 2].append(((*head[:2], head[2] + 0.1), (math.cos(t), math.sin(t), 0.12), (-math.sin(t), math.cos(t), 0), (0, 0, 1), 2.4, 1.5, 0.3, (0.270, 0.270, 0.245)))
        s.of(s.PLAIN, (0.330, 0.230, 0.030)).crumbs([((*head[:2], head[2] + 0.35), (0.55, 0.55, 0.35), 0, 0, (0.330, 0.230, 0.030))], 1.0)
    # Rows of vegetables: low heads, and tied to poles something that climbs
    for x, y, size, climbs in beds:
        z, y = earth(1, x, y)[0], m + y
        if climbs:                          # two stems wind up a pole, and the leaves grow out of them
            high = r.uniform(118, 164)
            pole = [(x, y, z - 8), (x + r.uniform(-1.5, 1.5), y + r.uniform(-1, 1), 96), (x + r.uniform(-2, 2), y, 176)]
            s.of(s.WOOD, tuple(1.2 * v for v in WOOD)).limb(pole, (1.35, 1.2, 0.9), 8, 8, tuple(1.2 * v for v in WOOD), size=2.4)
            rod(pole[0], pole[2], 1.2)
            first = r.uniform(0, math.tau)
            wound = lambda h, k: (first + k * math.pi + 0.085 * h, 2.4 + 5.0 * math.exp(-(h - 26) / 12))
            for k, over in ((0, high), (1, 0.8 * high)):
                s.of(s.PLAIN, (0.070, 0.105, 0.030)).path([(x + b * math.cos(a), y + b * math.sin(a), h) for h in (z - 2 + (over - z) * j / 26 for j in range(27)) for a, b in (wound(h, k),)], 0.42, 5, size=8)
            for q in range(58):
                h = z + 6 + (high - 30) * (q + r.uniform(0, 1)) / 58
                a, b = wound(h, q % 2 if h < 0.8 * high else 0)
                t = a + r.uniform(-0.9, 0.9)
                groups[q % 3].append(blade(r, (x + b * math.cos(a), y + b * math.sin(a), h), (math.cos(t), math.sin(t), r.uniform(-0.45, 0.25)), (x, y, h - 4), r.uniform(9, 15) * (1.15 - 0.4 * h / 170), r.uniform(6, 10), 2.0, LEAVES[:3]))
            for q in range(5):              # and pods
                h = r.uniform(60, 0.85 * high)
                a, b = wound(h, 0)
                a, long = a + r.uniform(-0.5, 0.5), r.uniform(8, 13)
                line = [(x + (b + o) * math.cos(a), y + (b + o) * math.sin(a), h - d * long) for o, d in ((0, 0), (3.0, 0.12), (4.0, 0.5), (3.4, 1.0))]
                s.of(s.PLAIN, (0.085, 0.170, 0.040)).limb(line, (0.15, 0.55, 0.6, 0.1), 6, 6, (0.085, 0.170, 0.040), size=1.5)
            for h, turn in ((62, 14), (104, -10), (146, 8)):        # tied with straw
                s.of(s.PLAIN, STRAW).tube(x, y, h, 3.1 if h < high else 1.6, 0.9, 8, pitch=turn, size=1.5)
        else:                               # wide leaves lie outside, the heart is closed
            lean, size = r.uniform(0, math.tau), 0.55 + 0.6 * size
            for q in range(5):              # and between two of them something has just come up
                t = 1.26 * q + lean
                groups[q % 3].append(blade(r, (x, y + 22, earth(1, x, y - m + 22)[0] - 0.5), (math.cos(t), math.sin(t), 0.9), (x, y + 22, z - 12), r.uniform(4, 8), r.uniform(2.4, 3.8), 1.5, (LEAVES[1], LEAVES[3])))
            s.of(s.PLAIN, (0.075, 0.130, 0.045)).lathe(x, y, z + 6.0 * size, [(0.2, -5.5 * size), (4.0 * size, -3.0 * size), (5.2 * size, 0.5 * size), (4.0 * size, 3.8 * size), (0.1, 5.4 * size)], 12, smooth=True, size=3.0)
            for q in range(24):
                t, up = 2.4 * q + lean, 0.10 + 1.9 * (q / 24) ** 1.3
                over = q > 14               # these lie around the heart
                at = (x + (3.6 * size * math.cos(t) if over else 0), y + (3.6 * size * math.sin(t) if over else 0), z + (1.5 if over else -0.5))
                groups[q % 3].append(blade(r, at, ((0.45 if over else 1.0) * math.cos(t), (0.45 if over else 1.0) * math.sin(t), up), (x, y, z - 14), size * (r.uniform(9, 12) if over else r.uniform(14, 21)),
                                           size * r.uniform(10, 14), 3.4 if over else 1.5, ((0.060, 0.125, 0.045), (0.080, 0.150, 0.050), (0.045, 0.100, 0.050), (0.095, 0.150, 0.060))))
    s.of(s.LEAF, LEAVES[0])
    for blades, size in zip(groups, (100, 3.0, 1.5)):       # two thirds of them are gone from afar
        s.leaves(blades, size)

    # Signs of care. Strings from pole to pole with a knot at each
    for i in (1, 3):
        line = [plant for plant in beds if plant[3] and (plant[0] < 0) == (i == 1)]
        for a, b in zip(line, line[1:]):
            s.of(s.PLAIN, STRAW).path([(a[0], m + a[1], 150), (0.5 * (a[0] + b[0]), m + 0.5 * (a[1] + b[1]), 145), (b[0], m + b[1], 150)], 0.28, 4, size=1.5)
        for a in line:
            s.of(s.PLAIN, STRAW).tube(a[0], m + a[1], 150, 1.9, 2.4, 8, size=1.5)
    # The tree has a pole to lean on, with a soft band around both
    s.of(s.WOOD).limb([(52, m - 262, 16), (51, m - 263, 90), (50, m - 262, 158)], (2.3, 2.1, 1.9), 9, 10, tuple(1.15 * v for v in WOOD), size=4.5)
    rod((52, m - 262, 16), (50, m - 262, 158), 2.0)
    for h in (116, 121):                    # an eight: once around the trunk, once around the pole
        (ax, ay, a), (bx, by, b) = (28.0, m - 273.0, 8.9), (50.5, m - 262.6, 2.8)
        out = math.atan2(by - ay, bx - ax)
        loop = [(ax + a * math.cos(out + t), ay + a * math.sin(out + t), h) for t in (0.75 + (math.tau - 1.5) * i / 14 for i in range(15))]
        loop += [(bx + b * math.cos(out + math.pi - t), by + b * math.sin(out + math.pi - t), h + 0.8) for t in (0.75 + (math.tau - 1.5) * i / 8 for i in range(9))]
        s.of(s.PLAIN, STRAW).path([*loop, loop[0]], 0.55, 6, size=2.0)
    # Water: a tank at the wall, thin hoses on forked sticks along the rows, and now and then a drop
    rubber, wall = (0.016, 0.017, 0.016), m + LONG / 2 - 7
    s.of(s.TIN, (0.085, 0.110, 0.105)).box(95, wall - 9, 122, 36, 16, 42, bevel=1.5).tube(95, wall - 9, 144.5, 4.5, 4, 12)
    s.of(s.TIN, (0.050, 0.045, 0.040)).box(95, wall - 9, 110, 38, 17.6, 3).box(95, wall - 9, 134, 38, 17.6, 3).box(95, wall - 8.5, 99.5, 42, 17, 3)
    c.box(95, wall - 9, 122, 37, 17, 45)
    swing = lambda x, y: 43.0 - 1.3 * math.sin(math.pi * (y - DOOR - 24) / 53) ** 2 + 0.4 * math.sin(x)      # height of a hose, `y` as in `beds`
    s.of(s.PLAIN, rubber).path(kit.rounded([(95, wall - 9, 100), (95, wall - 9, 52), (hoses[2] - 1, wall - 9, 45), (hoses[0], wall - 9, 45)], 6), 0.6, 6, size=1.8)
    drops = []
    for i, x in enumerate(hoses):
        s.of(s.PLAIN, rubber).path([(x, wall - 9, 45)] + [(x, m + y, swing(x, y)) for y in range(400, DOOR + 23, -9)], 0.5, 6, size=1.8)
        for y in range(DOOR + 24, 410, 53):
            s.of(s.WOOD).path([(x + 1.0, m + y, 20), (x + 1.0, m + y, 44.5)], 0.55, 5, size=1.6)
        for plant in beds:
            if abs(plant[0] + 9 - x) < 9:
                drops.append(((x, m + plant[1], swing(x, plant[1])), (0.28, 0.28, 0.40), 0, 0, (r.random() / BRIGHT, r.random() / BRIGHT, 0.0)))
    s.of(s.DROP).crumbs(drops, 1.0)         # the color of a drop says when it falls, that of a mote where it floats
    # Small boards with what grows here, painted by hand, and one at the tree
    head, climber, sprout, tree = drawings()
    for x, y, yaw, lean, picture in ((-92, m + DOOR + 13, 4, 3, head), (-40, m + DOOR + 14, -5, -4, climber), (10, m + DOOR + 13, 2, 2, sprout), (61, m + DOOR + 14, -6, -3, climber), (108, m + DOOR + 13, 7, 5, head),
                                     (-34, m - DOOR - 15, 176, 3, tree)):
        q = 1 if y > m else -1
        place = (x, y, 49)
        to = turned(place, yaw, lean, 8.0)
        s.of(s.WOOD, tuple(1.3 * v for v in WOOD)).box(x, y + 2.2 * q, 35, 1.8, 1.2, 34, pitch=lean, size=1.6)
        s.of(s.GRAIN, (0.150, 0.112, 0.070)).box(*place, 19, 1.5, 13, pitch=lean, yaw=yaw, roll=8.0, size=6.0)
        for line, wide, color in picture:
            s.of(s.PLAIN, color).stroke(to, line, wide, color)
        c.box(x, y + q, 49, 18, 3, 13)
    # Boards to kneel and to walk on, worn pale where feet go, and a tin turned over the youngest plant
    s.of(s.WOOD, tuple(1.25 * v for v in WOOD)).box(27, m + 292, 34, 20, 118, 3, yaw=5, pitch=1.5).box(27, m + 292, 31.5, 24, 7, 3, yaw=5).tube(3, m + 392, 41, 0.1, 0.1, 4)
    c.box(27, m + 292, 34, 20, 118, 3, yaw=5)
    s.of(s.TIN, TIN).lathe(3, m + 392, 27, [(0.4, 13), (6, 13), (6.6, 0), (6.1, 0)], 12)
    nails = []
    for i in range(4):
        y, shift = -48 + 32 * i, r.uniform(-3, 3)

        def worn(u, v, y=y, shift=shift):
            across = -14.6 + 29.2 * v
            tread = math.exp(-((y + across + 5 * lumps(260 * u, y, 60, 3)) / 36) ** 2) * (0.65 + 0.35 * lumps(260 * u, y + across, 19, 8)) * (0.55 + 0.45 * math.sin(math.pi * v))
            return (-129 + 258 * u + shift, m + y + across, 1.35 - 0.35 * tread), tuple(BRIGHT * (0.80 * a + (b - 0.80 * a) * tread) for a, b in zip(WOOD, (0.215, 0.165, 0.105)))

        s.of(s.GRAIN, tuple(0.8 * v for v in WOOD)).box(shift, m + y, 0.0, 258, 29.2, 1.8, size=20).surface(34, 6, worn, size=20)
        nails += [((side * 122 + shift, m + y + q * 10, 1.35), (0.55, 0.55, 0.16), 0, 0, (0.050, 0.046, 0.042)) for side in (-1, 1) for q in (-1, 1)]
    s.of(s.TIN, TIN).crumbs(nails, 1.0)
    # What it takes. A can with water in it, a spade in the earth, and on the edge of the board a trowel and a cup
    x, y = -104, m + 108
    s.of(s.TIN, TIN).lathe(x, y, 1.0, [(0.4, 0.3), (11, 0.3), (11.4, 1.5), (11.0, 2.4), (11.0, 21), (11.7, 22), (11.7, 24), (10.4, 24), (10.2, 17), (0.2, 17)], 20)
    s.path([(x + 9, y, 6), (x + 20, y, 17), (x + 29, y, 29)], 1.3, 9).lathe(x + 29.5, y, 28.5, [(1.3, 0), (3.6, 3.2), (3.4, 3.8), (0.2, 4.4)], 12, size=4)
    s.path([(x + 10.5, y, 23), (x + 20, y, 23), (x + 24.5, y, 23)], 0.45, 5, size=1.5)
    s.path([(x + 10.6 * math.cos(t), y, 24 + 13 * math.sin(t)) for t in (math.pi * i / 10 for i in range(11))], 0.75, 7).path([(x - 10.5, y, 21), (x - 18, y, 23), (x - 19, y, 14), (x - 10.8, y, 7)], 0.75, 7)
    c.tube(x, y, 12.5, 11.5, 24, 10)
    s.box(104, m - 158, 33, 13, 1.2, 22, pitch=4, yaw=20)
    s.of(s.WOOD, tuple(1.3 * v for v in WOOD)).tube(103, m - 158, 77, 1.5, 72, 8, pitch=4, yaw=20)
    c.tube(103, m - 158, 73, 1.5, 80, 6, pitch=4, yaw=20)
    y = m - DOOR - 4.2
    s.of(s.TIN, TIN).crumbs([((74, y, 34.0), (7.5, 2.9, 0.5), 4, 0, TIN)], 2.0).path([(68, y, 34.1), (64, y, 35.4), (61, y, 35.0)], 0.45, 6, size=2.0).lathe(98, y, 33.0, [(0.2, 0.2), (3.1, 0.2), (3.7, 7.5), (3.4, 7.5), (2.9, 1.2), (0.2, 1.2)], 14, size=3.0)
    s.of(s.GRAIN, (0.160, 0.105, 0.060)).limb([(61.5, y, 35.0), (56, y, 35.0), (50, y, 34.8)], (1.0, 1.5, 1.1), 9, 6, (0.160, 0.105, 0.060), size=2.5)
    # Pollen in the light
    s.of(s.MOTE).crumbs([((r.uniform(-105, 105), m + r.choice((-1, -1, 1)) * r.uniform(60, 390), r.uniform(70, 235)), (0.20, 0.20, 0.20), 0, 0, tuple(r.random() / BRIGHT for _ in range(3))) for _ in range(54)], 1.0)
    return s, c


def things():
    """In the third row: seeds that have come up on the bench of the one who lived there, a bed, a cloth, and a seat at the open end of the last wagon."""
    s, r, m = Things(), random.Random(78), -2 * PITCH
    top = 81.5
    blades = [[], []]
    for i in range(11):                     # tins with earth and what comes out of it
        x, y = 104 + r.uniform(-5, 5), m - 170 + 28 * i + r.uniform(-4, 4)
        size, h = r.uniform(4.6, 7.4), r.uniform(9, 13)
        s.color(tuple(v * r.uniform(0.5, 1.1) for v in ((0.170, 0.050, 0.030) if i in (2, 7) else TIN))).lathe(x, y, top, [(0.3, 0.2), (size, 0.2), (size, h), (size - 0.5, h), (size - 0.6, h - 2)], 12)
        s.color(EARTH).tube(x, y, top + h - 3, size - 0.5, 2, 12)
        if i == 5:                          # nothing came up in this one
            continue
        for q in range(r.randint(5, 9)):
            t, long = r.uniform(0, math.tau), r.uniform(6, 15) * (1.6 if i in (3, 8) else 1.0)
            stem = (x + 0.4 * size * math.cos(t), y + 0.4 * size * math.sin(t), top + h - 2)
            tip = (stem[0] + r.uniform(-3, 1), stem[1] + r.uniform(-3, 3), stem[2] + long)
            s.color(LEAVES[0]).path([stem, tip], 0.22, 4, size=1.2)
            for k in range(4):
                blades[k % 2].append(blade(r, tip, (math.cos(t + 1.57 * k), math.sin(t + 1.57 * k), 0.25), (x, y, top), r.uniform(3.5, 6.5), r.uniform(2.4, 4), 0.6))
    s.leaves(blades[0], 100).leaves(blades[1], 3.0)
    s.color((0.115, 0.120, 0.118)).lathe(84, m + 118, top, [(0.3, 0.2), (4, 0.2), (4.2, 8.5), (3.8, 8.5), (3.6, 1)], 14).path([(87.8, m + 118, top + 7), (91, m + 118, top + 6), (90.6, m + 118, top + 2.5), (87.6, m + 118, top + 1.8)], 0.4, 5)
    s.color((0.075, 0.085, 0.092)).lathe(80, m + 88, top, [(0.3, 0.2), (8.5, 0.2), (9.4, 5), (8.6, 12), (4.5, 15), (0.3, 15.6)], 16).path([(88, m + 88, top + 7), (95, m + 88, top + 12), (97, m + 88, top + 13)], 1.2, 7)
    s.path([(80, m + 80, top + 12), (80, m + 82, top + 22), (80, m + 94, top + 22), (80, m + 96, top + 12)], 0.6, 6)
    for i, (y, high, color) in enumerate(((-150, 17, TIN), (-128, 13, (0.120, 0.085, 0.030)), (-60, 19, (0.050, 0.075, 0.080)), (-38, 12, TIN), (30, 16, (0.140, 0.045, 0.028)), (96, 14, TIN))):     # on the shelf
        s.color(color).lathe(107, m + y, 161.2, [(0.3, 0.2), (5.5, 0.2), (5.5, high), (0.3, high + 0.4)], 12)
    # The bed: a straw sack, a blanket that hangs down in front, a pillow
    def soft(x0, x1, y0, y1, z, high, color):
        def point(u, v):
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
            edge = min(1.0, 7 * min(u, 1 - u)) * min(1.0, 4 * min(v, 1 - v))
            h = z + high * math.sqrt(max(edge, 0)) * (1 + 0.10 * math.sin(x / 11 + y / 17) + 0.06 * math.sin(y / 5.1 - x / 23))
            return (x, y, h), tuple(c * r.uniform(0.85, 1.1) * BRIGHT for c in color)
        s.surface(26, 10, point)

    b = m + LONG / 2
    soft(-114, 114, b - 94, b - 21, 44.5, 14, STRAW)
    soft(-110, -66, b - 86, b - 28, 57, 11, (0.200, 0.185, 0.150))

    def blanket(u, v):
        x, w = -40 + 150 * u, 128 * v                       # w: along it, from the wall over the edge and down
        flat = min(w, 76)
        down = max(0.0, w - 76)
        fold = 1.6 * math.sin(x / 8.5 + 0.8 * math.sin(w / 19)) + 1.1 * math.sin(x / 21 + w / 13)
        y = b - 21 - flat - (2.2 + 0.9 * fold if down else 0) - 0.12 * down
        z = 60.5 + fold * (0.5 if not down else 0.0) - down * (0.96 + 0.05 * math.sin(x / 14)) - (0.0 if not down else 1.0)
        shade = (0.62 if int(w / 15) % 4 == 1 else 1.0) * r.uniform(0.9, 1.08)
        return (x, y, z), tuple(c * shade * BRIGHT for c in (0.150, 0.052, 0.030))
    s.surface(44, 34, lambda u, v: blanket(1 - u, v))
    # A cloth on a line, pulled aside: it closed off the bed
    line = b - 128
    s.color((0.09, 0.08, 0.07)).path([(-121, line, 236), (-40, line, 231), (40, line, 231), (121, line, 236)], 0.5, 5)

    def cloth(u, v):
        x = -118 + 62 * u
        wave = 5.5 * math.sin(u * 27 + 0.7 * math.sin(4 * v)) * (0.55 + 0.45 * v)
        shade = 0.75 + 0.35 * math.cos(u * 27 + 0.6)
        return (x + 2.5 * math.sin(v * 3 + u * 6), line + wave, 231 - 196 * v), tuple(c * shade * r.uniform(0.94, 1.05) * BRIGHT for c in (0.105, 0.120, 0.105))
    s.surface(60, 12, cloth)
    # Sacks of earth beside the door to the next wagon, a box to sit on in front of the bench
    for x, y, size, lean in ((-92, -338, 25, 0.1), (-96, -286, 23, -0.2), (-90, -314, 21, 0.3)):
        up = 0 if lean < 0.25 else 33
        s.color(tuple(v * r.uniform(0.8, 1.1) for v in (0.120, 0.100, 0.066))).lathe(x, m + y, up, [(0.3, 0.3), (size, 1), (size + 3, 12), (size + 1, 26), (size * 0.55, 37), (3, 43), (6, 49), (0.3, 50)], 14, True)
    s.color(WOOD)
    for x, y in ((34, m - 40), (-52, m - 3 * PITCH - 292)):
        for h in (5, 17, 29):
            for side in (-1, 1):
                s.span(x + side * 17, x + side * 18.6, y - 21, y + 21, h - 4.5, h + 4.5).span(x - 17, x + 17, y + side * 19.5, y + side * 21, h - 4.4, h + 4.4)
        for i in range(3):
            s.span(x - 19 + 12.8 * i, x - 6.8 + 12.8 * i, y - 22, y + 22, 33.6, 35.4 + r.uniform(-0.2, 0.2))
    s.color((0.115, 0.120, 0.118)).lathe(-88, m - 3 * PITCH - 312, 0.2, [(0.3, 0.2), (4, 0.2), (4.2, 8.5), (3.8, 8.5), (3.6, 1)], 14)     # and a cup beside that at the open end
    # Rolled up on two of the beds
    for side, i, h in ((-1, 0, 36), (1, 3, 108)):
        y = m - PITCH - LONG / 2 + 24 + (LONG - 48) * (i + 0.5) / 4
        s.color(STRAW).tube(side * 92, y + 72, h + 13, 12.5, 52, 14, pitch=90).color((0.080, 0.075, 0.066))
        for q in (-15, 15):
            s.tube(side * 92 + q, y + 72, h + 13, 12.9, 2.5, 14, pitch=90)
    return s


def lone_wagon(kind):
    """One wagon without its row. The open one was used for bulk: no roof, one door."""
    s, c, r = Painted(), Boxes(), random.Random(410)
    if kind != 'open':
        wagon(s, c, 0, 'closed', 0, r, 2 if kind == 'braced' else 1)
        return s, c
    a, b = -LONG / 2, LONG / 2
    wagon(s, Boxes(), 0, 'flat', 0, r)      # what carries it, and the floor. Its load is left out by bars == 0
    c.span(-HALF, HALF, a, b, SILL, 0)
    for end, out in ((a, 1), (b, -1)):
        s.brush(COAT).span(-138, 138, end, end + out * 9, -2, 240)
        c.span(-138, 138, *sorted((end, end + out * 9)), 0, 240)
        for z in (60, 124, 188):
            s.span(-126, 126, end + out, end - out * 5, z - 7, z + 7, bevel=2)
    s.brush(BARE)
    for x in (76, 122):
        s.span(x - 2, x + 2, b + 1, b + 7, -12, 252)
    for i in range(7):
        s.tube(99, b + 4, 22 + 35 * i, 1.7, 46, 8, pitch=90)
    s.brush(COAT)
    for side, parts in ((-1, ((a, b),)), (1, ((a, -DOOR), (DOOR, b)))):
        for y0, y1 in parts:
            s.span(side * 134, side * 138, y0 + 1, y1 - 1, -2, 238).span(side * 130, side * HALF, y0, y1, 232, 246).span(side * 136, side * 144.4, y0 + 1, y1 - 1, -2, 10)
            c.span(side * 134, side * HALF, y0, y1, 0, 246)
            n = round((y1 - y0) / 100)
            for i in range(n + 1):
                at = y0 + 6 + (y1 - y0 - 12) * i / n
                s.span(side * 136, side * (HALF if i in (0, n) or side < 0 else 141), at - 5, at + 5, 9, 233)
    s.span(140, 143, -DOOR - 170, -DOOR - 6, 10, 226)                                       # its door, pushed aside
    for q in (-166, -88, -10):
        s.span(142, 144.6, -DOOR + q - 4, -DOOR + q + 4, 10.5, 225.5)
    for h in (16, 118, 220):
        s.span(142, 144.2, -DOOR - 169, -DOOR - 7, h - 5, h + 5)
    return s, c


def wheels():
    """Axles that wait for a wagon: four on the floor, three on top of them."""
    s, c = Painted(), Boxes()
    for row, n in enumerate((4, 3)):
        for i in range(n):
            y, z = (i - (n - 1) / 2) * 98, 47 + 82 * row
            s.brush(IRON).tube(0, y, z, 7, 214, 10, pitch=90)
            for side in (-1, 1):
                s.brush(BARE).tube(side * 75, y, z, 46, 13, 24, pitch=90)
                s.brush(IRON).tube(side * 68, y, z, 50, 3, 24, pitch=90).tube(side * 102, y, z, 12, 14, 12, pitch=90).tube(side * 82.5, y, z, 15, 4, 12, pitch=90)
    c.span(-112, 112, -196, 196, 0, 98).span(-112, 112, -147, 147, 98, 178)
    return s, c


# --- The station --------------------------------------------------------------------------------------------

def spread(s, x, y, z0, z1, small, wide, deep):
    """The head of a column: grows from `small` to `wide` along X and to `deep` along Y in a quarter of an ellipse, so two of them make an arch."""
    def ring(t):
        z, k = z0 + (z1 - z0) * t, 1 - math.sqrt(max(1 - t * t, 0.0))
        a, b = small + (wide - small) * k, small + (deep - small) * k
        return [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)]

    return s.solid(*(ring(t) for t in (0, 0.3, 0.52, 0.69, 0.82, 0.915, 0.975, 1.0)), size=60)


SLABS = (-170, 880, -262, 560, 460, 12, 5, -17), (345, 960, -96, 330, 520, -14, 20, -48), (-420, 1130, -190, 460, 400, 38, -12, -30), (90, 1420, -345, 700, 520, -8, 7, 12)
BEAM = (LAMPS[BAY] + 310, 1010, 190)        # hole in the ceiling of the side hall, light falls through it onto the second slab: x, y, half of its width


def fallen(low):
    """What fell down in the side hall: boxes (center, size, yaw, pitch, roll) and the rods that stick out of what broke. The same for the stone and for the metal."""
    r = random.Random(93)
    m, floor = LAMPS[BAY], low - 160
    boxes, rods = [], []

    def rod(points):
        rods.append([tuple(q) for q in points])

    for dx, y, z, wide, long, yaw, pitch, roll in SLABS:
        at = turned((m + dx, y, z), yaw, pitch, roll)
        turn = (yaw, pitch, roll)
        boxes.append((at(0, 0, 0), (wide * 0.80, long * 0.78, 44), *turn))
        boxes.append((at(0, 0, -36), (wide * 0.78, 34, 34), *turn))                         # its ribs
        for u in (-0.27, 0.25):
            boxes.append((at(wide * u, 0, -34), (30, long * 0.76, 32), *turn))
        for side in (-1, 1):                                                                # nothing breaks along a line: short pieces of different length on all four edges
            n = max(3, round(long / 90))
            for i in range(n):
                more, w = r.uniform(4, 0.11 * wide), long * 0.78 / n
                b = -long * 0.39 + w * (i + 0.5)
                boxes.append((at(side * (wide * 0.40 + more / 2 - 3), b, r.uniform(-3, 2)), (more + 6, w * r.uniform(0.8, 1.02), r.uniform(26, 42)), *turn))
                if r.random() < 0.75:
                    a, out, bend = side * (wide * 0.40 + more - 8), side * r.uniform(26, 70), r.uniform(-34, 34)
                    p, q = at(a, b, 6), at(a + out, b + bend * 0.3, 8)
                    rod([p, q, (q[0] + (q[0] - p[0]) * 0.5 + bend, q[1] + (q[1] - p[1]) * 0.4, q[2] - abs(out) * r.uniform(0.3, 1.1))])
            n = max(3, round(wide / 90))
            for i in range(n):
                more, w = r.uniform(4, 0.12 * long), wide * 0.80 / n
                a = -wide * 0.40 + w * (i + 0.5)
                boxes.append((at(a, side * (long * 0.39 + more / 2 - 3), r.uniform(-3, 2)), (w * r.uniform(0.8, 1.02), more + 6, r.uniform(26, 42)), *turn))
                if r.random() < 0.75:
                    b, out, bend = side * (long * 0.39 + more - 8), side * r.uniform(26, 80), r.uniform(-34, 34)
                    p, q = at(a, b, 6), at(a + bend * 0.3, b + out, 8)
                    rod([p, q, (q[0] + (q[0] - p[0]) * 0.4, q[1] + (q[1] - p[1]) * 0.5 + bend, q[2] - abs(out) * r.uniform(0.3, 1.1))])
    # A slope of pieces out to the track, and a heap below the slab that leans, so that something holds it
    for i in range(46):
        far = r.random() ** 1.4
        size, y = r.uniform(26, 150) * (0.55 + 0.6 * far), 520 + 1250 * far
        x, z = m + r.uniform(-1, 1) * (330 + 420 * far), max(floor, low + 30 - 330 * far) + size * 0.15
        boxes.append(((x, max(y, 480 + size * 0.75), z), (size * r.uniform(0.8, 1.7), size * r.uniform(0.7, 1.2), size * r.uniform(0.35, 0.8)), r.uniform(0, 180), r.uniform(-28, 28), r.uniform(-28, 28)))
    for i in range(44):
        k = r.random()
        size = r.uniform(34, 110) * (1.15 - 0.6 * k)
        x, y = m + 335 + r.uniform(-1, 1) * 210 * (1.1 - k), 985 + r.uniform(-1, 1) * 170 * (1.1 - k)
        boxes.append(((x, y, floor + 20 + 165 * k), (size * r.uniform(0.9, 1.6), size * r.uniform(0.7, 1.2), size * r.uniform(0.4, 0.8)), r.uniform(0, 180), r.uniform(-30, 30), r.uniform(-30, 30)))
    a, b = BAY_X                            # rods that still hold on to the wall and to the ceiling of the station
    for i in range(12):
        x, way = ((a, 1), (b, -1))[i % 2]
        z, out = low + 40 + 58 * i, r.uniform(60, 150)
        rod([(x - way * 10, ST_FAR + 20, z), (x + way * out * 0.6, ST_FAR + 20 + r.uniform(-8, 14), z + r.uniform(-6, 4)), (x + way * out, ST_FAR + 24 + r.uniform(-20, 40), z - r.uniform(16, 90))])
    for i in range(9):
        x, long = a + (b - a) * (i + 0.6) / 9.4, r.uniform(60, 170)
        rod([(x, ST_FAR + 20, ST_TOP), (x + r.uniform(-8, 8), ST_FAR + 22, ST_TOP - 70 - long * 0.4), (x + r.uniform(-50, 50), ST_FAR + 20 + r.uniform(-20, 50), ST_TOP - 84 - long)])
    return boxes, rods


def side_hall(s, low):
    """The far wall of the station. One field of it has fallen in: behind it lies an older, higher hall, its floor deeper, its columns broken, open to a second one farther away.
    Only to look at. Nothing comes closer to the train than 470 cm."""
    r = random.Random(91)
    a, b = BAY_X
    y0, y1, deep, floor, top = ST_FAR, ST_FAR + 40, 2500, low - 160, 1050
    s.span(ST_X0, a, y0, y1, low - 40, ST_TOP).span(b, ST_X1, y0, y1, low - 40, ST_TOP)
    for i in range(9):                      # what is left at the edges
        z = low + 10 + 92 * i
        for x, way in ((a, 1), (b, -1)):
            s.span(x - way * 4, x + way * r.uniform(12, 120 if i < 2 or i > 6 else 60), y0 + r.uniform(1, 5), y1 - r.uniform(1, 5), z, z + r.uniform(60, 90))
    for i in range(6):
        x = a + (b - a) * i / 6
        s.span(x + 3, x + (b - a) / 6 - 3, y0 + r.uniform(2, 6), y1 - r.uniform(2, 6), low - 38, low + r.uniform(10, 85))
        s.span(x + 3, x + (b - a) / 6 - 3, y0 + r.uniform(2, 6), y1 - r.uniform(2, 6), ST_TOP - r.uniform(10, 90), ST_TOP - 1)
    # The hall, 34 m along the track and 18 m deep, and the opening to the next one
    x0, x1 = a - 1250, b + 1350
    s.span(x0, x1, y1 - 1, deep + 900, floor - 60, floor)
    hx, hy, half = BEAM                     # its ceiling around the hole, and the shaft above that
    s.span(x0, hx - half, y1 - 1, deep + 900, top, top + 60).span(hx + half, x1, y1 - 1, deep + 900, top, top + 60)
    s.span(hx - half - 1, hx + half + 1, y1 - 1, hy - half, top + 0.5, top + 60).span(hx - half - 1, hx + half + 1, hy + half, deep + 900, top + 0.5, top + 60)
    for way in (-1, 1):
        s.span(hx + way * half, hx + way * (half + 50), hy - half - 50, hy + half + 50, top + 59, top + 960).span(hx - half - 1, hx + half + 1, hy + way * half, hy + way * (half + 49), top + 59, top + 959)
        for i in range(5):                  # its edge is broken too
            u, w = hx - half + half * 0.4 * (i + 0.5), half * 0.4
            s.span(u - w / 2 + 2, u + w / 2 - 2, hy + way * (half - r.uniform(8, 46)), hy + way * (half + 4), top + r.uniform(1, 6), top + r.uniform(24, 52))
    s.span(hx - half - 50, hx + half + 50, hy - half - 50, hy + half + 50, top + 958, top + 1010)
    for x, y in ((hx - 700, 2100), (hx + 420, 1700), (hx - 1500, 1750)):                     # beams of the ceiling that hang by one end
        s.box(x, y, top - 210, 46, 640, 40, yaw=r.uniform(-20, 20), roll=r.choice((-1, 1)) * r.uniform(28, 38), size=46)
    
    s.span(x0 - 60, x0, y0 + 1, deep + 900, floor - 60, top + 60).span(x1, x1 + 60, y0 + 1, deep + 900, floor - 60, top + 60)
    s.span(x0, x1, y0 + 1, y1 - 1, ST_TOP + 61, top + 1)
    s.span(x0, a + 60, deep, deep + 70, floor, top).span(b + 240, x1, deep, deep + 70, floor, top).span(a + 59, b + 241, deep + 1, deep + 69, 560, top)
    s.span(x0, x1, deep + 860, deep + 920, floor, top)
    for i, x in enumerate(range(round(x0) + 420, round(x1) - 200, 760)):
        for y, broken in ((1290, i == 2), (2010, i == 1)):
            high = r.uniform(20, 90) if broken else top + 1
            s.span(x - 62, x + 62, y - 62, y + 62, floor, high, bevel=4).span(x - 84, x + 84, y - 84, y + 84, floor - 1, floor + 60, bevel=4)
            if broken:                      # broken off below its head and above its foot
                for i in range(8):
                    u, v, w = (i % 3 - 1) * 40, (i // 3 - 1) * 40, r.uniform(15, 20)
                    s.span(x + u - w, x + u + w, y + v - w, y + v + w, high - 2, high + r.uniform(6, 70)).span(x + u - w, x + u + w, y + v - w, y + v + w, top - r.uniform(60, 190), top - 40)
                s.span(x - 60, x + 60, y - 60, y + 60, top - 60, top + 1)
            else:
                spread(s, x, y, top - 330, top + 1, 60, 250, 250)
        s.span(x - 40, x + 40, y1, deep, top - 110, top + 1)
    for at, size, yaw, pitch, roll in fallen(low)[0]:
        s.box(*at, *size, yaw=yaw, pitch=pitch, roll=roll, size=min(size) + 10)


def station():
    s, c = Boxes(), Boxes()
    x0, x1, low = ST_X0, ST_X1, kit.TUNNEL_LOW
    e0, e1, tall = ENTRY
    s.span(x0, x1, BACK, EDGE, -60, 0).span(x0, x1, BACK, EDGE - 34, low - 40, -59)
    s.span(x0, x1, EDGE - 20, ST_FAR + 40, low - 40, low).beam(x0 + 160, x1)
    s.span(x0 - 40, x0, BACK - 40, ST_FAR + 40, low - 40, ST_TOP + 60)
    kit.wall_x(s, x1, x1 + 40, BACK - 40, ST_FAR + 40, low - 40, ST_TOP + 60, kit.HOLE)
    s.portal(x1 - 40, x1 + 55)
    s.span(x0, x1, BACK - 40, ST_FAR + 40, ST_TOP, ST_TOP + 60)
    # Back wall with the way in
    s.span(x0, e0, BACK - 40, BACK, low - 40, ST_TOP).span(e1, x1, BACK - 40, BACK, low - 40, ST_TOP).span(e0 - 1, e1 + 1, BACK - 39, BACK - 1, tall, ST_TOP)
    s.span(e0 - 1, e1 + 1, BACK - 39.5, BACK + 1, -60, 0)
    s.frame('y', BACK, e0, e1, 0, tall, 18, 22)
    side_hall(s, low)
    # The columns: a row on the platform, half ones in both walls, arches from one to the next
    for x in COLUMNS:
        s.span(x - 34, x + 34, -520, -452, 0, 330, bevel=4).span(x - 44, x + 44, -530, -442, -1, 34, bevel=4)
        spread(s, x, -486, 326, ST_TOP + 1, 30, 330, 240)
        s.span(x - 40, x + 40, ST_FAR - 46, ST_FAR + 1, low, 330, bevel=4)
        spread(s, x, ST_FAR + 60, 326, ST_TOP + 1, 78, 330, 330)
        if not e0 - 60 < x < e1 + 60:
            s.span(x - 40, x + 40, BACK - 1, BACK + 30, -1, ST_TOP + 1, bevel=4)
        s.span(x - 26, x + 26, BACK, ST_FAR, ST_TOP - 22, ST_TOP + 1)
    for x in LAMPS:                 # niches between them, with a bench under each lamp
        if x < -200:
            s.span(x - 150, x + 150, BACK - 1, BACK + 46, 38, 46, bevel=2).span(x - 120, x - 98, BACK - 1, BACK + 36, 0, 39).span(x + 98, x + 120, BACK - 1, BACK + 36, 0, 39)
            c.span(x - 150, x + 150, BACK, BACK + 46, 0, 46)
        for z in (-90, 60, 200) if x != LAMPS[BAY] else ():
            s.span(x - 300, x + 300, ST_FAR - 10, ST_FAR + 1, z, z + 118)
    # End of the line
    s.span(x0 - 1, x0 + 120, -170, 170, low, 40).span(x0 + 119, x0 + 150, -90, 90, -60, 26, bevel=3)

    c.span(x0 - 40, x1 + 40, BACK - 40, -166, low - 40, 0)
    c.span(x0, e0, BACK - 40, BACK, 0, ST_TOP).span(e1, x1, BACK - 40, BACK, 0, ST_TOP).span(e0, e1, BACK - 40, BACK, tall, ST_TOP)
    c.span(x0 - 40, x0, BACK - 40, 0, 0, ST_TOP).span(x1, x1 + 40, BACK - 40, -166, 0, ST_TOP).span(x0, x1, BACK - 40, 0, ST_TOP, ST_TOP + 60)
    for x in COLUMNS:
        c.span(x - 40, x + 40, -526, -446, 0, 420)
    return s, c


def station_metal():
    s, c = kit.lip(Boxes()), Boxes()
    y = kit.RAIL_Y
    s.rail(-kit.GAP, y, ST_X0 + 4, y).rail(kit.GAP, y, ST_X1 - 4, y)
    kit.rail_collision(c, (ST_X0, y, -kit.GAP, y), (kit.GAP, y, ST_X1, y))
    s.wall_pipe(ENTRY[1] + 90, ST_X1 - 60, BACK + 44, 372, 11, BACK).wall_pipe(ENTRY[1] + 130, ST_X1 - 130, BACK + 38, 408, 6, BACK)
    a = kit.GAP + 8                 # a frame around the opening to the train. Its lamp always burns: that is the way on
    for side in (-1, 1):
        s.span(side * a - 5, side * a + 5, y - 5, y + 5, 0, 286, bevel=1)
        c.span(side * a - 5, side * a + 5, y - 5, y + 5, 0, 286)
    s.span(-a - 16, a + 16, y - 7, y + 7, 280, 292, bevel=1).span(-74, 74, y - 9, y + 9, 268, 281, bevel=1)
    for points in fallen(kit.TUNNEL_LOW)[1]:
        s.path(kit.rounded(points, 16, 2), 1.7, 5)
    for x in LAMPS:                 # frames of the niches. The first one ends beside the way in
        a, b = max(x - 330, ENTRY[1] + 34), x + 330
        s.span(a, b, BACK - 1, BACK + 9, 150, 172, bevel=1).span(a, a + 24, BACK - 1, BACK + 8.5, 0, 151, bevel=1).span(b - 24, b, BACK - 1, BACK + 8.5, 0, 151, bevel=1)
    for x in LAMPS:                 # housings of the lamps, on both walls
        s.span(x - 88, x + 88, BACK - 1, BACK + 7, LAMP_Z - 20, LAMP_Z + 20, bevel=1.5)
        if x != LAMPS[BAY]:
            s.span(x - 88, x + 88, ST_FAR - 7, ST_FAR + 1, LAMP_Z - 20, LAMP_Z + 20, bevel=1.5)
        s.tube(x, BACK + 4, LAMP_Z + 52, 2, 66, 8)
    return s, c


# --- What passes the windows ----------------------------------------------------------------------------------

def chasm():
    """The two walls with the tunnel mouths. They are masses like all others out there: 260 m to each side they end, and behind them it goes on."""
    r = random.Random(57)
    side, low, high = 24000, -52000, 52000
    s = Painted().brush(0.44)
    kit.wall_x(s, -1600, 0, -side, side, low, high, kit.HOLE)
    kit.wall_x(s, CHASM, CHASM + 1500, -side, side, low, high, kit.HOLE)
    s.brush(0.46).portal(-430, 70).portal(CHASM - 70, CHASM + 430)
    for front, out in ((0, 1), (CHASM, -1)):
        # Around the mouth: steps, finer the closer they are
        for i, (half, top, bottom, deep) in enumerate(((620, 640, -640, 420), (980, 1050, -1200, 760), (1500, 1650, -2100, 1240))):
            s.brush((0.62, 0.52, 0.42)[i])
            for way in (-1, 1):
                s.span(front - 40 * out, front + out * deep, way * half, way * (half + 330 + 60 * i), bottom, top + 330)
            s.span(front - 41 * out, front + out * (deep - 6), -half - 1, half + 1, top, top + 326)
        for _ in range(130):
            wide, tall = r.uniform(900, 5200), r.uniform(700, 7800)
            y, z = r.choice((-1, 1)) * r.uniform(1900 + wide / 2, side + 900), r.uniform(-20000, 20000)
            if r.random() < 0.25:
                y, z = r.uniform(-1500, 1500), r.choice((r.uniform(2600 + tall / 2, 20000), -r.uniform(3000 + tall / 2, 20000)))
            s.brush(r.uniform(0.26, 0.60)).span(front - 30 * out, front + out * r.uniform(150, 1500), y - wide / 2, y + wide / 2, z - tall / 2, z + tall / 2)
        for _ in range(16):                                                                 # pipes that go down into nothing
            y = r.choice((-1, 1)) * r.uniform(2300, 15000)
            s.brush(r.uniform(0.3, 0.5)).tube(front + out * r.uniform(200, 900), y, r.uniform(-14000, -5000), r.uniform(90, 260), r.uniform(18000, 40000), 8)
        for way in (-1, 1):                                                                 # torn ends, no two at the same place
            z = low
            while z < high:
                tall, deep = r.uniform(3500, 12000), r.uniform(3000, 9000)
                y = way * (side + r.uniform(-1500, 3800))
                s.brush(r.uniform(0.34, 0.48)).span(front - out * (deep + 1600), front - out * r.uniform(-900, 500), way * (side - 5000), y, z - 300, z + tall)
                z += tall
    return s


# --- The space around the bridge -------------------------------------------------------------------------

def hoses(seed):
    """Six hoses, 1000 m along +X. They leave together, sag by 90 to 200 m at different places and arrive together. Round and smooth, because the train passes close to them. With clamps"""
    r, s = random.Random(seed), far_shapes.Far(facades=False)
    lines = []
    for i in range(6):
        y0, z0, sag, radius = (i - 2.5) * 1300 + r.uniform(-300, 300), r.uniform(-900, 900), r.uniform(9000, 20000), r.choice((300, 430, 600, 760))
        lean, drift = r.uniform(0.85, 1.2), r.uniform(-2600, 2600)
        points = [(100000 * t, y0 + drift * math.sin(math.pi * t), z0 - 4 * sag * t ** lean * (1 - t ** lean)) for t in (k / 60 for k in range(61))]
        s.path(points, radius, 14, size=1000)
        lines.append((points, radius))
        for k in range(3 + i % 2, 60, 6):
            a, b = points[k], points[k + 1]
            s.path([a, tuple(p + 0.22 * (q - p) for p, q in zip(a, b))], 1.28 * radius, 14, size=1000)
    for (a, _), (b, _) in ((lines[0], lines[1]), (lines[2], lines[3]), (lines[4], lines[5])):
        s.struts([(a[k], b[k]) for k in (8, 15, 30, 45, 52)], 380)
    return s


class Space(Grown):
    """Far things in meters, seen from the beginning of the bridge."""

    HOUSE, PANE = 0.5, 0.7                  # as the glow of a part: M_Line_Space gives it rows of windows, or makes it a large one with a weak light behind it

    def __init__(self, seed):
        super().__init__()
        self.r = random.Random(seed)

    def put(self, kind, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1)):
        """One shape of far_shapes.py, or hoses(). Each gets its own seed, so there are never two of the same."""
        if kind in ('brick', 'climber', 'arm'):
            return self.join(getattr(far_shapes, kind)(), x, y, z, yaw, pitch, scale)
        return self.join((hoses if kind == 'hoses' else getattr(far_shapes, kind))(self.r.randrange(10 ** 6)), x, y, z, yaw, pitch, scale)

    def join(self, shape, x, y, z, yaw=0.0, pitch=0.0, scale=(1, 1, 1), roll=0.0):
        """All parts of a shape of far_shapes.py or far_gothic.py, turned and scaled to where they belong, in the current shade: one mesh for each side of the bridge is one draw, and all of it
        moves past the train as one. Without what would be smaller than 1.5 pixels, even when the train is right beside it."""
        shade, look = self.marks[-1][1], far_shapes.STONE
        t = unreal.Transform(location=[100 * x, 100 * y, 100 * z], rotation=unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), scale=list(scale))
        least = max(shape.least, 0.19 * max(abs(y) - 60, 120) / min(scale))
        for i, (size, build) in enumerate(shape.parts):
            look = shape.since.get(i, look)
            if i and size < least:
                continue
            paints = {far_shapes.HOUSE: (shade, self.HOUSE), far_shapes.GLASS: (0.0, self.PANE), far_shapes.GLASS_COLD: (1.0, self.PANE), far_shapes.LIGHT: Painted.COLD_SPOT, far_shapes.LEAD: (0.7 * shade, 0.0)}
            self.brush(*paints.get(look, (shade, 0.0)))

            def placed(m, error, build=build):
                part = unreal.new_object(unreal.DynamicMesh)
                build(part, 0.0)
                unreal.GeometryScript_MeshEdits.append_mesh(m, part, t)

            self.parts.append((1000.0, placed))
        return self.brush(shade)

    def cell(self, x, y, z, sx, sy, sz, seed):
        """A block that somebody has set into a wall, seen from 100 m: slabs above and below, posts at its corners, openings with rooms behind them, a duct. Sizes in meters, middle of the block"""
        r, shade = random.Random(f'cell {seed}'), self.r.uniform(0.36, 0.46)
        a, b, c = sx / 2, sy / 2, sz / 2
        thick, back = 0.07 * sz, 1.6
        self.brush(shade * 0.92).solid_box(x, y, z, sx - 2 * back, sy - 2 * back, sz - thick)
        self.brush(shade * 1.12).solid_box(x, y, z + c - thick / 2, sx, sy, thick).solid_box(x, y, z - c + thick / 2, sx - 0.5, sy - 0.5, thick)
        for i in (-1, 1):
            for k in (-1, 1):
                self.solid_box(x + i * (a - 1.4), y + k * (b - 1.4), z, 2.8, 2.8, sz - thick)
        for out, wide, axis in ((-a, sy, 0), (a, sy, 0), (-b, sx, 1), (b, sx, 1)):
            way = 1 if out > 0 else -1

            def side(u, up, d, w, h, deep):          # along the side, height, how far out of the inner wall
                q = out - way * (back - d)
                return self.solid_box(x + q, y + u, z + up, deep, w, h) if axis == 0 else self.solid_box(x + u, y + q, z + up, w, deep, h)
            n = max(2, round(wide / 9.5))
            for i in range(1, n):
                self.brush(shade * 1.05)
                side(-wide / 2 + wide * i / n, 0, 0.5, 1.1, sz - thick, 1.4)
            for i in range(n):
                u, kind = -wide / 2 + wide * (i + 0.5) / n, r.random()
                if kind < 0.55:                       # a dark opening with a sill and a lintel, some with somebody at home
                    w, h = 0.62 * wide / n, sz * r.uniform(0.30, 0.52)
                    up = r.uniform(-0.12, 0.10) * sz
                    self.brush(0.16)
                    side(u, up, 0.02, w, h, 0.5)
                    self.brush(shade * 1.2)
                    side(u, up - h / 2 - 0.3, 0.5, w + 1.0, 0.6, 1.5)
                    side(u, up + h / 2 + 0.3, 0.3, w + 0.6, 0.6, 1.0)
                    if r.random() < 0.06:
                        self.brush(*Painted.COLD_SPOT)
                        side(u + r.uniform(-0.2, 0.2) * w, up + 0.1 * h, 0.4, 0.42 * w, 0.40 * h, 0.4)
                elif kind < 0.75:                     # ribs, or a box on the wall
                    self.brush(shade * 0.9)
                    for j in (-0.3, 0.0, 0.3):
                        side(u + j * wide / n, 0, 0.3, 0.7, 0.8 * sz, 1.0)
                elif kind < 0.88:
                    self.brush(shade * 0.8)
                    side(u, r.uniform(-0.2, 0.2) * sz, 0.9, 0.5 * wide / n, 0.34 * sz, 2.0)
        self.brush(shade * 0.8)                       # a duct down one side
        u, k = r.uniform(-0.35, 0.35) * sx, r.choice((-1, 1))
        self.tube(100 * (x + u), 100 * (y + k * (b - 0.4)), 100 * z, 75, 100 * (sz + 0.6), 10, size=1000)
        return self.brush(shade)

    def tower(self, x, y, z0, z1, s, kinds=('trunk_split', 'trunk_bundle', 'trunk_grown'), masses=2):
        """Segments on top of each other from z0 to z1, never quite in line, with masses that grew on it. `s` 1 is about 240 m wide."""
        r = self.r
        n = max(1, round((z1 - z0) / (440 * s ** 0.6)))
        parts, z = [r.uniform(0.85, 1.15) for _ in range(n)], z0
        for part in parts:
            tall, wide = (z1 - z0) * part / sum(parts), s * r.uniform(0.86, 1.12)
            self.brush(r.uniform(0.36, 0.48)).put(r.choice(kinds), x + 9 * s * r.uniform(-1, 1), y + 9 * s * r.uniform(-1, 1), z, 90 * r.randrange(4) + r.uniform(-6, 6), scale=(wide, wide, tall / 400))
            z += tall
        for i in range(masses):
            a, m = r.uniform(0, math.tau), s * r.uniform(0.5, 0.9)
            self.brush(r.uniform(0.36, 0.48)).put('mass', x + 90 * s * math.cos(a), y + 90 * s * math.sin(a), max(z0, -260) + (z1 - max(z0, -260)) * (i + r.random()) / masses, r.uniform(0, 360), scale=(m, m, m * r.uniform(0.7, 1.3)))
        return self

    def between(self, kind, a, b, wide, high=None):
        """A bridge or hoses from one point to another."""
        d = [q - p for p, q in zip(a, b)]
        return self.put(kind, *a, math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), (math.dist(a, b) / 1000, wide, high or wide))

    def layer(self, x0, x1, y0, y1, z, hole=None, size=500, high=0.45):
        """The underside of a layer: large pieces, smaller ones around its `hole` (middle x, y and both radii)."""
        r = self.r

        def cell(x, y, a):
            hits = [hole and ((x + a * i / 3 - hole[0]) / hole[2]) ** 2 + ((y + a * k / 3 - hole[1]) / hole[3]) ** 2 < 1 for i in range(4) for k in range(4)]
            if all(hits):
                return
            if any(hits) and a > 200:
                for i, k in ((0, 0), (0, 1), (1, 0), (1, 1)):
                    cell(x + i * a / 2, y + k * a / 2, a / 2)
                return
            if sum(map(bool, hits)) > 8:
                return
            s, loose = a / 1000 * r.uniform(1.0, 1.06), 0.06 * a if any(hits) else 0.0
            self.brush(r.uniform(0.34, 0.46)).put('ceiling', x + a / 2 + r.uniform(-loose, loose), y + a / 2 + r.uniform(-loose, loose), z + r.uniform(-14, 14) * (2 if loose else 1), 90 * r.randrange(4) + r.uniform(-4, 4), scale=(s, s, high * r.uniform(0.85, 1.15)))

        for i in range(round((x1 - x0) / size)):
            for k in range(round((y1 - y0) / size)):
                cell(x0 + i * size, y0 + k * size, size)
        return self

    def pierced(self, x0, x1, y, z0, z1, deep, share=0.55):
        """A wall that was never closed: fields of all sizes, and light comes through where one is missing."""
        r, x = self.r, x0
        while x < x1:
            wide, z = r.uniform(48, 105), z0
            while z < z1:
                tall = r.uniform(38, 92)
                if r.random() < share:
                    d = deep * r.uniform(0.35, 1.0)
                    self.brush(r.uniform(0.36, 0.48)).solid_box(x + wide / 2, y + r.uniform(-8, 8), z + tall / 2, wide + r.uniform(-4, 9), d, tall + r.uniform(-4, 9))
                z += tall
            self.brush(0.42).solid_box(x, y, (z0 + z1) / 2, r.uniform(9, 17), deep * 0.8, z1 - z0)
            x += wide
        z = z0
        while z < z1:
            z += r.uniform(60, 130)
            a = r.uniform(x0, x0 + 0.3 * (x1 - x0))
            self.brush(0.42).solid_box((a + x1) / 2, y - r.uniform(0, 12), z, x1 - a, deep * r.uniform(0.7, 1.1), r.uniform(7, 14))
        return self

    def solid_box(self, x, y, z, sx, sy, sz, yaw=0.0, pitch=0.0, roll=0.0):
        return self.box(100 * x, 100 * y, 100 * z, 100 * sx, 100 * sy, 100 * sz, yaw=yaw, pitch=pitch, roll=roll, size=1000)

    def light(self, x, y, z, wide, tall, warm=False, near=False):
        """A lamp that can be seen from the bridge, at least three pixels large there, or it would glitter. Sizes in meters.
        The material fades lamps in two ways: the ones for the distance are bright from 600 m on, `near` is for all that are closer."""
        look = (Painted.WARM_SPOT if warm else Painted.COLD_SPOT) if near else (Painted.WARM_LIGHT if warm else Painted.COLD_LIGHT)
        return self.brush(*look).solid_box(x, y, z, wide, 1.0, tall)


ABYSS = -640                                # nothing deeper can be seen through the mist, meters
FRAME = (300, 410, -72)                     # the skeleton that blocks are set into: middle and foot
CRANE = (800, 610, 34)                      # top of a tower that is not finished, a crane turns on it
RISER = (-60, 640)                          # a tower with a machine on its side
WELL = (270, -295)                          # where a load goes down on the dark side


def space_light():
    """The side with light. It comes from behind the farthest towers and through a hole in the layer above."""
    s = Space(4101)
    hole = (560, 1080, 560, 560)
    s.layer(-1500, 2500, 150, 2650, 265, hole)
    s.layer(-500, 1500, 1500, 2500, 640, high=0.5)
    # Close: they pass quickly
    s.tower(-330, 330, ABYSS, 290, 0.42, masses=3).tower(1160, 420, ABYSS, 290, 0.45, masses=3)
    # What is being built
    x, y, z = FRAME
    s.tower(x, y, ABYSS, z + 4, 0.44, ('trunk_grown',), masses=2).brush(0.42).put('frame', x, y, z, 11, scale=(0.56, 0.56, 0.56))
    x, y, z = CRANE
    s.tower(x, y, ABYSS, z, 0.40, ('trunk_split', 'trunk_grown'), masses=2)
    s.tower(*RISER, ABYSS, 290, 0.42, ('trunk_split',), masses=0)
    # In the middle
    s.tower(420, 960, ABYSS, 290, 0.55, ('trunk_bundle', 'trunk_split'), masses=3).tower(1330, 900, ABYSS, 290, 0.6, masses=3).tower(-560, 980, ABYSS, 290, 0.55, masses=3)
    s.brush(0.42).between('far_bridge', (-60, 640, 62), (420, 960, 78), 0.42).between('far_bridge', (420, 960, -58), (1330, 900, -40), 0.5).between('far_bridge', (1160, 420, 96), (945, 745, 88), 0.36)
    s.brush(0.40).between('hoses', (420, 960, 215), (1330, 900, 205), 0.45, 0.6)
    s.brush(0.42).put('hanging', 130, 1060, 262, 40, scale=(0.4, 0.4, 0.34)).put('hanging', 960, 1230, 262, 200, scale=(0.55, 0.55, 0.44)).put('hanging', -300, 800, 262, 80, scale=(0.35, 0.35, 0.3))
    # What was there before the works: a keep on a tower of its own, spires behind it, and one that hangs from the layer with its tips down
    s.tower(690, 1290, ABYSS, -96, 0.5, ('trunk_split', 'trunk_grown'), masses=2).brush(0.42).join(far_gothic.keep(11), 690, 1290, -98, 24, scale=(1.35, 1.35, 1.5))
    s.tower(170, 1330, ABYSS, -150, 0.5, ('trunk_grown', 'trunk_split'), masses=2).brush(0.42).join(far_gothic.spires(21), 170, 1330, -152, -15, scale=(1.3, 1.3, 1.4))
    s.brush(0.40).join(far_gothic.keep(12), 215, 720, 266, 40, scale=(0.85, 0.85, 1.05), roll=180)
    # Far: a wall that light falls through, and always one more behind it
    s.pierced(60, 1180, 1640, -420, 285, 70)
    for x, y, wide in ((-250, 1500, 0.8), (1650, 1550, 0.85), (-1050, 1600, 0.9), (330, 2120, 1.0), (980, 2300, 1.1), (1900, 2250, 1.0), (-650, 2300, 1.1)):
        s.tower(x, y, ABYSS, 660 if 0 < x < 1500 else 300, wide, masses=2)
    s.brush(0.42).between('far_bridge', (-250, 1500, 90), (330, 2120, 120), 0.8).between('far_bridge', (980, 2300, -30), (1900, 2250, 20), 0.9)
    # Few lamps, all of them small: somebody could stand there
    for x, y, z, warm in ((377, 893, 24, True), (377, 893, 66, False), (464, 893, -20, False), (1262, 828, 40, False), (1262, 828, 74, False), (1290, 828, 12, True), (-622, 912, 30, False), (330, 1000, 86, False), (640, 940, -44, False), (1010, 916, -34, False)):
        s.light(x, y, z, 7, 3.6, warm)
    return s


def space_dark():
    """The other side: two black masses, and between them it goes down, deeper than one can see. Behind it only a strip of pale mist."""
    s = Space(4102)
    s.layer(-1000, 2000, -1650, -150, 215)
    s.tower(-170, -330, ABYSS, 240, 0.95, ('trunk_grown', 'trunk_split'), masses=5).tower(880, -400, ABYSS, 240, 1.0, ('trunk_split', 'trunk_grown'), masses=5)
    # The left one is the landmark `lamps` of country.py. One sees it again from `dawn` on, from the other side
    c, k = math.cos(math.radians(62)), math.sin(math.radians(62))
    for z in (h + 449 for h in country.LAMP_LINE):
        if ABYSS < z < 205:
            s.light(-170 + country.LAMP_OUT * c, -330 + country.LAMP_OUT * k, z, 5.5, 11.0)
    s.brush(0.30).solid_box(-170 + (country.LAMP_OUT - 4) * c, -330 + (country.LAMP_OUT - 4) * k, -210, 6, 6, 840)
    # The wall that grows, as one sees it again from the window of `fans`
    x, y, z = country.GROWING[0] - country.BRIDGE[0][0], country.GROWING[1] - country.BRIDGE[0][1], country.GROWING[2] - country.BRIDGE[0][2]
    fresh, old = country.courses()
    for u, v, up, wide, deep, high in [*fresh[:38], *old]:
        if z + up > ABYSS:
            s.cell(x + v, y + u, z + up + high / 2, deep, wide, high, (round(u), round(up)))
    for x, y, wide in ((130, -1020, 0.7), (620, -1250, 0.8), (-420, -1350, 0.9), (1350, -1500, 1.0), (330, -1900, 1.1), (900, -2100, 1.2)):
        s.tower(x, y, ABYSS, 240 if y > -1600 else 500, wide, masses=2)
    s.brush(0.40).join(far_gothic.keep(14), 250, -690, 218, 15, scale=(0.9, 0.9, 1.1), roll=180)
    s.tower(400, -640, ABYSS, -118, 0.40, ('trunk_grown',), masses=2)                       # did not get as high as the others
    s.brush(0.40).between('hoses', (-70, -330, 128), (790, -390, 104), 0.42, 0.62)
    s.brush(0.42).between('far_bridge', (130, -1020, -64), (620, -1250, -52), 0.6)
    s.between('far_bridge', (-100, -330, -152), (400, -640, -176), 0.42).between('far_bridge', (400, -640, -138), (830, -420, -120), 0.42)      # far below the train
    s.put('hanging', 480, -720, 214, 25, scale=(0.5, 0.5, 0.42)).put('hanging', 60, -640, 214, 130, scale=(0.35, 0.35, 0.3))
    for x, y, z in ((300, -1075, -32), (455, -1148, -28)):
        s.light(x, y, z, 7, 4)
    for x, y, z in ((60, -410, -139), (235, -520, -148), (590, -532, -111)):               # and three on the ways down there
        s.light(x, y, z, 4.0, 2.6, near=True)
    return s


def sky():
    """Closed, far behind everything. Its material only knows directions, so its shape cannot be seen."""
    s = Boxes()
    x0, x1, y, z, thick = -250000, 330000, 275000, 150000, 1000
    for way in (-1, 1):
        s.span(x0, x1, way * y, way * (y + thick), -z, z).span(x0, x1, -y, y, way * z, way * (z + thick))
    return s.span(x0 - thick, x0, -y, y, -z, z).span(x1, x1 + thick, -y, y, -z, z)


def ropes(s, x, y, z, high, thick=1.5):
    for i in (-1, 1):
        for k in (-1, 1):
            s.brush(0.34).solid_box(i * x, k * y, z + high / 2, thick, thick, high)
    return s


def hoist():
    """A block on four ropes. Origin at the bottom of the block. They are thicker than ropes, because they are seen from 400 m."""
    s = Space(1)
    s.brush(0.42).put('brick', 0, 0, 0, scale=(0.36, 0.36, 0.32)).brush(0.38).solid_box(0, 0, 19.5, 33, 27, 3).solid_box(0, 0, 24, 9, 9, 7)
    return ropes(s, 13.6, 11.2, 20, 520).light(0, -14.2, 21.4, 5, 1.9, near=True)


def jib():
    """A crane that carries a block. Turns around its mast at the origin, which stands on a tower."""
    s = Space(2)
    s.brush(0.42).put('arm', 117.5, 0, 0, scale=(0.5, 0.5, 0.5)).brush(0.44).put('brick', 117.5, 0, 0, scale=(0.42, 0.42, 0.42))
    return s.brush(0.42).solid_box(0, 0, -6, 16, 16, 130).solid_box(0, 0, 45, 24, 24, 9).light(-19.6, 0, 74, 6, 3).light(119, -15.5, 57, 5, 2.4)


def climber():
    """Rides up and down on the side of a tower. Origin at its foot, the tower is on its +Y side."""
    s = Space(3)
    s.brush(0.42).put('climber', 0, 0, 0, scale=(0.36, 0.36, 0.36)).put('brick', -6, -26, 12, scale=(0.3, 0.3, 0.3))
    return s.solid_box(-3, -14, 27, 5, 26, 4).light(6, -11.6, 46, 6, 2.8, near=True)


def load_down():
    """A plate with what will be needed further down, on one rope that ends in four. One warm lamp on it. Origin in the middle of the plate."""
    s = Space(4)
    s.brush(0.40).solid_box(0, 0, 0, 46, 34, 3.4).solid_box(0, 0, -3, 38, 8, 4).paint(0.16, 0.62).solid_box(1, 9, 1.4, 17, 15, 1.4).paint(0.16, 0.34).solid_box(-12, 4, 7, 14, 20, 11).paint(0.16, 0.22).solid_box(8, -5, 5, 13, 12, 7.4, yaw=12).paint(0.16, 0.42).solid_box(14, 9, 8, 9, 8, 13)
    for i in (-1, 1):
        for k in (-1, 1):
            a, b = (i * 21, k * 15, 1.0), (0, 0, 46)
            s.brush(0.34).path([[100 * v for v in a], [100 * v for v in b]], 70, 6, size=1000)
    return s.solid_box(0, 0, 46, 5, 5, 5).solid_box(0, 0, 340, 1.8, 1.8, 590).light(1, 17.4, 5.5, 2.6, 2.6, True, True)


def bridge():
    """120 m: the beam, a lattice below it, one pier in the middle. Nothing beside the big windows."""
    s = Painted().brush(0.44).beam(0, kit.PIECE)
    long, low = kit.PIECE, kit.TUNNEL_LOW
    for y in (-190, 190):
        s.brush(0.40).span(0, long, y - 14, y + 14, low - 20, low + 12).span(0, long, y - 12, y + 12, low - 520, low - 490)
        for i in range(20):
            x = 600 * i
            s.brush(0.34).span(x + 290, x + 310, y - 9, y + 9, low - 492, low - 18)
            for a, b in ((x, x + 300), (x + 600, x + 300)):
                s.solid(*([(px - 9, y + d, pz), (px + 9, y + d, pz), (px + 9, y + d, pz + 16), (px - 9, y + d, pz + 16)] for px, pz, d in ((a, low - 500, -5), (b, low - 24, 5))))
    for i in range(20):
        s.brush(0.36).span(600 * i + 286, 600 * i + 314, -190, 190, low - 14, low + 6).span(600 * i + 288, 600 * i + 312, -190, 190, low - 516, low - 496)
    s.brush(0.38).span(0, long, -330, -205, low - 6, low + 6)                               # a way for whoever looks after it, on the side of the door
    for h in (52, 104):
        s.span(0, long, -328, -323, low + h, low + h + 5)
    for x in range(150, long, 300):
        s.span(x - 3, x + 3, -329, -323, low, low + 108)
    s.brush(0.40)
    for a, b in ((5700, 5860), (6140, 6300)):                                               # the pier
        s.span(a, b, -230, 230, -45000, low - 515)
    s.span(5560, 6440, -260, 260, low - 760, low - 512)
    for z in (-2300, -4700, -7900, -12000, -17500, -25000):
        s.span(5760, 6240, -150, 150, z - 170, z + 170)
    s.tube(5640, 90, -20000, 26, 38000, 6)
    s.brush(*Painted.COLD_LIGHT)                                                            # two thin lines that lead on
    for side in (-1, 1):
        s.span(0, long, side * 108, side * 114, kit.BEAM_TOP - 2, kit.BEAM_TOP + 3)
    return s


def tower():
    """The only thing with light, and the line goes through it: two shafts, about 80 and 70 m wide, tied together above and below. Neither end can be seen, both melt into the mist.
    Windows stand in quarters of a few floors with dark floors between them, most of them near the train, so it reads as something that people live in and not as a pattern.
    Those that pass close by have a frame, some a blind, and the material draws a room behind the glass (ROOM). Walkways with doors and a lift show how large it is."""
    r = random.Random(63)
    s = Grown()
    end, floor = 44900, STOREY
    rooms = 0.925                           # glow of glass with a room behind it, see ROOM

    def level(k):
        """Red of a warm lamp that is `k` times as bright as the brightest."""
        return 0.48 * (1 - k)

    for side, (x_half, y_half) in TOWER_HALF.items():
        y0 = TOWER_Y[side]
        faces, z = [], -end
        while z < end:                      # stacked parts, none as wide as the next
            top = min(z + r.randrange(6, 17) * floor, end)
            if end - top < 6 * floor:
                top = end
            hx, hy = x_half * r.uniform(0.84, 1.08), y_half * r.uniform(0.84, 1.08)
            dx, shade = r.uniform(-260, 260), r.uniform(0.26, 0.40)
            faces.append((z, top, dx, hx, hy, shade, s.green(len(s.parts))))
            s.brush(shade).span(dx - hx, dx + hx, y0 - hy, y0 + hy, z, top + 2)
            s.brush(0.44).span(dx - hx - 130, dx + hx + 130, y0 - hy - 130, y0 + hy + 130, z - 34, z + 34)
            for _ in range(r.randrange(3, 7)):                                              # what was added later
                wide, tall, deep = r.uniform(300, 1300), r.uniform(400, 2600), r.uniform(110, 760)
                u, low, front = r.uniform(-1, 1), r.uniform(z, max(z + 1, top - tall)), r.random() < 0.6
                x, y = dx + u * (hx - wide / 2), y0 + u * (hy - wide / 2)
                shade, way = r.uniform(0.24, 0.46), r.choice((-1, 1))
                if any(low < w + 420 and low + tall > w - 240 for w in WALK_Z) or front and side > 0 and abs(x - LIFT_X) < wide / 2 + 260 and -11500 < low + tall and low < 9500:
                    continue                # keeps off the walkways and the lift
                s.brush(shade)
                if front:
                    s.span(x - wide / 2, x + wide / 2, y0 - side * (hy - 20), y0 - side * (hy + deep), low, low + tall)
                else:
                    s.span(dx + way * (hx - 20), dx + way * (hx + deep), y - wide / 2, y + wide / 2, low, low + tall)
            z = top

        def wall(z0, z1):
            """The stacked part that fills this height, if it is only one."""
            return next((f for f in faces if f[0] + 40 <= z0 and z1 <= f[1] - 40), None)

        def on_wall(face, part, u0, u1, z0, z1, a, b):
            """A box on a face, from `a` to `b` in front of it. `face`: 0 towards the bridge, -1 and 1 the ends along X."""
            _, _, dx, hx, hy = part[:5]
            if face:
                s.span(dx + face * (hx + a), dx + face * (hx + b), y0 + u0, y0 + u1, z0, z1)
            else:
                s.span(dx + u0, dx + u1, y0 - side * (hy + a), y0 - side * (hy + b), z0, z1)

        taken = {-1: [], 0: [], 1: []}
        if side > 0:
            taken[0].append((LIFT_X - 420, LIFT_X + 420, -11500, 9500))

        # Somebody lives in about half of it: some quarters are dark, and between the others whole floors, on each face others, and to the left others than to the right
        own, dark = random.Random(8 + side), {}
        for face in (-1, 0, 1):
            for half in (0, 1):
                k = -end + own.uniform(0, 9) * floor
                dark[face, half] = own.uniform(-700, 900), []
                while k < end:
                    more = own.uniform(2.6, 6.0) * floor
                    dark[face, half][1].append((k, k + more))
                    k += more + own.uniform(5.0, 11.0) * floor

        def window(off, face, u, z, wide, tall, kind, k):
            """As lit() below, but nothing where a floor is dark or if it is `off`. It is made and taken away again, so that all others stay as they are."""
            n, m = len(s.parts), len(s.boxes)
            found = lit(face, u, z, wide, tall, kind, k)
            middle = dark[face, 0][0]
            if not found or not off and not any(z0 < z + tall / 2 < z1 for z0, z1 in dark[face, u + wide / 2 > middle][1]):
                return found
            del s.parts[n:], s.boxes[m:]
            s.marks = [mark for mark in s.marks if mark[0] < n] + [(n, *s.marks[-1][1:])]
            return None

        def lit(face, u, z, wide, tall, kind, k):
            """`u`: from the middle of that face. Left out where another one is, or at an edge. `k`: how bright. Returns the wall it is in."""
            part = wall(z, z + tall)
            box = (u - wide / 2 - 28, u + wide / 2 + 28, z - 28, z + tall + 28)
            if not part or abs(u) + wide / 2 > (part[4] if face else part[3]) - 60 or any(box[0] < q[1] and box[1] > q[0] and box[2] < q[3] and box[3] > q[2] for q in taken[face]):
                return None
            taken[face].append(box)
            a, b = u - wide / 2, u + wide / 2
            if kind == 'lamp':              # stairs and halls: only bright
                s.paint(level(k), 0.95)
                on_wall(face, part, a, b, z, z + tall, -5, 9)
                return part
            cold = kind == 'cold'
            # The floor of the room is a bit below the glass. Its height goes into the material, which has nothing else to know it from
            under = r.uniform(70, 110) if tall < 200 else r.uniform(20, 60)
            s.paint(0.52 + 0.48 * k if cold else level(k), rooms, ((z - under) / floor) % 1.0)
            on_wall(face, part, a, b, z, z + tall, -5, 9)
            if abs(z) > 8200 or face > 0:   # the rest is only seen from close by
                return part
            s.paint(0.05, 0.10 if cold else 0.16 + 0.34 * k)                                # the frame, lit from inside
            on_wall(face, part, a - 15, b + 15, z - 15, z + tall + 15, -8, 5)
            s.brush(0.20)
            if wide > 100:
                for i in range(1, max(2, round(wide / 95))):
                    c = a + wide * i / max(2, round(wide / 95))
                    on_wall(face, part, c - 4, c + 4, z - 1, z + tall + 1, 2, 14)
            if tall > 150:
                c = z + tall * r.choice((0.3, 0.66))
                on_wall(face, part, a - 1, b + 1, c - 4, c + 4, 2, 13)
            if r.random() < 0.34:           # half covered: a blind that somebody pulled down, a board, a cloth with light behind it
                s.paint(*r.choice(((0.03, 0.0), (0.05, 0.30 + 0.25 * k), (0.02, 0.0))))
                if r.random() < 0.7:
                    on_wall(face, part, a - 2, b + 2, z + tall * r.uniform(0.25, 0.75), z + tall + 2, 1, 17)
                else:
                    c = a + wide * r.uniform(0.35, 0.65)
                    on_wall(face, part, *((a - 2, c) if r.random() < 0.5 else (c, b + 2)), z - 2, z + tall + 2, 1, 17)
            return part

        glows = {-1: [], 0: [], 1: []}

        def glow(face, u0, u1, z0, z1, strength, fine=(10, 10)):
            """Light on the wall around a group of windows. It fades to nothing at its edge and has the dirt of the wall behind it, so one doesn't see where it ends."""
            part = wall(z0, z1)
            if not part:
                return
            half = (part[4] if face else part[3]) - 20
            u0, u1 = max(u0, -half), min(u1, half)
            if u1 - u0 < 400 or any(u0 < q[1] and u1 > q[0] and z0 < q[3] and z1 > q[2] for q in glows[face]):
                return
            glows[face].append((u0, u1, z0, z1))
            _, _, dx, hx, hy, shade, green = part

            def at(a, b):
                a, z = 1 - a if face < 0 or face == 0 and side < 0 else a, z0 + (z1 - z0) * b       # turned, so that it faces away from the wall
                u = u0 + (u1 - u0) * a
                k = min(4 * a * (1 - a), 1.0) * min(4 * b * (1 - b), 1.0)
                k = k * k * (3 - 2 * k)
                where = (dx + face * (hx + 1.5), y0 + u, z) if face else (dx + u, y0 - side * (hy + 1.5), z)
                return where, (shade ** 2.2, green, strength * k)

            s.surface(*fine, at)

        for face, u, z in ((0, 300, -1980), (0, -900, 3130), (-1, -200, 2010), (1, 300, -310)):                                  # halls: one long window
            lit(face, u, z, 1500, 90, 'lamp', 0.55)
            glow(face, u - 1300, u + 1300, z - 420, z + 480, 0.55)
        for face, u, low, count in ((0, -1650, -6200, 26), (0, 900, 1900, 30), (-1, 900, -9000, 40), (1, -700, -2600, 24)):      # stairs behind narrow glass
            for i in range(count):
                if r.random() < 0.86:
                    lit(face, u, low + 300 * i, 46, 170, 'lamp', 0.30)

        # Walkways along the front and around the corner that one sees first, with doors, lamps and a railing
        for number, w in enumerate(WALK_Z):
            part = wall(w - 60, w + 300)
            if not part:                    # a step of the tower is here: then both sides of it are used
                part = min(faces, key=lambda f: abs((f[0] + f[1]) / 2 - w))
            _, _, dx, hx, hy = part[:5]
            a, b, out = dx - hx - 250, (LIFT_X + 170 if side > 0 else dx + hx - 300), y_half * 1.08 + 170
            front = y0 - side * out
            s.brush(0.62).span(a, b, y0 - side * (y_half * 0.8), front, w - 16, w)
            s.brush(0.42).span(a, b, front + side * 12, front + side * 30, w - 44, w - 15)
            s.brush(0.50).span(a, dx - hx + 40, front - side, y0 + side * 1500, w - 17, w - 0.5)
            s.brush(0.56)
            for h in (52, 104):
                s.span(a, b, front + side * 4, front + side * 10, w + h, w + h + 7).span(a + 4, a + 10, front, y0 + side * 1500, w + h, w + h + 7)
            for x in range(round(a) + 60, round(b), 260):
                s.span(x - 4, x + 4, front + side * 3, front + side * 11, w - 1, w + 108)
            for x in range(round(a) + 300, round(b), 780):                                  # what holds it: a brace from the wall
                s.brush(0.36).solid(*([(x - 11, y0 - side * d, h), (x + 11, y0 - side * d, h), (x + 11, y0 - side * d, h + 26), (x - 11, y0 - side * d, h + 26)]
                                      for d, h in ((hy - 20, w - 330), (out - 60, w - 44))))
            for i, x in enumerate(range(round(dx - hx) + 420, round(min(b, dx + hx)) - 200, 900)):
                u = x - dx
                if u + 60 < part[3] - 60:
                    taken[0].append((u - 90, u + 90, w - 20, w + 330))
                    if i % 3 != 1:          # an open door
                        s.paint(level(0.42), rooms, (w / floor) % 1.0)
                        on_wall(0, part, u - 45, u + 45, w + 2, w + 212, -5, 9)
                        s.paint(0.05, 0.36)
                        on_wall(0, part, u - 58, u + 58, w + 0.5, w + 226, -8, 5)
                    if i % 5 == 2:          # this lamp has failed
                        continue
                    s.paint(level(0.9), 0.95)
                    on_wall(0, part, u - 24, u + 24, w + 262, w + 274, -5, 34)
                    glow(0, u - 420 - 60 * (i % 2), u + 400 + 90 * (i % 3), w - 60, w + 400, 0.42 + 0.06 * (i % 3))
        for n in range(150):                # quarters. Each was built by somebody else: windows of its own size and distance, and not every one is lit
            face, wide, tall, across, up = r.choice((0, 0, 0, -1, 1)), *r.choice(((90, 120, 235, 330), (64, 230, 205, 420), (230, 74, 430, 400), (125, 185, 350, 430), (110, 110, 260, 480), (150, 260, 390, 860), (300, 200, 470, 430), (180, 220, 300, 430)))
            u, z = r.uniform(-3900, 3500), r.gauss(300, 3600) if n < 90 else r.uniform(-end, end)
            fill, kind = r.uniform(0.35, 0.85), 'cold' if r.random() < 0.07 else 'room'
            columns, rows, bright, kept = r.randrange(2, 8), r.randrange(2, 8), 0, []
            off = own.random() < 0.36
            sag = r.uniform(-0.05, 0.05)    # none of them stands quite level with the next
            for a in range(columns):
                for b in range(rows):
                    if r.random() < fill:
                        k = r.choice((0.80, 0.80, 0.80, 0.42, 0.42, 0.42, 0.17))
                        if window(off, face, u + across * a, z + up * b + sag * across * a, wide, tall, kind, k):
                            bright += k
                            kept.append((b, u + across * a))
            if bright > 1.2 and kind == 'room' and abs(z) < 12000:             # every row for itself: around a whole group with gaps it was a round spot without a lamp
                far = min(230, (up - tall) / 2)
                for b in range(rows):
                    row = [at for storey, at in kept if storey == b]
                    if len(row) > 1:
                        glow(face, min(row) - 260, max(row) + 260, z + up * b - far, z + up * b + tall + far, min(0.20 + 0.03 * len(row), 0.34), (8, 4))
        for n in range(200):                # and single ones, up and down as far as one can see
            window(own.random() < 0.7, r.choice((0, 0, -1, 1)), r.uniform(-3800, 3800), r.uniform(-end, end), r.choice((70, 110, 190)), r.choice((90, 150, 210)), 'room', r.choice((0.80, 0.42, 0.17)))

        if side > 0:                        # two rails for the lift, held by the wall
            y = y0 - LIFT_OUT
            for way in (-1, 1):
                s.brush(0.46).span(LIFT_X + way * 104, LIFT_X + way * 122, y - 9, y + 9, -11300, 9300)
            for z in range(-11200, 9300, 560):
                s.brush(0.40).span(LIFT_X - 121, LIFT_X + 121, y - 5, y + 5, z - 7, z + 7)
                if z % 1120 == 0:
                    part = wall(z - 41, z + 41)
                    if part:
                        for way in (-1, 1):
                            s.brush(0.34).span(LIFT_X + way * 106, LIFT_X + way * 120, y + 8, y0 - part[4] + 10, z - 10, z + 10)
            for w in WALK_Z:                # and a landing at each walkway
                s.brush(0.50).span(LIFT_X - 96, LIFT_X + 96, y + 14, y0 - y_half * 1.08 - 160, w - 15, w - 1)
            s.brush(0.42).span(LIFT_X - 190, LIFT_X + 190, y - 60, y0 - y_half * 0.8, 9290, 9520).span(LIFT_X - 170, LIFT_X + 170, y - 40, y0 - y_half * 0.8, -11500, -11290)

    # The gate with fire behind it. It stands beside the shaft on the side one comes from, its light is the warm glow in the mist
    x, y, z = FORGE
    wide, tall, deep = 820, 620, 1500
    s.brush(0.30).span(x - 1700, x - wide, y, y + 3600, -45000, z + 2300).span(x + wide, x + 2500, y, y + 3600, -45000, z + 2300)
    s.brush(0.32).span(x - wide - 1, x + wide + 1, y + 2, y + 3599, z + tall, z + 2299).span(x - wide - 1, x + wide + 1, y - 420, y + 3599, -45000, z)
    s.brush(0.40).span(x - 1760, x + 2520, y - 60, y + 3650, z + 2290, z + 2370).span(x - wide - 90, x - wide + 4, y - 50, y + 60, z - 1, z + tall + 80).span(x + wide - 4, x + wide + 90, y - 50, y + 60, z - 1, z + tall + 80)
    s.span(x - wide - 88, x + wide + 88, y - 49, y + 59, z + tall - 3, z + tall + 79)
    for a, b, h, tone in ((-900, 500, 1500, 0.36), (700, 1500, 900, 0.28), (1700, 2300, 2700, 0.33)):                              # stacks on its roof
        s.brush(tone).span(x + a, x + b, y + 700, y + 2100, z + 2360, z + 2360 + h)
    s.paint(level(0.50), 0.95).span(x - wide, x + wide, y + deep, y + deep + 40, z, z + tall)                                     # the fire: brightest low in the middle
    s.paint(level(1.0), 0.95).span(x - 560, x + 480, y + deep - 60, y + deep + 2, z + 40, z + 210)
    s.paint(level(0.75), 0.95).span(x - 330, x + 700, y + deep - 30, y + deep + 3, z + 200, z + 330)
    for way in (-1, 1):                                                                                                            # its light on the walls and on the floor inside, fading towards the front
        s.surface(1, 8, lambda a, b, way=way: ((x + way * (wide - 2), y + deep * (b if way < 0 else b), z + tall * (a if way > 0 else 1 - a)), (0.03, 0.2, 0.25 + 0.6 * b)))
    s.surface(1, 8, lambda a, b: ((x - wide + 2 * wide * a, y - 400 + (deep + 400) * b, z + 2), (0.03, 0.2, 0.85 * b)))
    s.brush(0.16)
    for a, w in ((-620, 26), (-240, 20), (310, 34), (640, 22)):                                                                    # what stands in front of it
        s.span(x + a - w, x + a + w, y + 260, y + 300, z - 1, z + tall + 1)
    s.span(x - wide, x + wide, y + 270, y + 292, z + 430, z + 474).tube(x + 60, y + 640, z + 400, 7, 460, 6).lathe(x + 60, y + 640, z + 60, [(0.1, 0), (120, 10), (165, 190), (150, 196), (0.1, 180)], 12)
    # What ties both together. Keeps away from the pier of the bridge at -1300 to -700
    for x, z, wide, tall in ((900, 5300, 330, 620), (-2300, 13900, 260, 480), (1300, 24500, 420, 700), (-2250, -8200, 300, 560), (700, -17500, 380, 640)):
        y0, y1 = TOWER_Y[-1] + 1700, TOWER_Y[1] - 2000
        s.brush(0.34).span(x - wide, x + wide, y0, y1, z, z + tall)
        s.brush(0.42).span(x - wide - 40, x + wide + 40, y0, y1, z - 60, z + 2).span(x - wide - 40, x + wide + 40, y0, y1, z + tall - 2, z + tall + 50)
        for y in range(round(y0) + 1300, round(y1) - 1000, 620):
            for way in (-1, 1):
                if r.random() < 0.45:
                    s.paint(level(r.choice((0.62, 0.32))), rooms, ((z + tall * 0.45 - 90) / floor) % 1.0)
                    s.span(x + way * (wide - 5), x + way * (wide + 9), y - 90, y + 90, z + tall * 0.45, z + tall * 0.45 + 110)
    return s


def lift():
    """A cabin of 2.4 x 1.9 m. Its back is at the rails."""
    s = Grown()
    s.brush(0.46).span(-124, 124, -95, 95, -14, 0).span(-128, 128, -99, 99, 236, 252).span(-60, 60, -50, 50, 251, 290)
    for x in (-119, 119):
        for y in (-90, 90):
            s.span(x - 6, x + 6, y - 6, y + 6, -1, 237)
    s.brush(0.38).span(-120, 120, -94, 94, -1, 84)
    s.paint(0.48 * (1 - 0.8), 0.95).span(-116, 116, -90, 90, 83, 214)                       # lit from inside
    s.brush(0.24).span(-118, 118, -92, 92, 213, 237)
    for x in (-40, 40):
        s.span(x - 3, x + 3, -92, 92, 82, 214)
    s.paint(0.0, 0.95).span(-22, 22, -22, 22, -26, -13)                                     # and a lamp below it
    for x in (-113, 113):                                                                   # rollers at the rails
        s.brush(0.5).span(x - 16, x + 16, 96, 118, 20, 60).span(x - 16, x + 16, 96, 118, 180, 220)
    return s


# --- The vault ---------------------------------------------------------------------------------------------------

def dome_z(radius):
    """Height of the dome at a distance from its middle: a quarter of an ellipse from the wall to the opening."""
    t = min(max((radius - EYE) / (VAULT_R - EYE), 0.0), 1.0)
    return SPRING + (CROWN - SPRING) * math.sqrt(max(1 - t * t, 0.0))


def around(s, angle, r0, r1, wide, z0, z1, **more):
    """A box in the wall of the round room, from r0 to r1."""
    a = math.radians(angle)
    m = (r0 + r1) / 2
    return s.box(m * math.cos(a), VAULT_Y + m * math.sin(a), (z0 + z1) / 2, r1 - r0, wide, z1 - z0, yaw=angle, **more)


def is_open(angle):
    """Segments that are not there: the exit at 0 degrees and the side of the train at 90."""
    away = (angle + 180) % 360 - 180
    return 'out' if abs(away) < 4 else 'train' if abs(away - 90) < 24 else None


BROKEN = 305                                # direction of the rib of the dome that has come down, across from the stairs


def ribs_of_dome(s, c):
    """Every rib ends on something: on a pillar, on the lintel above the stairs (95), on a corbel above the exit (5). One is broken."""
    def spot(a, f, down=8.0):
        """On the rib in direction `a`. `f`: 0 at the axis, 90 at the wall. Returns the position and how steep it is there."""
        f, t = math.radians(f), math.radians(a)
        r, z = EYE + (VAULT_R - EYE) * math.sin(f), SPRING + (CROWN - SPRING) * math.cos(f)
        tilt = math.atan2(-(CROWN - SPRING) * math.sin(f), (VAULT_R - EYE) * math.cos(f))
        r, z = r + down * math.sin(tilt), z - down * math.cos(tilt)
        return (r * math.cos(t), VAULT_Y + r * math.sin(t), z), math.degrees(tilt)

    def pieces(a, f0, f1, n):
        for k in range(n):
            (p, _), (q, _) = spot(a, f0 + (f1 - f0) * k / n), spot(a, f0 + (f1 - f0) * (k + 1) / n)
            flat = math.dist(p[:2], q[:2])
            s.box(*((p[j] + q[j]) / 2 for j in range(3)), math.dist(p, q) + 5, 44, 44, yaw=a, pitch=math.degrees(math.atan2(q[2] - p[2], flat)), size=44)

    first = math.degrees(math.asin(60 / (VAULT_R - EYE)))
    for i in range(12):
        a = 5 + 30 * i
        if a == BROKEN:
            pieces(a, first, 37, 4)
            pieces(a, 71, 90, 3)
            # Both ends are torn: slabs of different length, and the iron inside of it, bent by the weight of what hung on it
            for f, way in ((37, 1), (71, -1)):
                at, tilt = spot(a, f)
                put = turned(at, a, tilt, 0)
                for u, v, w, long in ((8, -13, 10, 38), (4, 12, 8, 26), (13, 2, -12, 52), (2, -14, -13, 20)):
                    s.box(*put(way * u, v, w), long, 17, 19, yaw=a, pitch=tilt, roll=3 * v / 13, size=17)
                for v, w, long in ((-14, 14, 90), (13, 13, 60), (-12, -14, 130), (14, -12, 105), (0, 15, 45)):
                    s.path([put(0, v, w), put(way * 0.5 * long, v, w - (6 if way > 0 else 0)), put(way * 0.85 * long, v + 7, w - (0.38 if way > 0 else 0.12) * long)], 1.3, 6)
            # What fell lies at the foot of the pillar, away from the way. The longest piece leans on the wall
            for (x, y, z), yaw, pitch, roll, long in (((1622, 118, 146), 4, 50, 0, 340), ((1540, -64, 26), 74, 3, 8, 280), ((1440, 62, 21), 21, -5, -31, 170), ((1380, -30, 15), 150, 0, 40, 46), ((1470, -170, 14), 40, 6, 20, 38),
                                                      ((1330, 90, 13), 80, 0, 12, 34)):
                here = math.radians(a), (x, y)
                at = (x * math.cos(here[0]) - y * math.sin(here[0]), VAULT_Y + x * math.sin(here[0]) + y * math.cos(here[0]), VAULT_LOW + z)
                wide = 44 if long > 100 else 30
                s.box(*at, long, wide, wide, yaw=a + yaw, pitch=pitch, roll=roll, size=wide)
                c.box(*at, long, wide, wide, yaw=a + yaw, pitch=pitch, roll=roll)
                put = turned(at, a + yaw, pitch, roll)
                if long > 100:
                    for v, w, more in ((-13, 12, 55), (12, 10, 34), (-10, -11, 40)):
                        s.path([put(long / 2 - 4, v, w), put(long / 2 + 0.5 * more, v, w + 3), put(long / 2 + more, v + 9, w + 0.3 * more)], 1.3, 6)
            continue
        pieces(a, first, 90, 9)
    for a in range(5, 365, 30):                 # heads for the pillars
        if a != 95:
            around(s, a, VAULT_R - 76, VAULT_R + 6, 86, SPRING + 4, SPRING + 33, bevel=3)
    around(s, 5, VAULT_R - 60, VAULT_R + 6, 64, SPRING - 128, SPRING + 5, bevel=4)
    around(s, 5, VAULT_R - 34, VAULT_R + 6, 48, SPRING - 186, SPRING - 127, bevel=3)


def vault():
    s, c = Boxes(), Boxes()
    x, low, far, top = VAULT_X, kit.TUNNEL_LOW, VAULT_FAR, VAULT_TOP
    # Where the train stands
    s.span(-x, x, BACK, EDGE, -60, 0).span(-x, x, BACK, EDGE - 34, low - 40, -59).span(-x, x, EDGE - 20, far + 40, low - 40, low).beam(-x, x - 160)
    kit.wall_x(s, -x - 40, -x, BACK - 60, far + 40, low - 40, top + 60, kit.HOLE)
    s.portal(-x - 55, -x + 40)
    s.span(x, x + 40, BACK - 60, far + 40, low - 40, top + 60).span(x - 120, x + 1, -170, 170, low, 40).span(x - 150, x - 119, -90, 90, -60, 26, bevel=3)
    s.span(-x, x, far, far + 40, low - 40, top).span(-x, x, -650, far + 40, top, top + 60)
    for side in (-1, 1):
        s.span(side * CHORD, side * (x + 39), BACK - 60, BACK, low - 40, top + 59)
        s.span(side * CHORD, side * (x + 1), BACK - 1, -649, top + 1, top + 58)
        s.span(side * (CHORD - 46), side * (CHORD + 20), BACK - 70, BACK + 30, low, top + 57, bevel=4)      # pillars beside the stairs
    s.span(-CHORD - 1, CHORD + 1, BACK, -640, SPRING - 60, 840, bevel=4)                    # a heavy lintel, up to where the dome is there
    for at in range(-1200, 1201, 600):
        s.span(at - 34, at + 34, far - 40, far + 1, low, top + 1, bevel=3).span(at - 30, at + 30, -640, far, top - 40, top + 1, bevel=3)
        if abs(at) > CHORD:
            s.span(at - 34, at + 34, BACK - 1, BACK + 26, -1, top + 1, bevel=3)

    # The round room
    wide = 2 * VAULT_R * math.tan(math.pi / SEGMENTS)
    for i in range(SEGMENTS):
        a = 360 / SEGMENTS * i
        what = is_open(a)
        if what == 'train':
            continue
        z0 = OUT_TOP + VAULT_LOW - 20 if what == 'out' else BASIN_LOW - 40
        thick = 0.9 * (i % 2)
        around(s, a, VAULT_R - thick, VAULT_R + 60, wide + 6, z0, SPRING + 40)
        around(c, a, VAULT_R, VAULT_R + 60, wide + 8, z0, SPRING + 40)
        if not what:                                                                        # deep fields between ribs, a base, a gutter below the dome
            around(s, a, VAULT_R - 16, VAULT_R + 5, wide - 70, VAULT_LOW + 92 + thick, SPRING - 130 - thick)
            around(s, a, VAULT_R - 30, VAULT_R + 5, wide - 4, VAULT_LOW - 6, VAULT_LOW + 44 + thick, bevel=2)
            if i % 3 == 0:
                around(s, a + 180 / SEGMENTS, VAULT_R - 62, VAULT_R + 8, 66, VAULT_LOW - 4, SPRING + 30, bevel=4)
                around(c, a + 180 / SEGMENTS, VAULT_R - 62, VAULT_R + 8, 66, VAULT_LOW, SPRING)
        around(s, a, VAULT_R - 48 - thick, VAULT_R + 5, wide + 4, SPRING - 62 - thick, SPRING - 10 + thick)
    # Floor, a shallow round basin, the dome and its shaft
    s.lathe(0, VAULT_Y, 0, [(VAULT_R + 30, VAULT_LOW), (BASIN, VAULT_LOW), (BASIN - 4, BASIN_LOW), (0.1, BASIN_LOW)], 72)
    s.lathe(0, VAULT_Y, 0, [(BASIN + 74, VAULT_LOW - 1), (BASIN + 68, VAULT_LOW + 10), (BASIN + 6, VAULT_LOW + 10), (BASIN - 1, VAULT_LOW + 6), (BASIN - 6, BASIN_LOW)], 72)      # its rim
    steps = 18
    s.lathe(0, VAULT_Y, 0, [(r, dome_z(r)) for r in (EYE + (VAULT_R + 6 - EYE) * i / steps for i in range(steps + 1))], 72, smooth=True)
    s.lathe(0, VAULT_Y, 0, [(EYE, 3300), (EYE, CROWN - 1)], 48, smooth=True).span(-EYE - 20, EYE + 20, VAULT_Y - EYE - 20, VAULT_Y + EYE + 20, 3300, 3340)
    s.lathe(0, VAULT_Y, 0, [(EYE - 14, CROWN + 60), (EYE - 14, CROWN - 40), (EYE + 70, CROWN - 40), (EYE + 74, CROWN + 10)], 48)                  # ring around it
    s.lathe(0, VAULT_Y, 0, [(VAULT_R + 6, SPRING + 52), (VAULT_R - 40, SPRING + 52), (VAULT_R - 44, SPRING + 44), (VAULT_R - 44, SPRING - 6), (VAULT_R - 38, SPRING - 12), (VAULT_R + 6, SPRING - 12)], 72)      # a cornice, or the dome cuts the flat walls in a zigzag
    ribs_of_dome(s, c)
    half, run, n = STAIR                                                                    # down from the train
    for i in range(n):
        z = VAULT_LOW * (i + 1) / n
        s.span(-half, half, BACK - run * i / n + 3, BACK - run * (i + 1) / n, VAULT_LOW - 20, z, bevel=1.5)
    for side in (-1, 1):
        for i in range(5):                                                                  # cheeks beside the steps
            s.span(side * half, side * (half + 34), BACK - run * i / 5 + 2, BACK - run * (i + 1) / 5, VAULT_LOW - 20, VAULT_LOW * i / 5 + 0.5 - 0.1 * i)
    # The last room
    a, b = OUT_X
    s.span(a - 20, EXIT, -OUT_Y - 60 + VAULT_Y, OUT_Y + 60 + VAULT_Y, VAULT_LOW - 60, VAULT_LOW - 0.5)
    s.span(a - 20, EXIT - 1, -OUT_Y - 60 + VAULT_Y, OUT_Y + 60 + VAULT_Y, VAULT_LOW + OUT_TOP, VAULT_LOW + OUT_TOP + 330)
    door = 120
    for side in (-1, 1):
        s.span(a - 20, EXIT - 0.5, VAULT_Y + side * OUT_Y, VAULT_Y + side * (OUT_Y + 60), VAULT_LOW - 1, VAULT_LOW + OUT_TOP + 1)
        s.span(a - 21, a + 30, VAULT_Y + side * 157, VAULT_Y + side * (OUT_Y + 1), VAULT_LOW - 1, VAULT_LOW + OUT_TOP + 1)
        s.span(b, EXIT, VAULT_Y + side * door, VAULT_Y + side * (OUT_Y + 1), VAULT_LOW - 1, VAULT_LOW + OUT_TOP + 1)
        s.span((a + b) / 2 - 24, (a + b) / 2 + 24, VAULT_Y + side * OUT_Y - side * (22 if side < 0 else 0), VAULT_Y + side * (OUT_Y + 2), VAULT_LOW - 1, VAULT_LOW + OUT_TOP + 1)
        c.span(a - 20, EXIT, VAULT_Y + side * OUT_Y, VAULT_Y + side * (OUT_Y + 60), VAULT_LOW, VAULT_LOW + OUT_TOP)
        c.span(a - 20, a + 30, VAULT_Y + side * 157, VAULT_Y + side * OUT_Y, VAULT_LOW, VAULT_LOW + OUT_TOP)
        c.span(b, EXIT, VAULT_Y + side * door, VAULT_Y + side * OUT_Y, VAULT_LOW, VAULT_LOW + OUT_TOP)
    s.span(b + 1, EXIT - 1, VAULT_Y - door - 1, VAULT_Y + door + 1, VAULT_LOW + 260, VAULT_LOW + OUT_TOP + 1)
    c.span(b, EXIT, VAULT_Y - door, VAULT_Y + door, VAULT_LOW + 260, VAULT_LOW + OUT_TOP + 330).span(a - 20, EXIT, VAULT_Y - OUT_Y - 60, VAULT_Y + OUT_Y + 60, VAULT_LOW - 60, VAULT_LOW)
    c.span(a - 20, EXIT, VAULT_Y - OUT_Y, VAULT_Y + OUT_Y, VAULT_LOW + OUT_TOP, VAULT_LOW + OUT_TOP + 60)

    # Solid: floors, walls beside the train, and the stairs as a ramp, so that the view in VR glides
    c.span(-x, x, BACK, -166, low - 40, 0).span(-x - 40, -x, BACK, -166, 0, top).span(x, x + 40, BACK, -166, 0, top)
    for side in (-1, 1):
        c.span(side * (CHORD - 46), side * (x + 40), BACK - 60, BACK, low, top)
    c.span(-VAULT_R, VAULT_R, VAULT_Y - VAULT_R, BACK, BASIN_LOW - 60, BASIN_LOW)
    ring = 2 * (VAULT_R + 30) * math.tan(math.pi / SEGMENTS)
    for i in range(SEGMENTS):
        around(c, 360 / SEGMENTS * i, BASIN, VAULT_R + 30, ring, BASIN_LOW - 20, VAULT_LOW)
        around(c, 360 / SEGMENTS * i, BASIN, BASIN + 70, 2 * (BASIN + 70) * math.tan(math.pi / SEGMENTS), VAULT_LOW - 20, VAULT_LOW + 10)
    slope = math.degrees(math.atan2(-VAULT_LOW, run))
    t = math.radians(slope)
    c.box(0, BACK - run / 2 + 10 * math.sin(t), VAULT_LOW / 2 - 10 * math.cos(t), 2 * half, math.hypot(run, VAULT_LOW), 20, roll=-slope)
    return s, c


def mound():
    """Water has dripped onto the same spots for a very long time. What it left: columns with uneven ribs and flows that end in dripping edges, pools behind thin walls
    around their feet, a crust that climbs over the rim of the basin, and curtains on the ring above. Colors: how white, how wet, how much light reaches it."""
    s, c, r = Grown(), Boxes(), random.Random(77)
    low = BASIN_LOW - 1

    def ridge(angle, n):
        """1 on a rib, 0 in the sharp groove between two."""
        return abs(math.cos(n * angle / 2))

    def waves(n, first=1):
        """A soft random line around a column, about -1 to 1. It may also change with the height."""
        parts = [(first + k, r.uniform(0, math.tau), r.uniform(-2.5, 2.5), r.uniform(0.6, 1.0) / (k + 1) ** 0.6) for k in range(n)]
        total = sum(p[3] for p in parts) * 0.62
        return lambda angle, h=0.0: sum(size * math.sin(k * angle + start + turn * h) for k, start, turn, size in parts) / total

    def ribs_of(n):
        """Ribs of uneven width around a column: (0 in a groove to 1 on a rib, how strong this one is). No two columns have the same."""
        at, width = [], [r.uniform(0.35, 1.0) ** 1.5 for _ in range(n)]
        for w in width:
            at.append((at[-1] if at else 0.0) + w * math.tau / sum(width))
        strong, begin = [r.uniform(0.25, 1.0) for _ in range(n)], r.uniform(0, math.tau)

        def rib(angle):
            a = (angle - begin) % math.tau
            i = min(bisect.bisect_right(at, a), n - 1)
            low = at[i - 1] if i else 0.0
            f = (a - low) / max(at[i] - low, 1e-6)
            return 1 - abs(2 * f - 1) ** 2.4, strong[i]
        return rib

    def grown(x, y, tall, wide, lean=(0, 0), others=(), nu=96, nv=60, flows=6, cut=None, place=None):
        """One column, and `others` (x, y, radius, height, both from its foot) that have grown together with it. Everything on it follows the water: it came down in some
        places more than in others, so no edge goes all the way round and none is level. `cut`: broken off there (part of its height, slope to X and Y). `place`: for one that lies."""
        rib, fine, slow, bend, edge, dirt = ribs_of(max(round(0.72 * wide), 9)), waves(5, 9), waves(3), waves(3), waves(6, 2), waves(4)
        top = cut[0] if cut else 1.0
        # Each flow: where its lower edge is, which side it came down, how wide, how thick in cm, how long
        runs, h = [], r.uniform(0.02, 0.06)
        while h < 0.93 * top and len(runs) < 3 * flows:
            runs.append((h, r.uniform(0, math.tau), r.uniform(0.7, 2.3), wide * r.uniform(0.05, 0.17), r.uniform(0.10, 0.34), r.uniform(0, math.tau)))
            h += r.uniform(0.35, 1.7) / flows * (0.55 if r.random() < 0.3 else 1.0)

        def body(q, k):
            """Radius at a part of the height: a wide foot, a neck, a round end."""
            return (0.50 + 0.24 * (1 - q) + 0.34 * (1 - q) ** 5 + 0.06 * math.sin(5.1 * q + k)) * math.sqrt(max(1 - q ** 4, 0.0)) if q < 1 else 0.0

        k0 = r.uniform(0, 6)
        kinds = [(ox, oy, rad, high, r.uniform(0, 6), r.uniform(0.6, 0.95)) for ox, oy, rad, high in others]

        def at(u, v):
            angle, end = math.tau * u, 0.0
            v0 = 0.93 if cut else 1.0
            if v > v0:                      # the broken face
                end = (v - v0) / (1 - v0)
            q = min(v / v0, 1.0)
            q = top * (q if cut else 1 - (1 - q) ** 1.3)
            z = q * tall
            axis = [lean[i] * q ** 1.35 for i in (0, 1)]
            soft = 1 + 0.085 * slow(angle, q) + 0.05 * bend(2 * angle, 2 * q)
            reach = (wide * body(q, k0) * soft) ** 7
            for ox, oy, rad, high, k, follow in kinds:                                      # the farthest point of the others in this direction
                size = rad * body(z / high, k) * (1 + 0.10 * slow(angle + k, 2 * q)) if z < high else 0.0
                dx, dy = ox - axis[0] * (1 - follow), oy - axis[1] * (1 - follow)
                away, off = math.hypot(dx, dy), angle - math.atan2(dy, dx)
                left = size * size - (away * math.sin(off)) ** 2
                if size > 0 and math.cos(off) > 0:                                      # beyond its edge a soft flank, where water ran down between both
                    flank = min(max((left / size ** 2 + 1.1) / 1.35, 0.0), 1.0)
                    reach += (away * math.cos(off) * flank * flank * (3 - 2 * flank) + math.sqrt(max(left, 0.0))) ** 7
            radius = reach ** (1 / 7)
            up, strong = rib(angle + 0.16 * bend(angle, 3 * q))
            swell, under, fresh = 0.0, 0.0, 0.0
            for low_edge, side, half, thick, long, k in runs:
                away = abs((angle - side + math.pi) % math.tau - math.pi) / half
                if away >= 1:
                    continue
                share = (1 - away * away) ** 0.7
                here = low_edge + 0.05 * edge(angle + k) + 0.05 * away * away - 0.022 * (up - 0.4) * strong      # it drips at the ribs
                d = (q - here) / long
                if 0 <= d < 1:
                    lift = min(d * long * tall / 2.2, 1.0)                                  # the edge is round
                    swell += thick * share * (1 - d) ** 1.6 * lift
                    fresh = max(fresh, share * (1 - d))
                elif -0.12 < d * long < 0:
                    under = max(under, share * (1 + d * long / 0.12))
            foot = min(1.0, 3 * q + 0.35)
            radius = max(radius * (1 + (0.085 * (up - 0.55) * (0.35 + 0.65 * strong) + 0.012 * fine(angle, q)) * foot) + swell * min(radius / (0.4 * wide), 1.0), 0.3)
            white = 0.44 + 0.34 * dirt(angle, q) + 0.50 * fresh + 0.20 * (up - 0.5) - 0.45 * under - 0.25 * max(0.12 - q, 0) / 0.12
            light = (0.50 + 0.50 * up ** 0.7) * (1 - 0.55 * under)
            wet = 0.35 + 0.40 * fresh + 0.15 * dirt(angle + 2, q)
            if cut:
                ragged = 0.018 * edge(angle) + 0.012 * fine(angle)
                px, py = radius * math.cos(angle), radius * math.sin(angle)
                z += q / top * (cut[1] * px + cut[2] * py + tall * ragged)
                if end:                     # rings like those of a tree, the middle is the whitest
                    keep = (1 - end) ** 0.9
                    z -= (1 - keep) * (cut[1] * px + cut[2] * py + tall * ragged) - 1.6 * math.sin(9 * end) * (1 - end)
                    radius, white, light, wet = max(radius * keep, 0.3), 0.75 + 0.25 * math.sin(26 * end), 0.80 + 0.20 * end, 0.2
            point = axis[0] + radius * math.cos(angle), axis[1] + radius * math.sin(angle), z
            point = place(*point) if place else (x + point[0], VAULT_Y + y + point[1], low + point[2])
            return point, (min(max(white, 0), 1), min(max(wet, 0), 1), min(max(light, 0), 1))

        s.surface(nu, nv, at, closed=True, size=wide)
        if not place and tall > 40:
            c.box(x + 0.3 * lean[0], VAULT_Y + y + 0.3 * lean[1], low + tall * top * 0.3, wide * 1.3, wide * 1.3, tall * top * 0.6)
            for ox, oy, rad, high in others:
                c.box(x + ox, VAULT_Y + y + oy, low + high * 0.3, rad * 1.3, rad * 1.3, high * 0.6)

    def curtain(middle, half, radius, drop, seed):
        """A thin sheet of lime that hangs from the ring around the opening. It waves, and its lower edge runs down to one side."""
        wave, hem, dirt = waves(4, 2), waves(5, 3), waves(4, 3)
        cross = [(k / 9, -1) for k in range(10)] + [(1 - k / 9, 1) for k in range(10)]      # down on the inside, up again behind

        def at(u, v):
            down, side = cross[round(v * (len(cross) - 1))]
            k = 2 * u - 1
            angle = math.radians(middle + half * k)
            long = drop * max(1 - abs(k) ** 3, 0.0) ** 0.6 * (0.62 + 0.30 * math.sin(1.9 * k + seed) + 0.16 * hem(1.4 * k)) + 3
            z = CROWN - 41 - long * down
            fold = (3 + 17 * down ** 0.7) * wave(1.7 * k + seed) * min(1.0, 4 * (1 - abs(k)))
            out = radius + 13 * k + fold + side * (1.7 - 0.9 * down)
            stripe = 0.5 + 0.5 * dirt(3 * k + seed, 0)
            return (out * math.cos(angle), VAULT_Y + out * math.sin(angle), z), (min(max(0.35 + 0.5 * stripe + 0.25 * down, 0), 1), 0.55, 0.75 + 0.25 * down)

        s.surface(max(round(half * 2.2), 24), len(cross) - 1, at, size=60)

    def pool(x, y, wide, tall, scallops):
        """A flat pool behind a wall of lime. The wall stands in arcs, below it hang folds like a curtain."""
        a0, a1, a2, a3 = (r.uniform(0, math.tau) for _ in range(4))
        z = low + tall
        rings = ((15, -tall, 0), (10, -0.62 * tall, 0), (5, -0.30 * tall, 1), (6.5, -5.5, 2), (3.5, -1.6, 3), (-1, 0.4, 3), (-7, -0.4, 3), (-15, -4.0, 4), (-34, -5.2, 5), (0.55, -5.6, 5), (0.004, -5.4, 5))

        def at(u, v):
            angle = math.tau * u
            out, dz, kind = rings[round(v * (len(rings) - 1))]
            arc = ridge(angle + a3 + 0.10 * math.sin(3 * angle), scallops)
            edge = wide * (1 + 0.13 * math.sin(2 * angle + a0) + 0.08 * math.sin(3 * angle + a1) + 0.05 * math.sin(5 * angle + a2)) + 0.045 * wide * (arc - 0.6)
            radius = edge + out if dz <= 0.5 and abs(out) >= 1 else edge * out
            fine = ridge(5 * angle + a1, scallops)
            if kind == 2:
                dz -= 7 * fine ** 2                                                         # drops along the edge
            elif kind in (0, 1):
                radius += 4.5 * (fine - 0.6)
            elif kind == 3:
                dz += 1.6 * math.sin(4 * angle + a2)                                        # no wall is level
            white = (0.30, 0.55, 0.85, 1.0, 0.55, 0.12)[kind] + (0.25 * (fine - 0.6) if kind < 3 else 0)
            return (x + radius * math.cos(angle), VAULT_Y + y + radius * math.sin(angle), z + dz), (min(max(white, 0), 1), (0.5, 0.5, 0.6, 0.4, 0.8, 1.0)[kind], (0.55, 0.7, 0.8, 1, 0.75, 0.6)[kind])

        s.surface(144, len(rings) - 1, at, closed=True, size=wide)

    for x, y, wide, tall, scallops in ((60, -40, 400, 25, 26), (-120, 90, 335, 35, 22), (150, 70, 250, 47, 17), (-40, -110, 265, 58, 19), (330, -240, 170, 27, 13), (-340, 235, 150, 31, 11),
                                       (215, 335, 165, 24, 12), (-330, -205, 120, 22, 9), (40, -20, 180, 74, 14), (420, 80, 95, 21, 8)):
        pool(x, y, wide, tall, scallops)
    # The large one leans, and two others have become one with it. Around it: a pair, one alone, stumps where the water has moved away, and one that broke. Its upper half lies beside it
    grown(-30, 10, 436, 112, (112, -58), ((82, -58, 66, 252), (-70, 56, 58, 156)), 216, 136, 11)
    grown(292, -196, 132, 36, (-16, 24), (), 76, 52, 5)
    grown(-388, -96, 74, 31, (8, 9), ((25, 13, 23, 47),), 76, 40, 4)
    grown(148, 262, 34, 62, (4, -3), ((-44, 26, 34, 21),), 88, 24, 2)
    grown(-138, -268, 27, 44, (0, 3), (), 72, 20, 2)
    grown(388, 74, 19, 27, (2, 2), (), 52, 16, 2)
    grown(-236, 172, 196, 47, (-16, 14), (), 88, 48, 6, cut=(0.50, 0.42, -0.20))
    grown(0, 0, 112, 35, (10, 3), (), 68, 40, 4, cut=(0.93, -0.25, 0.3), place=turned((-318, VAULT_Y + 62, low + 27), 118, -81, 0))
    c.box(-342, VAULT_Y + 107, low + 26, 104, 48, 52, yaw=118)
    for middle, half, radius, drop, seed in ((-28, 34, 338, 188, 0.4), (62, 17, 322, 92, 2.0), (118, 27, 346, 146, 3.3), (204, 21, 330, 212, 5.1), (262, 10, 340, 64, 1.1)):
        curtain(middle, half, radius, drop, seed)

    # Over the rim. Three places, none where one walks: 90 degrees are the stairs, 0 the way out
    away = [690 + 9 * i for i in range(20)] + [868, 874, 879, 885, 894, 908, 922, 936, 946, 952, 958, 968, 982, 1000, 1020, 1042, 1066]
    for middle, half, strength in ((276, 27, 1.0), (214, 21, 0.9), (143, 16, 0.95)):
        a0, a1, a2 = (r.uniform(0, math.tau) for _ in range(3))

        def at(u, v):
            k = 2 * u - 1
            angle = math.radians(middle + half * k)
            d = away[len(away) - 1 - round(v * (len(away) - 1))]
            wave = 0.5 + 0.24 * math.sin(7 * k + a0) + 0.16 * math.sin(13 * k + a1) + 0.10 * math.sin(23 * k + a2)
            w = strength * max(1 - abs(k) ** 2.4, 0.0) ** 0.8 * (0.72 + 0.45 * wave)        # how much came down here
            fine = ridge(0.62 * half * k + a1, 1)
            over = 10.5 * w - 3 + 1.8 * fine * w                                            # its thickness on the rim. Below zero it is inside of the stone, that makes the torn edge
            if d < 877:                                                                     # a slope of small pools against the wall of the basin
                h = max(d - 700 - 75 * wave - 40 * (1 - w), 0) / (177 - 75 * wave)
                rise = (VAULT_LOW + 10 + over - low) * h ** 0.85 * min(1.0, 1.5 * w)
                step = 7.5
                n = math.floor(rise / step)
                f = rise / step - n
                bank = min(max((f - 0.55) / 0.40, 0.0), 1.0)
                h = (n + 0.10 * f + 0.90 * bank * bank * (3 - 2 * bank)) * step
                if d > 860:
                    h = max(h, rise)
                z, white, dark, wet = low + h - (3 if w < 0.12 else 0), 0.28 + 0.72 * bank, 0.62 + 0.38 * bank, 0.75
            else:                                                                           # over the rim and out onto the floor, thinner and thinner
                ground = VAULT_LOW + 10 if d < 949 else VAULT_LOW + max(10 - (d - 949) * 1.6, 0)
                z = ground + over - max(d - 952, 0) * (0.045 + 0.05 * wave)
                white, dark, wet = 0.50 + 0.50 * fine - 0.0035 * max(d - 952, 0), 0.72 + 0.28 * fine, 0.35
            return (d * math.cos(angle), VAULT_Y + d * math.sin(angle), z), (min(max(white, 0), 1), wet, dark)

        s.surface(150, len(away) - 1, at, size=300)

    def line(u, v):                         # and a line all around where the water touches the wall
        angle = math.tau * u
        k = 0.5 + 0.25 * math.sin(7 * angle + 1) + 0.15 * math.sin(19 * angle + 2) + 0.10 * math.sin(53 * angle)
        d, z = ((BASIN - 13 - 5 * k, WATER - 6), (BASIN - 15 - 6 * k, WATER + 1), (BASIN - 11 - 3 * k, WATER + 4 + 5 * k), (BASIN - 3, WATER + 7 + 12 * k))[round(3 * v)]
        return (d * math.cos(angle), VAULT_Y + d * math.sin(angle), z), ((0.2, 0.75, 1.0, 0.4)[round(3 * v)], 0.7, 0.6 + 0.4 * k)

    s.surface(240, 3, line, closed=True)
    return s, c


def vault_metal():
    s, c = kit.lip(Boxes()), Boxes()
    y, x = kit.RAIL_Y, VAULT_X
    s.rail(-kit.GAP, y, -x + 4, y).rail(kit.GAP, y, x - 4, y)
    kit.rail_collision(c, (-x, y, -kit.GAP, y), (kit.GAP, y, x, y))
    half, run, _ = STAIR
    slope = math.atan2(-VAULT_LOW, run)
    for side in (-1, 1):
        a = side * (half + 17)
        s.rail(a, BACK + 6, side * (CHORD - 48), BACK + 6)                                  # the edge beside the stairs
        c.span(a, side * (CHORD - 46), BACK + 1, BACK + 11, 0, 110)
        for h in (38, 74, 110):
            s.box(a, BACK - run / 2, VAULT_LOW / 2 + h - 3, 5, math.hypot(run, VAULT_LOW), 5, roll=-math.degrees(slope), size=5)
        for i in range(4):
            at = 20 + (run - 40) * i / 3
            s.span(a - 2, a + 2, BACK - at - 2, BACK - at + 2, VAULT_LOW * at / run - 12, VAULT_LOW * at / run + 106)
        c.box(a, BACK - run / 2, VAULT_LOW / 2 + 55, 10, math.hypot(run, VAULT_LOW), 110 * math.cos(slope), roll=-math.degrees(slope))
    s.frame('x', OUT_X[1], VAULT_Y - 120, VAULT_Y + 120, VAULT_LOW, VAULT_LOW + 260, 16, 18)
    s.wall_pipe(CHORD + 90, x - 60, BACK + 40, 372, 10, BACK).wall_pipe(-x + 60, -CHORD - 90, BACK + 40, 372, 10, BACK)
    for at in (-1100, 1100):                                                                # housings of the lamps at the platform
        s.span(at - 88, at + 88, BACK - 1, BACK + 7, LAMP_Z - 20, LAMP_Z + 20, bevel=1.5)
    for a in (30, 150, 210, 330):                                                           # water comes down four pipes beside the ribs and ends in the basin
        t = math.radians(a)
        s.tube((VAULT_R - 30) * math.cos(t), VAULT_Y + (VAULT_R - 30) * math.sin(t), (VAULT_LOW + SPRING) / 2 - 20, 13, SPRING - VAULT_LOW - 40, 12)
        s.span(*sorted(((BASIN - 20) * math.cos(t) - 8, (BASIN - 20) * math.cos(t) + 8)), *sorted((VAULT_Y + (BASIN - 20) * math.sin(t) - 8, VAULT_Y + (BASIN - 20) * math.sin(t) + 8)),
               BASIN_LOW, VAULT_LOW + 5)
        s.path([((VAULT_R - 30) * math.cos(t), VAULT_Y + (VAULT_R - 30) * math.sin(t), VAULT_LOW + 7), ((BASIN - 20) * math.cos(t), VAULT_Y + (BASIN - 20) * math.sin(t), VAULT_LOW + 7)], 7, 8)
    return s, c


# --- Build -----------------------------------------------------------------------------------------------------------

# In M_Line_Void instead of a flat lamp. Glass with a glow of 0.925 has a room behind it: the ray goes on until the ceiling, the floor or the wall at the back.
# Red: how bright, below 0.5 warm, above cold. Green: where its floor is, as a part of a storey
ROOM = '''
    bool isCold = Paint.r > 0.5;
    float strength = isCold ? saturate((Paint.r - 0.52) / 0.48) : saturate(1.0 - Paint.r / 0.48);
    if (Paint.b < 0.94)
    {
        bool front = face.y > face.x;
        float along = front ? dir.x : dir.y;
        float into = max(abs(front ? dir.y : dir.x), 0.05);
        float above = frac(Pos.z / STOREY - Paint.g) * STOREY;
        float toBack = 420.0 / into;
        float toEnd = dir.z > 0.0 ? max(400.0 - above, 0.0) / max(dir.z, 0.001) : above / max(-dir.z, 0.001);
        float go = min(toBack, toEnd);
        float where = (front ? Pos.x : Pos.y) + go * along;
        float height = above + go * dir.z;
        float bright = 0.26 + 0.74 * saturate(height / 380.0);                  // the lamp hangs below the ceiling
        // Something dark stands along the wall at the back, every 120 cm another thing
        float part = floor(where / 120.0);
        float thing = frac(sin(part * 12.9898 + id * 4.1414) * 43758.5453);
        thing = thing > 0.42 ? 250.0 * thing : 0.0;
        float gap = 60.0 - abs(where - (part + 0.5) * 120.0);
        bright *= 1.0 - 0.82 * smoothstep(-0.5 * pixel, 0.5 * pixel, thing - height) * smoothstep(0.0, pixel + 6.0, gap);
        strength *= bright;
    }
'''


def in_other_mist(shapes, pale, dark, deep, reach, lamps=1.0, changes=()):
    """The materials for black shapes in mist and for the mist behind them from build_kit_maglev.py with other colors. That script reads them from its own names, so they are put back afterwards.
    `lamps`: so many times farther away small lamps keep their full brightness. There they fade, here they are what one is meant to see. `changes`: (old, new) in its code."""
    names = ('PALE', 'DARK', 'DEEP', 'MIST_REACH', 'MIST', 'IN_MIST')
    old = {name: getattr(kit, name) for name in names}
    text, code = kit.MIST, kit.IN_MIST
    colors = [(kit.float3(old[name]), kit.float3(new)) for name, new in (('PALE', pale), ('DARK', dark), ('DEEP', deep))]
    for a, b in (*colors, ('15.0 / pixel', f'{15 * lamps:.1f} / pixel'), *changes):
        if a not in text and a not in code:
            raise RuntimeError(f'"{a}" is not in the mist of build_kit_maglev.py any more')
        if (a, b) not in colors:            # the colors in IN_MIST are filled in by mist_materials()
            code = code.replace(a, b)
        text = text.replace(a, b)
    try:
        kit.PALE, kit.DARK, kit.DEEP, kit.MIST_REACH, kit.MIST, kit.IN_MIST = pale, dark, deep, reach, text, code
        return kit.mist_materials(shapes, f'{shapes}_Sky')
    finally:
        for name, value in old.items():
            setattr(kit, name, value)


PALE, DARK, DEEP = (0.0200, 0.0275, 0.0360), (0.0030, 0.0042, 0.0058), (0.0008, 0.0011, 0.0016)      # the mist around the bridge: in front of light, away from it, below
GLOW, GLOW_FROM, GLOW_SHARP = (0.0330, 0.0415, 0.0485), kit_lib.unit((0.20, 0.97, 0.09)), 13.0
VOID_CHANGES = (
    ('bool painted = Paint.b < 0.1;', 'bool painted = true;'),                              # its blue is light on the wall here
    ('if (Paint.b > 0.9)\n{', 'if (Paint.b < 0.9)\n{\n    color += float3(0.115, 0.056, 0.020) * Paint.b * Paint.b;\n}\nelse\n{'),
    ('    color = (Paint.r > 0.5 ? float3(0.30, 0.40, 0.52) : float3(1.1, 0.60, 0.24)) * saturate(glow);',
     ROOM.replace('STOREY', f'{STOREY:.1f}') + '    color = (isCold ? float3(0.30, 0.40, 0.52) : float3(1.1, 0.60, 0.24)) * strength * saturate(glow);'),
    # Below the train the mist gets thick and stays pale, so the feet of everything are lost in it
    ('float t = 1.0 - exp(', 'thick += 7.0 * smoothstep(1300.0, 6500.0, -ray.z) * smoothstep(0.08, 0.50, -dir.z) * smoothstep(-0.35, 0.25, dir.y);\nfloat t = 1.0 - exp('),
    ('(d.z > 0.0 ? 5.0 : 9.0)', '(d.z > 0.0 ? 5.0 : 2.0)'),
    ('saturate(-1.4 * d.z)', 'saturate(-1.4 * (d.z + 0.5))'),
    # Where the light comes from at +Y. As a direction it is farther away than anything can be, and it needs no haze
    # At -Y no light arrives (the place is not turned in the map). There only a strip of mist far away is pale, so one looks down into black
    ('    return lerp(color, ', f'    color = lerp(lerp({kit.float3(DEEP)}, {kit.float3(PALE)}, 0.40 * exp(-16.0 * (d.z - 0.02) * (d.z - 0.02))), color, smoothstep(-0.35, 0.25, d.y));\n'
     f'    color += {kit.float3(GLOW)} * pow(saturate(dot(d, {kit.float3(GLOW_FROM)})), {GLOW_SHARP:.1f});\n    return lerp(color, '))

# For what stands beside the bridge. A part with a glow of Space.HOUSE is a facade: windows between piers and belts, a few of them with light, all as soft as a pixel, see FAR_SHADE_FINE in build_kit_far.py
SPACE_CHANGES = (
    ('float thick = ', '''float3 lit = float3(0.0, 0.0, 0.0);
if (Paint.b > 0.4 && Paint.b < 0.6 && abs(n.z) < 0.5)
{
    float2 along = normalize(float2(-n.y, n.x) + 0.00001);
    float2 q = float2(dot(Pos.xy, along), Pos.z) / 100.0 + id * float2(0.37, 0.53);
    float2 g = q / float2(4.6, 4.3), gp = max(fwidth(q), 0.001) / float2(4.6, 4.3);
    float2 b = g / float2(5.0, 6.0), bp = gp / float2(5.0, 6.0);
    float pier = SPACE_COVER(b.x, bp.x, 0.0, 0.11), belt = SPACE_COVER(b.y, bp.y, 0.0, 0.08), under = SPACE_COVER(b.y, bp.y, 0.92, 0.08);
    float hole = SPACE_COVER(g.x, gp.x, 0.28, 0.44) * SPACE_COVER(g.y, gp.y, 0.22, 0.52) * (1.0 - pier) * (1.0 - belt) * (1.0 - under);
    float2 area = floor(b) + id;
    float home = SPACE_DICE(area) < 0.035 ? 0.55 : 0.004;
    float dice = SPACE_DICE(floor(g) + id);
    float near = saturate((0.6 - max(gp.x, gp.y)) / 0.3);
    lit = (SPACE_DICE(area + 7.0) < 0.6 ? float3(0.12, 0.18, 0.24) : float3(0.30, 0.17, 0.07)) * hole * lerp(0.6 * home, step(1.0 - home, dice) * lerp(0.35, 1.0, frac(dice * 57.0)), near);
    shade *= lerp(0.84, 1.12, SPACE_DICE(area + 3.0)) * (1.0 - 0.72 * hole) * (1.0 + 0.55 * pier + 0.8 * belt - 0.5 * under);
}
if (Paint.b > 0.6 && Paint.b < 0.9)
{
    float2 along = normalize(float2(-n.y, n.x) + 0.00001);
    float2 q = float2(dot(Pos.xy, along), Pos.z) / float2(160.0, 230.0), p = max(fwidth(q), 0.001);
    float open = (1.0 - SPACE_COVER(q.x, p.x, 0.0, 0.16)) * (1.0 - SPACE_COVER(q.y, p.y, 0.0, 0.13));
    float home = SPACE_DICE(id * float2(0.61, 0.37));
    lit = (Paint.r > 0.5 ? float3(0.040, 0.060, 0.080) : float3(0.105, 0.058, 0.023)) * open * (home < 0.45 ? 0.5 + home : 0.05);
    shade = 0.25;
}
float thick = '''),
    ('if (Paint.b < 0.9)\n{', 'color += lit;\nif (Paint.b < 0.4)\n{'), ('}\nelse\n{\n    float pixel', '}\nelse if (Paint.b > 0.9)\n{\n    float pixel'))
SPACE_TOOLS = '''
#define SPACE_RUN(x, a, w) (floor(x) * (w) + clamp(frac(x) - (a), 0.0, (w)))
#define SPACE_COVER(x, p, a, w) ((SPACE_RUN((x) + 0.5 * (p), a, w) - SPACE_RUN((x) - 0.5 * (p), a, w)) / (p))
#define SPACE_DICE(c) frac(sin(dot(c, float2(12.9898, 78.233))) * 43758.5453)
'''

LIME = '''
float3 q = Pos / 165.0;
float3 big = (Texture2DSample(Clouds, CloudsSampler, q.xy).rgb + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.37).rgb + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.71).rgb) / 3.0;
q *= 6.1;
float3 fine = (Texture2DSample(Clouds, CloudsSampler, q.xy).gbr + Texture2DSample(Clouds, CloudsSampler, q.yz + 0.13).gbr + Texture2DSample(Clouds, CloudsSampler, q.zx + 0.53).gbr) / 3.0;
float stripes = Texture2DSample(Clouds, CloudsSampler, float2((Pos.x + 0.6 * Pos.y) / 58.0, Pos.z / 640.0)).r;      // what ran down last lies over the rest
float white = saturate(Paint.r + 1.7 * (big.r - 0.5) + 1.0 * (fine.g - 0.5) + 0.8 * (stripes - 0.5));
white = white * white * (3.0 - 2.0 * white);
Rough = clamp(lerp(0.80, 0.20, Paint.g) + 0.5 * (big.b - 0.5) + 0.3 * (fine.b - 0.5), 0.12, 0.95);
return lerp(BROWN, WHITE, white) * lerp(0.30, 1.0, Paint.b) * lerp(0.78, 1.18, fine.r);
'''


def lime_material(name, white, brown):
    """Lit. Mapped by the position in the mesh, because the vault moves past the train."""
    mat, node = kit.new_material(name)
    output = unreal.CustomOutput()
    output.set_editor_property('output_name', 'Rough')
    output.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    look = kit.custom(node, LIME.replace('BROWN', kit.float3(brown)).replace('WHITE', kit.float3(white)), unreal.CustomMaterialOutputType.CMOT_FLOAT3, [output],
                      Pos=kit.through_vertex(node, unreal.MaterialExpressionLocalPosition, 900), Paint=kit.vertex_paint(node), Clouds=kit.noise_texture(node))
    for pin, prop in (('', unreal.MaterialProperty.MP_BASE_COLOR), ('Rough', unreal.MaterialProperty.MP_ROUGHNESS)):
        if not kit.mel.connect_material_property(look, pin, prop):
            raise RuntimeError(f'{name}: {pin or "color"} was not connected')
    kit.mel.recompile_material(mat)
    kit.lib.save_loaded_asset(mat)
    return mat


# Old paint on sheets of steel: faded, dirt that ran down along narrow lines, dust that the wheels threw up, and rust only as small chips. No large spots, from afar they look like camouflage.
# Every wagon has its own shade. `Paint`: what a part is made of (see COAT), and a random number of it
WAGON = '''
const float3 px = ddx(Pos), py = ddy(Pos);
const float3 face = abs(cross(px, py));
const bool top = face.z > max(face.x, face.y), side = face.x > face.y;
const float2 uv = top ? Pos.xy : side ? Pos.yz : Pos.xz;
const float2 ux = top ? px.xy : side ? px.yz : px.xz;
const float2 uy = top ? py.xy : side ? py.yz : py.xz;
const float3 own = frac(sin((floor(Pos.y / PITCH + 0.5) + 11.0 * Instance + 20.0) * float3(12.9898, 78.233, 39.425)) * 43.7585);
const float3 big = Texture2DSampleGrad(Clouds, CloudsSampler, uv / 760.0 + own.xy, ux / 760.0, uy / 760.0).rgb;
const float3 fine = Texture2DSampleGrad(Clouds, CloudsSampler, uv / 92.0 + own.yz, ux / 92.0, uy / 92.0).rgb;
const float2 thin = float2(1.0 / 64.0, 1.0 / 1500.0);
const float runs = top ? 0.5 : Texture2DSampleGrad(Clouds, CloudsSampler, uv * thin + own.zx, ux * thin, uy * thin).g;
const float coat = smoothstep(0.80, 0.92, Paint.r);
const float low = top ? 0.0 : saturate(1.0 - Pos.z / 120.0);
float3 paint = COLOR * lerp(0.75, 1.25, own.x) * lerp(0.74, 1.16, saturate(0.5 + 1.1 * (0.6 * big.r + 0.4 * runs - 0.5))) * lerp(0.90, 1.10, Paint.g);
paint *= 1.0 - 0.42 * smoothstep(0.54, 0.74, runs);
paint = lerp(paint, float3(0.060, 0.053, 0.045), saturate(0.70 * low * low * (0.5 + fine.r) + (top ? 0.25 + 0.5 * big.g : 0.0)));
const float chip = smoothstep(0.76, 0.80, 0.8 * fine.g + 0.2 * runs + 0.05 * low);
paint = lerp(paint, float3(0.072, 0.031, 0.016), 0.85 * chip);
// Not painted: iron below the floor that is black with grease, bare steel where hands and wheels go, planks
const float3 grease = lerp(float3(0.015, 0.014, 0.013), float3(0.040, 0.024, 0.015), fine.r);
const float3 worn = float3(0.084, 0.075, 0.066) * lerp(0.50, 1.20, fine.g);
float3 planks = float3(0.074, 0.059, 0.045) * lerp(0.60, 1.30, Paint.g) * lerp(0.82, 1.15, fine.b);
[branch] if (Paint.r > 0.54 && Paint.r < 0.80)
{
    const float2 along = float2(1.0 / 190.0, 1.0 / 11.0);       // their grain, along X below the feet and level on the walls
    const float3 grain = Texture2DSampleGrad(Clouds, CloudsSampler, uv * along + own.xy + 7.3 * Paint.g, ux * along, uy * along).rgb;
    planks *= lerp(0.55, 1.35, smoothstep(0.34, 0.64, grain.g)) * lerp(1.0, 0.45, smoothstep(0.66, 0.72, grain.r));
}
const float3 rest = Paint.r > 0.54 ? planks : Paint.r > 0.17 ? worn : grease;
Rough = clamp(lerp(Paint.r > 0.54 ? 0.80 : 0.48, 0.50 + 0.25 * low + (top ? 0.20 : 0.0) + 0.20 * chip, coat) + 0.35 * (fine.r - 0.5) + 0.25 * (big.b - 0.5), 0.25, 0.95);
Shine = 0.5 * Room;
return lerp(rest, paint, coat) * Room;
'''


def wagon_material(name, color):
    """Lit. Mapped by the position in the mesh, because the rows move."""
    mat, node = kit.new_material(name, used_with_instanced_static_meshes=True)
    outputs = []
    for key in ('Rough', 'Shine'):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        outputs.append(output)
    near = node(unreal.MaterialExpressionDistanceToNearestSurface, -1300, 1500)             # dark where it is narrow, like the materials of build_kit.py
    if not kit.mel.connect_material_expressions(node(unreal.MaterialExpressionWorldPosition, -1500, 1500), '', near, ''):
        raise RuntimeError(f'{name}: the position was not connected')
    room = kit.custom(node, kit_lib.OCCLUSION, unreal.CustomMaterialOutputType.CMOT_FLOAT1, Unused=(near, ''))
    look = kit.custom(node, WAGON.replace('COLOR', kit.float3(color)).replace('PITCH', f'{PITCH:.1f}'), unreal.CustomMaterialOutputType.CMOT_FLOAT3, outputs,
                      Pos=kit.through_vertex(node, unreal.MaterialExpressionLocalPosition, 900), Paint=kit.vertex_paint(node), Clouds=kit.noise_texture(node), Room=(room, ''),
                      Instance=(node(unreal.MaterialExpressionPerInstanceRandom, -900, 1300), ''))
    for pin, prop in (('', unreal.MaterialProperty.MP_BASE_COLOR), ('Rough', unreal.MaterialProperty.MP_ROUGHNESS), ('Shine', unreal.MaterialProperty.MP_SPECULAR)):
        if not kit.mel.connect_material_property(look, pin, prop):
            raise RuntimeError(f'{name}: {pin or "color"} was not connected')
    kit.mel.recompile_material(mat)
    kit.lib.save_loaded_asset(mat)
    return mat


# --- What lies in front of the open wagon in the shed ----------------------------------------------------------------

ENAMEL, CREAM, WIRE_IRON, MILK, BLACK = (0.085, 0.105, 0.092), (0.250, 0.235, 0.190), (0.070, 0.066, 0.062), (0.300, 0.305, 0.290), (0.018, 0.018, 0.019)
RUSTY = 0.110, 0.052, 0.030


def loose_trough(broken=False):
    """A ceiling lamp that lies on its back: a trough of sheet metal with folded edges, two sockets and a tube, 58 long along X. `broken`: only a stump of the tube is left, and it lost a side"""
    s = Things().color(RUSTY if broken else ENAMEL).span(-29, 29, -8, 8, 0, 1.0, size=40)
    for y in (-1, 1):
        if not (broken and y > 0):
            s.span(-29, 29, *sorted((y * 7.2, y * 8.2)), 0.8, 6.2, size=20).span(-29, 29, *sorted((y * 7.8, y * 10.4)), 5.6, 6.4, size=10)
    s.color(CREAM).span(-24, 24, -5.4, 5.4, 0.9, 1.8, size=18)                                   # what threw the light back
    s.color(WIRE_IRON)
    for x in (-1, 1):
        s.span(*sorted((x * 28.2, x * 30.6)), -8.8, 8.8, -0.0, 7.2, bevel=0.6, size=16)
        s.span(*sorted((x * 23.4, x * 27)), -1.9, 1.9, 1.6, 7.4, bevel=0.5, size=6)                 # sockets
    if broken:
        s.color(MILK).tube(-19.4, 0, 5.2, 1.5, 8, 8, pitch=90, size=5).path([(-15.6, 0.7, 5.2), (-12.6, 1.0, 5.6)], 0.35, 4, size=2)
        s.color(BLACK).path([(24, 0, 7), (20, 2.5, 9.5), (12, 5, 7), (9, 9, 2.5), (14, 13, 0.6), (24, 15, 0.6)], 0.45, 5, size=4)
    else:
        s.color(BLACK).tube(-21.6, 0, 5.2, 1.6, 3.6, 8, pitch=90, size=4).tube(21.6, 0, 5.2, 1.6, 3.6, 8, pitch=90, size=4)
        s.path([(30, 3, 3), (34, 3.5, 2.6), (39, 7, 0.6), (37, 13, 0.6), (30, 14, 0.6)], 0.45, 5, size=4)
        s.color(WIRE_IRON)
        for x in (-10, 10):                                                                      # what holds the glass
            s.path([(x, -8, 6), (x, -5, 8.4), (x, 5, 8.4), (x, 8, 6)], 0.35, 4, size=3)
    return s


def loose_tube():
    """The tube of loose_trough(), a mesh of its own: dead or with a last glow"""
    return Things().color(MILK).tube(0, 0, 5.2, 1.5, 40, 8, pitch=90)


def loose_ship():
    """A round lamp as on ships, on its back: base, guard of three hoops. Its glass is loose_glass()"""
    s = Things().color(ENAMEL).lathe(0, 0, 0, [(0.3, 0.1), (11.5, 0.1), (12, 1.2), (11.6, 4.4), (9.4, 5.4), (8.8, 5.4), (8.6, 4.2), (0.3, 4.2)], 16)
    s.color(WIRE_IRON)
    for k in range(3):
        a = math.pi * k / 3 + 0.3
        c, d = math.cos(a), math.sin(a)
        s.path([(q * c, q * d, z) for q, z in ((-10.4, 4), (-10, 10), (-6, 14.4), (0, 15.6), (6, 14.4), (10, 10), (10.4, 4))], 0.45, 5, size=5)
    s.path([(10.2 * math.cos(math.tau * k / 12), 10.2 * math.sin(math.tau * k / 12), 9) for k in range(13)], 0.4, 4, size=5)
    s.span(10.5, 15, -2.2, 2.2, 0.4, 4.2, bevel=0.5, size=6).color(BLACK).path([(15, 0, 2.2), (19, 1, 1.4), (24, 5, 0.6), (31, 4, 0.6)], 0.5, 5, size=4)
    return s


def loose_glass():
    return Things().color(MILK).lathe(0, 0, 0, [(8.2, 4.4), (8.2, 7.4), (7.0, 11), (4.2, 13.4), (0.2, 14.2)], 12)


def loose_shade():
    """The shade of a workshop lamp, lying on its edge with the opening to +X: dark outside, white enamel inside, with its socket"""
    s, tilt = Things(), math.radians(24)                                                         # so it touches the floor with the edge and with the socket
    c, d = math.cos(tilt), math.sin(tilt)

    def at(along, side, up):                    # along: from the opening back to the socket
        return -along * c - up * d + 7, side, up * c - along * d + 17.2 * c

    def shell(rim, color, flip):
        def point(u, v):
            i = min(int(v * (len(rim) - 1)), len(rim) - 2)
            t = v * (len(rim) - 1) - i
            q, l = (rim[i][k] * (1 - t) + rim[i + 1][k] * t for k in (0, 1))
            a = math.tau * (1 - u if flip else u)
            return at(l, q * math.cos(a), q * math.sin(a)), tuple(k * BRIGHT for k in color)
        s.surface(18, len(rim) - 1, point, closed=True, size=60)

    shell([(17.2, 0), (16.6, 1.4), (12.5, 5), (6.4, 9), (4.2, 12)], ENAMEL, True)
    shell([(17.0, 0.1), (16.2, 1.4), (12.1, 4.8), (6.0, 8.6), (0.3, 9.2)], CREAM, False)
    s.color(WIRE_IRON).path([at(11, 0, 0), at(20, 0, 0)], 3.6, 10, size=12).color(MILK).path([at(8.6, 0, 0), at(3.4, 0, 0)], 2.7, 8, size=5)
    s.color(BLACK).path([at(20, 0, 0), at(24, 0.5, 0.5), (-22, 3, 0.7), (-31, 9, 0.6), (-39, 6, 0.6)], 0.5, 5, size=4)
    return s


def loose_crate():
    """Somebody has sorted them: an open crate with tubes standing in it and one lamp across. 84 x 52, 46 high"""
    s, r = Things(), random.Random(41)
    wood = lambda: tuple(v * r.uniform(0.75, 1.2) for v in WOOD)
    for i in range(4):
        s.color(wood()).span(-41, 41, -25 + 12.6 * i, -13.4 + 12.6 * i, 3, 5, size=30)
    for z in (4, 18, 32):
        for y in (-1, 1):
            s.color(wood()).span(-42, 42, *sorted((y * 24.4, y * 26.2)), z, z + 11.6, bevel=0.3, size=24)
        for x in (-1, 1):
            s.color(wood()).span(*sorted((x * 40, x * 41.8)), -24.4, 24.4, z + r.uniform(-0.6, 0.6), z + 11.4, bevel=0.3, size=24)
    for x in (-1, 1):
        for y in (-1, 1):
            s.color(wood()).span(*sorted((x * 36, x * 40)), *sorted((y * 20.6, y * 24.4)), 0, 45.4, bevel=0.3, size=12)
    s.color((0.045, 0.040, 0.034)).span(-40, 40, -24.4, 24.4, 5, 26, size=30)                       # it is full, one doesn't see down to its floor
    for i in range(15):                         # tubes, most of them with black ends
        x, y = -30 + 15 * (i % 5) + r.uniform(-4, 4), -15 + 15 * (i // 5) + r.uniform(-4, 4)
        lean, top = (r.uniform(-4, 4), r.uniform(-4, 4)), r.uniform(44, 60)
        end = (x + lean[0], y + lean[1], top)
        s.color(MILK).path([(x, y, 25), end], 1.5, 8, size=12).color(BLACK).path([end, (end[0] + 0.08 * lean[0], end[1] + 0.08 * lean[1], top + 2.4)], 1.65, 8, size=8)
    return s, Boxes().box(0, 0, 23, 84, 52.4, 46)


def color_material(name):
    """Lit from both sides. The vertex color is the color, see Things"""
    mat, node = kit.new_material(name, two_sided=True, used_with_instanced_static_meshes=True)
    look = kit.custom(node, f'''
float grain = Texture2DSample(Clouds, CloudsSampler, float2(Pos.x + 0.31 * Pos.z, Pos.y - 0.47 * Pos.z) / 47.0).g;
return Paint.rgb * lerp(0.72, 1.24, grain) / {BRIGHT:.1f};
''', unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=kit.through_vertex(node, unreal.MaterialExpressionLocalPosition, 900), Paint=kit.vertex_paint(node), Clouds=kit.noise_texture(node))
    rough = node(unreal.MaterialExpressionConstant, -300, 400, r=0.82)
    for made, prop in ((look, unreal.MaterialProperty.MP_BASE_COLOR), (rough, unreal.MaterialProperty.MP_ROUGHNESS)):
        if not kit.mel.connect_material_property(made, '', prop):
            raise RuntimeError(f'{name}: color was not connected')
    kit.mel.recompile_material(mat)
    kit.lib.save_loaded_asset(mat)
    return mat


# The garden: every part says in the alpha of its vertex color what it is made of, see Living. All of it is mapped by the position in the mesh, because the row moves.
# Leaves keep the light of their upper side when they are seen from below, as if it shone through them. The engine would turn their normal around, and they would be black
GARDEN_LOOK = '''
const int kind = int(Kind / KIND + 0.5);         // 0 bark, 1 earth, 2 wood, 3 tin, 4 plain, 5 mote, 6 drop, 7 leaf, 8 wood along X
float3 color = Paint.rgb / BRIGHT;
const float3 n = normalize(Flat);
const bool top = abs(n.z) > 0.7;
float2 a = (Pos.xy + Pos.z * float2(0.31, -0.47)) / 23.0, b = 2.9 * a.yx + 0.21, c = 0.5 * a;
float share = 0.4;
if (kind == 0)
{
    a = Pos.xz / float2(14.0, 58.0);                // torn along the trunk. Two sides are enough, nothing here is a wall
    b = Pos.yz / float2(14.0, 58.0) + 0.3;
    share = n.x * n.x / (n.x * n.x + n.y * n.y + 0.0001);
    c = (Pos.xy + Pos.z * float2(0.6, -0.5)) / 75.0;
}
else if (kind == 1)
{
    a = Pos.xy / 12.0;
    b = Pos.yx / 29.0 + 0.37;
    c = Pos.xy / 140.0;
}
else if (kind == 2 || kind == 8)
{
    a = kind == 8 ? float2(top ? Pos.y : Pos.z, Pos.x) : top ? Pos.xy : float2(Pos.x + Pos.y, Pos.z);
    a /= float2(8.0, 120.0);
    b = 2.7 * a + 0.21;
    c = (Pos.xy + Pos.z) / 90.0;
}
const float3 s = lerp(Texture2DSample(Clouds, CloudsSampler, a).rgb, Texture2DSample(Clouds, CloudsSampler, b).rgb, share);
const float3 big = Texture2DSample(Clouds, CloudsSampler, c).rgb;
float high = 0.0;
Rough = 0.82;
Shine = 0.35;
if (kind == 0)
{
    const float rib = smoothstep(0.36, 0.60, s.r);
    color *= lerp(0.50, 1.30, rib) * lerp(0.75, 1.25, big.b);
    // Moss, where it stays damp: low, on what lies flat, and more on one side
    const float moss = smoothstep(0.52, 0.66, big.r + 0.20 * saturate(n.z) - 0.10 * n.x + 0.12 * saturate(1.0 - Pos.z / 190.0) + 0.20 * (s.g - 0.5));
    color = lerp(color, float3(0.046, 0.078, 0.016) * lerp(0.5, 1.6, s.b), 0.9 * moss);
    high = 0.50 * rib + 0.30 * s.g + 0.35 * moss * s.b;
    Rough = 0.88;
}
else if (kind == 1)
{
    const float crumb = smoothstep(0.32, 0.66, s.r), dry = smoothstep(0.44, 0.60, big.g + 0.25 * (s.b - 0.5));
    color *= lerp(0.50, 1.35, crumb);
    color = lerp(0.62 * color, color * float3(1.65, 1.55, 1.42), dry);
    high = 0.75 * crumb + 0.45 * s.g;
    Rough = lerp(0.52, 0.95, dry);
    Shine = lerp(0.45, 0.20, dry);
}
else if (kind == 2 || kind == 8)
{
    const float grain = smoothstep(0.36, 0.62, s.r);
    color *= lerp(0.55, 1.25, grain) * lerp(0.75, 1.25, big.g);
    high = 0.10 * grain;
    Rough = 0.74;
}
else if (kind == 3)
{
    const float rust = smoothstep(0.54, 0.70, 0.6 * big.r + 0.4 * s.g);
    color = lerp(color * lerp(0.75, 1.20, s.r), float3(0.105, 0.046, 0.018) * lerp(0.6, 1.4, s.b), 0.85 * rust);
    Rough = lerp(0.40, 0.92, rust);
    Shine = lerp(0.65, 0.25, rust);
}
else if (kind == 5)
    color = float3(0.60, 0.54, 0.30);
else if (kind == 6)
{
    color = float3(0.12, 0.14, 0.15);
    Rough = 0.06;
    Shine = 0.9;
}
else if (kind == 7)
{
    // Uv is in cm: across from the middle, and along. A rib, and veins that run forward from it. What is thinner than a pixel fades away
    const float across = abs(Uv.x), wide = max(fwidth(Uv.x), fwidth(Uv.y));
    const float rib = saturate((0.13 - across) / max(wide, 0.05) + 0.5);
    const float vein = saturate((0.12 - 1.5 * abs(frac((Uv.y - 0.9 * across) / 1.5) - 0.5)) / max(wide, 0.06) + 0.5) * smoothstep(0.35, 0.9, across);
    const float seen = saturate(1.5 - 4.0 * wide);
    color *= lerp(0.86, 1.14, s.g);
    if (Side < 0.0)                                 // the back is paler and dull, and yellow light comes through
        color = lerp(color, dot(color, 0.45) * float3(0.95, 1.10, 0.62), 0.45) * float3(1.15, 1.10, 0.85);
    color *= 1.0 + seen * (0.75 * rib + 0.28 * vein);
    Rough = Side < 0.0 ? 0.85 : 0.52;
    Shine = Side < 0.0 ? 0.15 : 0.40;
}
else
    color *= lerp(0.72, 1.24, s.g);

// `high` is relief in cm. Its slope on the screen turns the normal
const float3 up = normalize(Normal) * (kind == 7 ? 1.0 : Side);
const float3 dx = ddx(World), dy = ddy(World), across_x = cross(dy, up), across_y = cross(up, dx);
const float area = dot(dx, across_x);
const float2 slope = float2(ddx(high), ddy(high));
const float3 bent = abs(area) * up - sign(area) * (slope.x * across_x + slope.y * across_y);
Bent = kind == 7 || dot(bent, bent) < 1e-12 ? up : normalize(bent);
return color;
'''

# In the space of the mesh, so the small model on the balcony moves as little as it is small. Leaves tremble at their tips, pollen floats, and a drop hangs on a hose until it falls
GARDEN_MOVES = '''
const int kind = int(Kind / KIND + 0.5);
const float nearby = saturate((1500.0 - length(World)) / 500.0);
if (nearby <= 0.0)
    return 0.0;
if (kind == 7)
{
    const float2 at = Pos.xy * 0.021 + Pos.z * 0.013;
    return nearby * Uv.y * (0.6 + 0.4 * sin(0.31 * Time + 3.0 * at.x)) * float3(0.026 * sin(0.9 * Time + 9.0 * at.x), 0.026 * sin(0.73 * Time + 8.0 * at.y + 2.0), 0.040 * sin(1.25 * Time + 14.0 * (at.x + at.y)));
}
if (kind == 5)
    return nearby * float3(17.0, 17.0, 12.0) * sin(Time * (0.07 + 0.07 * Paint.rgb) + 40.0 * Paint.gbr);
if (kind == 6)
{
    const float period = 3.5 + 5.0 * Paint.r, falls = 0.17;
    const float t = frac(Time / period + Paint.g) * period - (period - falls);
    return float3(0.0, 0.0, -0.8 * smoothstep(-0.7 * period, 0.0, t) - 490.0 * max(t, 0.0) * max(t, 0.0));
}
return 0.0;
'''


def garden_material(name):
    """Lit from both sides, see GARDEN_LOOK"""
    mat, node = kit.new_material(name, two_sided=True, tangent_space_normal=False)
    kinds = unreal.CustomMaterialOutputType
    numbers = lambda code: code.replace('KIND', f'{Living.KIND:.3f}').replace('BRIGHT', f'{BRIGHT:.1f}')
    # Relative to the camera, so it is exact enough everywhere on the map
    world = node(unreal.MaterialExpressionWorldPosition, -900, 1500, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS), ''
    uv = node(unreal.MaterialExpressionTextureCoordinate, -900, 700, coordinate_index=0), ''
    paint = kit.vertex_paint(node)          # as a whole it has no alpha
    outputs = []
    for key, kind in (('Bent', kinds.CMOT_FLOAT3), ('Rough', kinds.CMOT_FLOAT1), ('Shine', kinds.CMOT_FLOAT1)):
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', kind)
        outputs.append(output)
    look = kit.custom(node, numbers(GARDEN_LOOK), kinds.CMOT_FLOAT3, outputs, Pos=kit.through_vertex(node, unreal.MaterialExpressionLocalPosition, 900),
                      Flat=kit.through_vertex(node, unreal.MaterialExpressionPreSkinnedNormal, 300), Normal=(node(unreal.MaterialExpressionVertexNormalWS, -900, 200), ''),
                      Side=(node(unreal.MaterialExpressionTwoSidedSign, -900, 100), ''), Paint=paint, Kind=(paint[0], 'A'), Uv=uv, World=world, Clouds=kit.noise_texture(node))
    moves = kit.custom(node, numbers(GARDEN_MOVES), kinds.CMOT_FLOAT3, Pos=(node(unreal.MaterialExpressionLocalPosition, -900, 1700), ''), Paint=paint, Kind=(paint[0], 'A'), Uv=uv, World=world,
                       Time=(node(unreal.MaterialExpressionTime, -900, 1900), ''))
    moved = node(unreal.MaterialExpressionTransform, -300, 1700, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                 transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    if not kit.mel.connect_material_expressions(moves, '', moved, ''):
        raise RuntimeError(f'{name}: the movement was not connected')
    wanted = unreal.MaterialProperty
    for made, pin, prop in ((look, '', wanted.MP_BASE_COLOR), (look, 'Bent', wanted.MP_NORMAL), (look, 'Rough', wanted.MP_ROUGHNESS), (look, 'Shine', wanted.MP_SPECULAR), (moved, '', wanted.MP_WORLD_POSITION_OFFSET)):
        if not kit.mel.connect_material_property(made, pin, prop):
            raise RuntimeError(f'{name}: {prop} was not connected')
    kit.mel.recompile_material(mat)
    kit.lib.save_loaded_asset(mat)
    return mat


def build():
    metal, concrete, plaster = (existing(name) for name in ('M_Metal', 'M_Concrete', 'M_Plaster'))
    # A color for each row
    red, blue, olive = (wagon_material(f'M_Line_Wagon_{name}', color) for name, color in (('Red', (0.120, 0.043, 0.027)), ('Blue', (0.047, 0.066, 0.084)), ('Olive', (0.066, 0.076, 0.041))))
    warm, _ = in_other_mist('M_Line_Works', *line_works.MIST, changes=line_works.heat_changes())
    void, behind = in_other_mist('M_Line_Void', PALE, DARK, DEEP, 95000, 2.6, VOID_CHANGES)
    space, _ = in_other_mist('M_Line_Space', PALE, DARK, DEEP, 95000, 2.6, (*VOID_CHANGES, *SPACE_CHANGES, ('float3 ray = ', SPACE_TOOLS + 'float3 ray = ')))
    lime = lime_material('M_Line_Lime', (0.340, 0.325, 0.270), (0.070, 0.036, 0.017))
    meshes = {}

    def add(name, shape, mat, collision=None, **more):
        meshes[name] = static_mesh(name, shape, mat, collision=collision, **{'lods': False, **more})

    for i, paint in enumerate((red, blue, olive)):          # "Deck" gives their floors the sound of metal
        shape, hull = row(i)
        add(f'SM_Line_Deck_Row_{i + 1}', shape, paint, hull, lods=True, lod_scale=1.0)      # with LODs, they are also the small model on the balcony
    for name, kind, paint in (('', 'beads', red), ('_B', 'braced', blue), ('_Open', 'open', olive)):
        shape, hull = lone_wagon(kind)
        add(f'SM_Line_Deck_Wagon{name}', shape, paint, hull, lods=True)
    for name, make, paint in (('Deck_Leaf', side_door, olive), ('Grille', grille, olive), ('Deck_Drawbridge', drawbridge, red)):
        shape, hull = make()
        add(f'SM_Line_{name}', shape, paint, hull, lods=True, lod_scale=1.0)
    colors = color_material('M_Line_Things')
    shape, hull = garden()
    add('SM_Line_Garden', shape, garden_material('M_Line_Garden'), hull, lods=True, lod_scale=1.0)
    add('SM_Line_Things', things(), colors, lods=True, lod_scale=1.0)
    for name, shape in (('Trough', loose_trough()), ('Trough_Broken', loose_trough(True)), ('Ship', loose_ship()), ('Shade', loose_shade())):
        add(f'SM_Line_Loose_{name}', shape, colors, lods=True, lod_scale=1.0, thin=1.2)
    shape, hull = loose_crate()
    add('SM_Line_Loose_Crate', shape, colors, hull, lods=True, lod_scale=1.0)
    for name, shape in (('Tube', loose_tube()), ('Glass', loose_glass())):
        for end, mat in (('', existing('M_Light_Warm')), ('_Dead', existing('M_Enamel'))):
            add(f'SM_Line_Loose_{name}{end}', shape, mat, lods=True)
    for name, make, mat in (('Wheels', wheels, blue), ('Mound', mound, lime), ('Station', station, concrete), ('Station_Metal', station_metal, metal), ('Vault', vault, plaster), ('Vault_Metal', vault_metal, metal)):
        shape, hull = make()
        add(f'SM_Line_{name}', shape, mat, hull)
    for name, make, mat in (('Works', line_works.shapes, warm), ('Works_Molten', line_works.molten, line_works.molten_material('M_Line_Molten', (0.020, 0.0066, 0.0016))),
                            ('Works_Sparks', line_works.Sparks, line_works.spark_material('M_Line_Sparks')), ('Chasm', chasm, void), ('Bridge', bridge, void), ('Tower', tower, void), ('Lift', lift, void), ('Space_Light', space_light, space), ('Space_Dark', space_dark, space),
                             ('Sky', sky, behind), ('Hoist', hoist, space), ('Jib', jib, space), ('Climber', climber, space), ('Float', load_down, void)):
        add(f'SM_Line_{name}', make(), mat)
    return report(meshes)


if __name__ != 'build_kit_line':        # place_line.py only wants the numbers
    RESULT = build()
