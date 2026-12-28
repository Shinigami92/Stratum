"""Builds the name of the game as light in the world, in /Game/Stratum/Greybox. Units are cm. Safe to run again.

  SM_Name       STRATUM, letters made of nine layers with a gap between them, faces +X, 550 high, origin in the middle of its lower edge.
                Its material reads from custom primitive data 0 how much of its time is over (0 to 1): the layers light up from below, stay, and go out from below.
                AStratumFader moves that number, over TIME seconds
"""
import importlib
import math
import os
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)       # an open editor would keep the old version
import round_lib
importlib.reload(round_lib)
from kit_lib import custom, lib, mel, new_material, report, static_mesh
from round_lib import Round

HIGH = 550.0
LAYERS = 9
GAP = 0.2                       # of a layer
STROKE = 1.0 / LAYERS           # every horizontal line of a letter is one layer
SPACE = 0.44                    # between two letters, in heights
TIME = 11.0                     # as in place_cell.py
COLOR = (0.30, 0.41, 0.54)       # like the cold light that stays in the ring


# --- Letters: which parts of a line at the height `y` (0 to 1) belong to them ----------------------------------------

def bow(radius, off):
    """How far a circle reaches to the side, `off` its middle."""
    return math.sqrt(max(radius * radius - off * off, 0.0))


def letter_s(y, w, t):
    r = (1 + t) / 4
    if abs(y - 0.5) <= t / 2:
        return [(r - bow(r, y - 1 + r), w - r + bow(r, y - r))]
    up = y > 0.5
    off = y - (1 - r if up else r)
    outer, inner = bow(r, off), bow(r - t, off)
    if abs(off) >= r - t:
        return [(r - outer, w - r + outer)]
    closed, opened = (r - outer, r - inner), (w - r + inner, w - r + outer)
    if not up:
        closed, opened = (w - closed[1], w - closed[0]), (w - opened[1], w - opened[0])
    return [closed] + ([opened] if min(y, 1 - y) < 2 * t else [])


def letter_t(y, w, t):
    return [(0, w)] if y > 1 - t else [((w - t) / 2, (w + t) / 2)]


def letter_r(y, w, t):
    low = 0.5 - t / 2
    r = (1 - low) / 2
    if y > low:
        off = y - low - r
        outer = w - r + bow(r, off)
        return [(0, outer)] if abs(off) >= r - t else [(0, t), (w - r + bow(r - t, off), outer)]
    wide = 1.12 * t
    x = 0.42 * w + (w - wide - 0.42 * w) * (1 - y / low)
    return [(0, t), (x, x + wide)]


def letter_a(y, w, t):
    side, wide = y * (w - 1.3 * t) / 2, 1.07 * t
    if w - 2 * side <= 2 * wide or 2 * t < y < 3 * t:
        return [(side, w - side)]
    return [(side, side + wide), (w - side - wide, w - side)]


def letter_u(y, w, t):
    r = w / 2
    if y >= r:
        return [(0, t), (w - t, w)]
    outer, inner = bow(r, r - y), bow(r - t, r - y)
    return [(r - outer, r + outer)] if r - y >= r - t else [(r - outer, r - inner), (r + inner, r + outer)]


def letter_m(y, w, t):
    foot, wide = 3 * t, 1.2 * t
    if y < foot:
        return [(0, t), (w - t, w)]
    x = (1 - y) / (1 - foot) * (w - wide) / 2
    parts = [(0, t), (x, x + wide), (w - x - wide, w - x), (w - t, w)]
    joined = []
    for a, b in sorted(parts):
        if joined and a <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(b, joined[-1][1]))
        else:
            joined.append((a, b))
    return joined


WORD = [(letter_s, 0.60), (letter_t, 0.62), (letter_r, 0.60), (letter_a, 0.74), (letter_t, 0.62), (letter_u, 0.62), (letter_m, 0.80)]


def name():
    s = Round()
    whole = sum(w for _, w in WORD) + SPACE * (len(WORD) - 1)

    def build(out, error):
        steps = 5
        left = -whole / 2
        for letter, w in WORD:
            for layer in range(LAYERS):
                low, high = layer / LAYERS, (layer + 1 - GAP) / LAYERS
                for i in range(steps):
                    y0, y1 = (low + (high - low) * k / steps for k in (i, i + 1))
                    under, over = (letter(y, w, STROKE) for y in (y0 + 1e-6, y1 - 1e-6))
                    if len(under) != len(over):
                        under = over = letter((y0 + y1) / 2, w, STROKE)
                    for (a, b), (c, d) in zip(under, over):
                        # Who looks at it from +X has -Y on the right
                        points = [(0.0, -(left + x) * HIGH, y * HIGH) for x, y in ((a, y0), (b, y0), (d, y1), (c, y1))]
                        out.face(points, [(1.0, 0.0, 0.0)] * 4)
            left += w + SPACE
    s.part(99999, build)
    return s


LIGHT = '''
float layer = floor(Pos.z / HIGH * LAYERS);
float now = Part * TIME - 0.25 * layer;
float seen = smoothstep(0.0, 1.3, now) * (1.0 - smoothstep(6.6, 8.4, now));
return COLOR * seen * seen;
'''


def light():
    mat, node = new_material('M_Name', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True,
                             translucency_pass=unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF, use_translucency_vertex_fog=False)

    def passed(source, y):
        """From the vertex to the pixel shader."""
        n = node(unreal.MaterialExpressionVertexInterpolator, -900, y)
        mel.connect_material_expressions(source, '', n, '')
        return n, ''

    code = LIGHT.replace('COLOR', 'float3({:.4f}, {:.4f}, {:.4f})'.format(*COLOR)).replace('HIGH', f'{HIGH:.1f}').replace('LAYERS', f'{LAYERS:.1f}').replace('TIME', f'{TIME:.1f}')
    look = custom(node, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, Pos=passed(node(unreal.MaterialExpressionLocalPosition, -1100, 0), 0),
                  Part=(node(unreal.MaterialExpressionScalarParameter, -1100, 200, parameter_name='Part', default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0), ''))
    mel.connect_material_property(look, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(' | '.join(errors)[:900])
    return mat


mesh = static_mesh('SM_Name', name(), light(), lods=False)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
settings = sms.get_lod_build_settings(mesh, 0)
settings.set_editor_property('distance_field_resolution_scale', 0.0)
settings.set_editor_property('bGenerateLightmapUVs', False)
sms.set_lod_build_settings(mesh, 0, settings)
lib.save_loaded_asset(mesh)
RESULT = report({'SM_Name': mesh})
