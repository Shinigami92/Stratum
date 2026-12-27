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

things = []                             # (label, mesh, box, transform)
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = c.static_mesh
        if not mesh:
            continue
        look = c.get_material(0).get_name() if c.get_material(0) else '-'
        where = [c.get_instance_transform(i, True) for i in range(c.get_instance_count())] if isinstance(c, unreal.InstancedStaticMeshComponent) else [c.get_world_transform()]
        things += [(a.get_actor_label(), mesh.get_name(), look, mesh.get_bounding_box(), t) for t in where]

RESULT = {}
for pixel in given('Pixels', '480,270').split('+'):
    px, py = (float(v) for v in pixel.split(','))
    a, b = (px - 480) / 480 * wide, (270 - py) / 480 * wide
    way = unreal.Vector(f.x + a * r.x + b * u.x, f.y + a * r.y + b * u.y, f.z + a * r.z + b * u.z)
    hits = []
    for label, mesh, look, box, t in things:
        start, end = 0.0, 1e9
        for axis, s, low, high in zip((t.rotation.get_axis_x(), t.rotation.get_axis_y(), t.rotation.get_axis_z()), t.scale3d.to_tuple(), box.min.to_tuple(), box.max.to_tuple()):
            o = (ex - t.translation.x) * axis.x + (ey - t.translation.y) * axis.y + (ez - t.translation.z) * axis.z
            d = way.x * axis.x + way.y * axis.y + way.z * axis.z
            low, high = sorted((low * s, high * s))
            if abs(d) < 1e-6:
                if not low <= o <= high:
                    end = -1.0
                continue
            q0, q1 = sorted(((low - o) / d, (high - o) / d))
            start, end = max(start, q0), min(end, q1)
        if end > start and start > 0.0:
            hits.append((start * way.length(), f'{label}: {mesh}, {look}, scale {[round(v, 2) for v in t.scale3d.to_tuple()]}'))
    RESULT[pixel] = [f'{far / 100:.0f} m {what}' for far, what in sorted(hits)[:int(given('Most', '6'))]]
