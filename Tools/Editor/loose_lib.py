"""What small things can be picked up, carried and thrown, see build_kit_loose.py, AStratumLooseThing and AStratumLooseStack. Plain Python, works without the engine. Units are cm and kg.

parts   more meshes at the same place, of another material and without collision
grip    middle of the closed fist that holds it, in the space of the mesh
axis    the held part runs through the fist along this, the thumb is at its positive end. For the kettle and the bucket that is the right hand, with the spout away from the body:
        the left hand takes them the other way around
reach   how far from `grip` a hand that is at it may also hold it, against `axis` and along it. Left out if there is only one place
front   the side in front of the fist, like the mug of its handle. Left out if that doesn't matter
hangs   `front` hangs down from the hand and swings
round   nothing to hold it by, the hand closes around it like around a ball. `axis` is then its longest side
sound   Steel, Tin, Stone, Wood or Soft, for S_Hit_<sound>_1 to _4
"""

# x, y, turn, width, length, thickness of the books of a pile, from below, and x, y, turn of a pair of boots. build_kit_things.py uses the same
BOOKS = (0, 0, 4, 17, 24, 3.6), (0.8, -0.5, -9, 15.5, 22, 2.6), (-0.6, 0.6, 13, 16, 21.5, 4.4), (0.4, 0.8, -3, 13, 19, 1.9), (-1.0, -0.4, 24, 12, 17.5, 2.8)
BOOTS = (0.0, 7.6, 6), (3.2, -7.8, -11)

LOOSE = {
    'SM_Loose_Stone_1': dict(parts=(), grip=(0.0, 0.0, 2.9), axis=(1.0, 0.0, 0.0), round=True, mass=0.75, sound='Stone'),
    'SM_Loose_Stone_2': dict(parts=(), grip=(0.0, 0.0, 3.5), axis=(1.0, 0.0, 0.0), round=True, mass=0.8, sound='Stone'),
    'SM_Loose_Stone_3': dict(parts=(), grip=(0.0, 0.0, 2.4), axis=(1.0, 0.0, 0.0), round=True, mass=0.55, sound='Stone'),
    'SM_Loose_Spanner': dict(parts=(), grip=(-6.0, 0.0, 1.0), axis=(1.0, 0.0, 0.0), reach=(-3.8, 14.0), round=False, mass=1.5, sound='Steel'),
    'SM_Loose_Hammer': dict(parts=('SM_Loose_Hammer_Handle',), grip=(-9.0, 0.0, 1.59), axis=(0.9998, 0.0, 0.0179), reach=(-3.5, 17.0), round=False, mass=1.5, sound='Steel'),
    'SM_Loose_Bolt': dict(parts=(), grip=(1.0, 0.0, 2.75), axis=(1.0, 0.0, 0.0), reach=(-1.0, 1.0), round=False, mass=1.7, sound='Steel'),
    'SM_Loose_Pipe': dict(parts=(), grip=(-13.0, 0.0, 1.7), axis=(1.0, 0.0, 0.0), reach=(-7.0, 33.0), round=False, mass=1.3, sound='Steel'),
    'SM_Loose_Mug': dict(parts=(), grip=(9.25, 0.0, 4.6), axis=(0.0, 0.0, 1.0), reach=(-0.6, 0.6), front=(-1.0, 0.0, 0.0), round=False, mass=0.3, sound='Tin'),
    'SM_Loose_Kettle': dict(parts=('SM_Loose_Kettle_Grip',), grip=(0.0, 0.0, 28.7), axis=(0.0, -1.0, 0.0), reach=(-1.0, 1.0), front=(0.0, 0.0, -1.0), hangs=True, round=False, mass=1.2, sound='Tin'),
    'SM_Loose_Bucket': dict(parts=('SM_Loose_Bucket_Grip',), grip=(0.0, 0.0, 33.0), axis=(0.0, -1.0, 0.0), reach=(-1.5, 1.5), front=(0.0, 0.0, -1.0), hangs=True, round=False, mass=1.3, sound='Tin'),

    'SM_Loose_Tin': dict(parts=(), grip=(0.0, 0.0, 5.5), axis=(0.0, 0.0, 1.0), round=True, mass=0.5, sound='Tin'),
    'SM_Loose_Tin_Low': dict(parts=(), grip=(0.0, 0.0, 4.0), axis=(0.0, 0.0, 1.0), round=True, mass=0.4, sound='Tin'),
    'SM_Loose_Tin_Open': dict(parts=(), grip=(0.0, 0.0, 4.5), axis=(0.0, 0.0, 1.0), round=True, mass=0.1, sound='Tin'),
    'SM_Loose_Tin_Box': dict(parts=(), grip=(0.0, 0.0, 5.0), axis=(1.0, 0.0, 0.0), round=True, mass=0.6, sound='Tin'),
    'SM_Loose_Battery': dict(parts=(), grip=(0.0, 0.0, 4.5), axis=(1.0, 0.0, 0.0), round=True, mass=3.2, sound='Steel'),

    # Made by build_kit_things.py
    'SM_Thermos': dict(parts=('SM_Thermos_Cup',), grip=(7.6, 0.0, 13.7), axis=(0.0, 0.0, 1.0), reach=(-2.2, 2.2), front=(-1.0, 0.0, 0.0), round=False, mass=0.9, sound='Tin'),
    'SM_Plate': dict(parts=('SM_Plate_Spoon',), grip=(0.0, 0.0, 1.3), axis=(1.0, 0.0, 0.0), round=True, mass=0.35, sound='Tin'),
    'SM_Radio': dict(parts=('SM_Radio_Front',), grip=(-0.3, 0.0, 22.1), axis=(0.0, -1.0, 0.0), reach=(-6.0, 6.0), front=(0.0, 0.0, -1.0), hangs=True, round=False, mass=2.2, sound='Tin'),
    'SM_Jerrycan': dict(parts=(), grip=(0.0, 4.1, 46.4), axis=(0.0, -1.0, 0.0), reach=(-4.0, 4.0), front=(0.0, 0.0, -1.0), hangs=True, round=False, mass=2.6, sound='Steel'),
    'SM_Bucket_Dented': dict(parts=(), grip=(0.0, -20.6, 15.6), axis=(1.0, 0.0, 0.0), reach=(-1.5, 1.5), front=(0.0, 0.97, -0.243), hangs=True, round=False, mass=1.4, sound='Tin'),
    'SM_Broom': dict(parts=('SM_Broom_Bristles',), grip=(18.0, 0.0, 78.6), axis=(-0.2467, 0.0, 0.9691), reach=(-52.0, 58.0), round=False, mass=1.1, sound='Wood'),
    'SM_Candle': dict(parts=('SM_Candle_Plate',), grip=(0.0, 0.0, 2.6), axis=(0.0, 0.0, 1.0), round=True, mass=0.2, sound='Tin'),
    'SM_Boot': dict(parts=('SM_Boot_Sole',), grip=(-6.2, 0.0, 19.0), axis=(0.0, 0.0, 1.0), round=True, mass=0.8, sound='Soft'),
    'SM_Paper_Boat': dict(parts=(), grip=(0.0, 0.0, 3.4), axis=(1.0, 0.0, 0.0), round=True, mass=0.05, sound='Soft'),
    **{f'SM_Book_{i + 1}': dict(parts=(f'SM_Book_{i + 1}_Pages',), grip=(0.0, 0.0, round(thick / 2, 2)), axis=(0.0, 1.0, 0.0), round=True, mass=round(0.0007 * wide * long * thick, 2), sound='Soft')
       for i, (_, _, _, wide, long, thick) in enumerate(BOOKS)},
}

# What the places are furnished with, and what of that can be taken: Place.add() in place_lib.py makes these out of it. (from LOOSE, its place in the first one, its turn)
TWINS = {
    'SM_Cup': [('SM_Loose_Mug', (0, 0, 0), 0)], 'SM_Kettle': [('SM_Loose_Kettle', (0, 0, 0), 0)], 'SM_Bucket': [('SM_Loose_Bucket', (0, 0, 0), 0)], 'SM_Bucket_Tall': [('SM_Loose_Bucket', (0, 0, 0), 0)],
    **{name: [(name, (0, 0, 0), 0)] for name in ('SM_Thermos', 'SM_Plate', 'SM_Radio', 'SM_Jerrycan', 'SM_Bucket_Dented', 'SM_Broom', 'SM_Candle', 'SM_Paper_Boat')},
    'SM_Boots': [('SM_Boot', (x, y, 0), yaw) for x, y, yaw in BOOTS],
    'SM_Books': [(f'SM_Book_{i + 1}', (x, y, round(sum(b[5] + 0.02 for b in BOOKS[:i]), 2)), yaw) for i, (x, y, yaw, *_) in enumerate(BOOKS)],
}
# Rows of round_place.PARTS that go with them
TWIN_PARTS = {'SM_Kettle_Grip', 'SM_Bucket_Tall_Grip', 'SM_Thermos_Cup', 'SM_Plate_Spoon', 'SM_Radio_Front', 'SM_Broom_Bristles', 'SM_Candle_Plate', 'SM_Boots_Soles', 'SM_Books_Pages'}

# What stays as it is, by place and group: nobody gets there, or it hangs on something
TWINS_STAY = {('wheel', 'View_Room/Things'), ('rim', 'Hoist/Service'), ('spiral', 'Things')}

# What the small tower in `outside` is built of: posts and floors, and blocks that were cut and never used. Boxes of this size, their origin is the middle of their underside.
# Not in LOOSE, because they are pieces of an AStratumLooseStack (loose_stack() in map_lib.py) until somebody takes one: then a long one is held like a stick and the others like a stone
BLOCKS = {
    'SM_Loose_Post_1': dict(size=(3.2, 3.0, 9.6), mass=0.050, sound='Wood'),
    'SM_Loose_Post_2': dict(size=(4.2, 2.9, 9.6), mass=0.065, sound='Wood'),
    'SM_Loose_Post_3': dict(size=(2.7, 2.6, 9.6), mass=0.040, sound='Wood'),
    'SM_Loose_Floor_1': dict(size=(27.0, 26.0, 0.8), mass=0.32, sound='Tin'),
    'SM_Loose_Floor_2': dict(size=(34.0, 23.0, 0.8), mass=0.36, sound='Tin'),
    'SM_Loose_Floor_3': dict(size=(30.0, 28.0, 0.8), mass=0.38, sound='Tin'),
    'SM_Loose_Cut_1': dict(size=(4.4, 3.2, 3.2), mass=0.025, sound='Wood'),
    'SM_Loose_Cut_2': dict(size=(4.0, 3.5, 3.1), mass=0.025, sound='Wood'),
}
STEP = 9.6 + 0.8                # from one floor of the small tower to the next

# Per floor: which one, where its middle is, how it is turned, and the posts below it (kind, x, y, turn). Every post stands and carries with its whole end, and the middle of all that is
# above lies between the posts of each step. So it also stands when the physics hold it, until somebody touches it. Steps back and forth like the large one out there
TOWER = [
    (3, (1.0, 0.5), -3, [(2, -10.6, -9.6, 3), (1, 11.4, -9.8, 1), (3, -10.4, 10.4, 0), (1, 11.0, 9.9, -2)]),
    (1, (3.0, -0.8), -5, [(1, -7.6, -9.6, -2), (3, 13.2, -10.0, 0), (2, -7.0, 9.0, 2), (1, 12.6, 8.6, 4)]),
    (2, (-0.6, -1.4), 3, [(3, -7.9, -9.4, -1), (2, 12.6, -9.9, -1), (1, 12.3, 6.8, 4), (2, -7.2, 7.4, -4), (3, 2.4, -1.2, 9)]),
    (3, (-3.4, -1.0), -3, [(1, -14.2, -10.0, 2), (3, 9.0, -9.6, 3), (1, 8.4, 7.2, -1), (2, -14.0, 7.6, 3)]),
    (1, (-5.0, 0.8), -2, [(1, -15.0, -9.0, 1), (2, 5.0, -9.4, -4), (3, -14.6, 9.8, -3), (3, 5.2, 9.6, 2)]),
]
TOWER_TOP = [(2, -14.8, -8.4, 0), (3, -14.4, 9.6, -1)]          # the next step was begun and is still open


def tower():
    """The pieces of the small tower for loose_stack(): name, place of the underside, turn. It stands on z = 0."""
    rows = []
    for k, (floor, (x, y), turn, posts) in enumerate(TOWER):
        rows += [(f'SM_Loose_Post_{kind}', px, py, STEP * k, yaw) for kind, px, py, yaw in posts]
        rows.append((f'SM_Loose_Floor_{floor}', x, y, STEP * k + 9.6, turn))
    return rows + [(f'SM_Loose_Post_{kind}', px, py, STEP * len(TOWER), yaw) for kind, px, py, yaw in TOWER_TOP]
