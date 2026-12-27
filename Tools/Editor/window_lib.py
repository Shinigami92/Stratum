"""Lit windows with a room behind the glass, without any geometry: the shader follows the line of sight into a room that is not there. Every eye does that for itself, so in the headset
the room has real depth. Unlit, about as cheap as a wall.

    glass = window_lib.window_material('M_Rise_Window', (1.25, 0.56, 0.17))

For meshes whose panes are upright and lie along X or Y of the mesh, one box per pane: its random value (vertex color G) decides what the room looks like, and whether a curtain hangs in it.
"""
import unreal

from kit_lib import custom, lib, mel, new_material

ROOM = (520.0, 400.0, 340.0)        # wide, high (floors lie at multiples of it in the mesh), deep. Wide, because a wall between two rooms may end up behind a window

INSIDE = '''
const float3 face = abs(cross(ddx(Local), ddy(Local)));
const bool alongY = face.x > face.y;
const float3 R = normalize(Ray);
const float pixel = max(length(ddx(Local)), length(ddy(Local)));
// Rounded, the last digits of a vertex color differ between pixels
const float4 h = frac(sin(floor(Part * 255.0 + 0.5) * float4(12.9898, 78.233, 37.719, 93.17) + 0.7) * 43758.5453);
const float u = alongY ? Local.y : Local.x;
const float ru = alongY ? R.y : R.x, rz = R.z;
const float su = ru >= 0.0 ? max(ru, 1e-4) : min(ru, -1e-4), sz = rz >= 0.0 ? max(rz, 1e-4) : min(rz, -1e-4);
const float sd = max(abs(alongY ? R.x : R.y), 0.02);
const float3 way = float3(su, sz, sd);
const float3 from = float3(frac(u / Room.x + h.x) * Room.x, frac(Local.z / Room.y) * Room.y, 0.0);
const float tu = ((su > 0.0 ? Room.x : 0.0) - from.x) / su, tz = ((sz > 0.0 ? Room.y : 0.0) - from.y) / sz, td = Room.z / sd;
const float t = min(td, min(tu, tz));
const float3 at = from + way * t;
const float3 n = t == td ? float3(0.0, 0.0, -1.0) : t == tu ? float3(-sign(su), 0.0, 0.0) : float3(0.0, -sign(sz), 0.0);
const float3 lamp = float3(Room.x * (0.3 + 0.4 * h.y), Room.y * 0.70, Room.z * (0.35 + 0.3 * h.z));
const float3 to = lamp - at;
float shade = 0.10 + saturate(dot(n, to) * rsqrt(max(dot(to, to), 1.0))) / (1.0 + dot(to, to) / 19600.0);
float3 paint = h.w > 0.6 ? float3(0.66, 0.80, 0.70) : float3(1.0, 0.88, 0.70);
if (n.y > 0.5) paint = float3(0.42, 0.34, 0.27);                        // boards on the floor
else if (n.y > -0.5 && at.y < 108.0) paint *= 0.62;                     // the lower part of the walls is darker
if (t == td)
{
    const float cupboard = Room.x * (0.15 + 0.7 * h.z);
    if (abs(at.x - cupboard) < 48.0 && at.y < 196.0) paint *= abs(at.x - cupboard) < 1.5 ? 0.12 : 0.30;
    if (abs(at.x - frac(cupboard / Room.x + 0.45) * Room.x) < 26.0 && abs(at.y - 176.0) < 19.0) paint *= 0.35;       // a picture
}
// A table and a chair stand in the middle, black in front of the light
const float tm = 0.5 * Room.z / sd;
if (tm < t)
{
    const float2 q = (from + way * tm).xy - float2(Room.x * (0.25 + 0.5 * h.w), 0.0);
    const bool table = abs(q.x) < 62.0 && q.y < 77.0 && (q.y > 72.0 || abs(abs(q.x) - 56.0) < 3.0);
    const bool chair = abs(q.x - 86.0) < 19.0 && ((q.y > 43.0 && q.y < 47.0) || (q.y < 92.0 && abs(q.x - 103.0) < 2.5) || (q.y < 45.0 && abs(q.x - 69.0) < 2.0));
    const bool bottle = abs(q.x + 20.0) < 4.0 && q.y > 76.0 && q.y < 101.0;
    if (table || chair || bottle) shade *= 0.10;
}
// The lamp hangs from the ceiling on a wire
const float b = dot(lamp - from, way);
const float3 past = lamp - from - way * b;
const float near2 = dot(past, past);
float3 room = Glow * paint * shade * 0.72;           // dark enough that one sees what is in it
if (b < t + 12.0) room += Glow * (2.6 * exp(-near2 / 90.0) + 0.16 * exp(-near2 / 2200.0));
// Behind a third of the windows hangs a curtain, brightest where the lamp is behind it
const float2 away = from.xy - lamp.xy + float2(0.0, 70.0);
const float folds = 0.80 + 0.20 * sin(0.42 * u + 2.0 * sin(0.11 * u) + 6.0 * h.y);
const float3 cloth = Glow * float3(1.0, 0.90, 0.78) * folds * (0.14 + 0.34 * exp(-dot(away, away) / 16000.0));
room = h.x < 0.34 ? cloth : room;
// Far away all of that would only glitter
return lerp(room, 0.42 * Glow, saturate((pixel - 5.0) / 10.0));
'''


def window_material(name, glow, room=ROOM):
    mat, node = new_material(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, used_with_instanced_static_meshes=True)

    def link(source, target, pin=''):
        if not mel.connect_material_expressions(source, '', target, pin):
            raise RuntimeError(f'{name}: {source.get_name()} was not connected')
        return target

    def passed(source, y):
        return link(source, node(unreal.MaterialExpressionVertexInterpolator, -700, y)), ''

    # From the eye to the point, in the space of the mesh. The town moves, so the world is of no use here
    ray = link(node(unreal.MaterialExpressionWorldPosition, -1600, 200), node(unreal.MaterialExpressionSubtract, -1400, 200), 'A')
    link(node(unreal.MaterialExpressionCameraPositionWS, -1600, 320), ray, 'B')
    ray = link(ray, node(unreal.MaterialExpressionTruncateLWC, -1200, 200))
    ray = link(ray, node(unreal.MaterialExpressionTransform, -1000, 200, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                         transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL))
    numbers = ''.join(f'const float3 {key} = float3({", ".join(repr(float(v)) for v in value)});\n' for key, value in (('Glow', glow), ('Room', room)))
    look = custom(node, numbers + INSIDE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Local=passed(node(unreal.MaterialExpressionLocalPosition, -1000, 0), 0), Ray=passed(ray, 200),
                  Part=(node(unreal.MaterialExpressionVertexColor, -900, 400), 'G'))
    if not mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f'{name}: the color was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat
