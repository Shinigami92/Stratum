"""What small things can be picked up, carried and thrown, see build_kit_loose.py and AStratumLooseThing. Plain Python, works without the engine. Units are cm and kg.

parts   more meshes at the same place, of another material and without collision
grip    middle of the closed fist that holds it, in the space of the mesh
axis    the held part runs through the fist along this, the thumb is at its positive end. For the kettle and the bucket that is the right hand, with the spout away from the body:
        the left hand takes them the other way around
front   the side in front of the fist, like the mug of its handle. Left out if that doesn't matter
hangs   `front` hangs down from the hand
round   nothing to hold it by, the hand closes around it like around a ball. `axis` is then its longest side
sound   Steel, Tin or Stone, for S_Hit_<sound>_1 to _4
"""

LOOSE = {
    'SM_Loose_Stone_1': dict(parts=(), grip=(0.0, 0.0, 2.9), axis=(1.0, 0.0, 0.0), round=True, mass=0.75, sound='Stone'),
    'SM_Loose_Stone_2': dict(parts=(), grip=(0.0, 0.0, 3.5), axis=(1.0, 0.0, 0.0), round=True, mass=0.8, sound='Stone'),
    'SM_Loose_Stone_3': dict(parts=(), grip=(0.0, 0.0, 2.4), axis=(1.0, 0.0, 0.0), round=True, mass=0.55, sound='Stone'),
    'SM_Loose_Spanner': dict(parts=(), grip=(-6.0, 0.0, 1.0), axis=(1.0, 0.0, 0.0), round=False, mass=1.5, sound='Steel'),
    'SM_Loose_Hammer': dict(parts=('SM_Loose_Hammer_Handle',), grip=(-9.0, 0.0, 1.59), axis=(0.9998, 0.0, 0.0179), round=False, mass=1.5, sound='Steel'),
    'SM_Loose_Bolt': dict(parts=(), grip=(1.0, 0.0, 2.75), axis=(1.0, 0.0, 0.0), round=False, mass=1.7, sound='Steel'),
    'SM_Loose_Pipe': dict(parts=(), grip=(-13.0, 0.0, 1.7), axis=(1.0, 0.0, 0.0), round=False, mass=1.3, sound='Steel'),
    'SM_Loose_Mug': dict(parts=(), grip=(9.25, 0.0, 4.6), axis=(0.0, 0.0, 1.0), front=(-1.0, 0.0, 0.0), round=False, mass=0.3, sound='Tin'),
    'SM_Loose_Kettle': dict(parts=('SM_Loose_Kettle_Grip',), grip=(0.0, 0.0, 28.7), axis=(0.0, -1.0, 0.0), front=(0.0, 0.0, -1.0), hangs=True, round=False, mass=1.2, sound='Tin'),
    'SM_Loose_Bucket': dict(parts=('SM_Loose_Bucket_Grip',), grip=(0.0, 0.0, 33.0), axis=(0.0, -1.0, 0.0), front=(0.0, 0.0, -1.0), hangs=True, round=False, mass=1.3, sound='Tin'),
}
