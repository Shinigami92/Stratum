"""What is at a pixel of a picture of the automatic player? Lists the boxes of meshes along the way, closest first, with their materials. Boxes are larger than what is in them, so the
right one is not always the first.
  Tools/run_scripts.sh debug_pixel -Place=rise -Eye=2140,-350,43165,118,22 -Pixels=300,200+700,120
-Eye: X, Y, Z of the camera, yaw and pitch, in the numbers of the place (the route has them, the camera is 165 cm above the feet). -Pixels: of 960 x 540. -Fov=90 -DebugMap=L_Strata -Most=6"""
import math
import os
import re
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import strata

line = unreal.SystemLibrary.get_command_line()


def given(name, other):
    found = re.search(rf'-{name}=(\S+)', line)
    return found.group(1) if found else other


unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f"/Game/Stratum/Maps/{given('DebugMap', 'L_Strata')}")
ex, ey, ez, yaw, pitch = (float(v) for v in given('Eye', '').split(','))
place = given('Place', '')
if place:
    ex, ey, ez = strata.to_map(place, ex, ey, ez)
    yaw += strata.PLACES[place]['yaw']
turn, wide = unreal.Rotator(yaw=yaw, pitch=pitch), math.tan(math.radians(float(given('Fov', '90')) / 2))
f, r, u = turn.get_forward_vector(), turn.get_right_vector(), turn.get_up_vector()

pixels = [tuple(float(v) for v in q.split(',')) for q in given('Pixels', '480,270').split('+')]
ways = []
for px, py in pixels:
    a, b = (px - 480) / 480 * wide, (270 - py) / 480 * wide
    ways.append((f.x + a * r.x + b * u.x, f.y + a * r.y + b * u.y, f.z + a * r.z + b * u.z))
# All pixels lie in one cone around their middle. What is outside of it is sorted out once, that is most of the world
mid = [sum(w[k] / math.hypot(*w) for w in ways) for k in range(3)]
mid = [v / math.hypot(*mid) for v in mid]
cone = max(math.acos(max(-1.0, min(1.0, sum(m * v for m, v in zip(mid, w)) / math.hypot(*w)))) for w in ways)

things = []                             # (text, ((start, way along the axis, low, high) for three axes)), plain numbers: asking Unreal for each pixel again takes minutes
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh:
            continue
        look = c.get_material(0).get_name() if c.get_material(0) else '-'
        box = mesh.get_bounding_box()
        low, high = box.min.to_tuple(), box.max.to_tuple()
        reach = math.hypot(*(max(abs(v), abs(w)) for v, w in zip(low, high)))
        where = [c.get_instance_transform(i, True) for i in range(c.get_instance_count())] if isinstance(c, unreal.InstancedStaticMeshComponent) else [c.get_world_transform()]
        for t in where:
            size, at = t.scale3d.to_tuple(), t.translation.to_tuple()
            d = (at[0] - ex, at[1] - ey, at[2] - ez)
            far, radius = math.hypot(*d), reach * max(abs(v) for v in size)
            if far > radius and math.acos(max(-1.0, min(1.0, sum(m * v for m, v in zip(mid, d)) / far))) > cone + math.asin(radius / far) + 0.001:
                continue
            axes = [q.to_tuple() for q in (t.rotation.get_axis_x(), t.rotation.get_axis_y(), t.rotation.get_axis_z())]
            things.append((f'{a.get_actor_label()}: {mesh.get_name()}, {look}, scale {[round(v, 2) for v in size]}',
                           [(-sum(v * w for v, w in zip(d, axis)), axis, *sorted((l * q, h * q))) for axis, q, l, h in zip(axes, size, low, high)]))

RESULT = {}
for (px, py), way in zip(pixels, ways):
    long = math.hypot(*way)
    hits = []
    for text, sides in things:
        start, end = 0.0, 1e9
        for o, axis, low, high in sides:
            d = way[0] * axis[0] + way[1] * axis[1] + way[2] * axis[2]
            if abs(d) < 1e-6:
                if not low <= o <= high:
                    end = -1.0
                    break
                continue
            q0, q1 = (low - o) / d, (high - o) / d
            if q0 > q1:
                q0, q1 = q1, q0
            start, end = max(start, q0), min(end, q1)
            if end <= start:
                break
        if end > start and start > 0.0:
            hits.append((start * long, text))
    RESULT[f'{px:g},{py:g}'] = [f'{far / 100:.0f} m {what}' for far, what in sorted(hits)[:int(given('Most', '6'))]]
