"""Meshes that only the cistern uses (place_cistern.py). Units are cm. Safe to run again. Run build_kit.py, build_kit_round.py and build_surfaces.py first.

The lake, radius 6000. Origin of all of these on the axis of the cistern
    SM_Cistern_Dome         15 degrees of the dome, 2400 high, 60 thick. Origin and direction like SM_Dome_25: on the wall, +X to the middle. No collision
    SM_Cistern_Dome_Broken_A, _B    two of these beside each other (B with the larger angle) with one large hole. The rib between them is still there
    SM_Water_Lake           the surface, faces up, with a round hole of radius 850 at (-2400, -2400) where the plug is. A SM_Water_Disc of scale 0.85 fits into it
    SM_Water_Swirl          funnel of radius 850 that fits into the same hole, origin in its middle at the level of the lake, with three arms of foam (M_Cistern_Whirl).
                            Custom primitive data 0: X in the map where all of it is there. It fades out within SHOW beside it, so a mover can also make it visible.
                            Data 1: height of the floor in the map. The less water stands on it, the smaller the whirl gets. The last 6 m are only a hole full of still water
    SM_Cistern_Fall         threads of water, 200 along Y, origin at the surface it falls into, with a small mist at its foot. It faces +X and has no shape of its own: data 0 to 3 are the
                            height in the map of the edge it runs over, the height of its origin at which it has run dry, over how many cm it does that, and a number that makes it different
    SM_Cistern_Stream       the same without the mist, for small rooms
    SM_Cistern_Tide_Wall    15 degrees of a band for the pale line that the water left on the wall, the level is at z 0. _Tide_Tower: all around the tower with its ribs.
                            _Tide_Ring: around a pipe of radius 100, for scaling. _Tide_Pier: around a pier of 210 x 140
    SM_Cistern_Mud          what lies on the floor when the water is gone: radius 6010, with a hole of 690 at the plug, 0.5 to 25 above z 0. No collision
    SM_Cistern_Line         a cable that sags from the origin to (5560, 0, -330)
    SM_Water_Catch          collision only: a disc of radius 5990, its top at z 0. Lies below the surface and ends a fall into the water
The tower. Origin on its axis at the lower end
    SM_Cistern_Tower        500 high, radius 340 inside and 420 outside, 12 ribs out to 436 at 0, 30, 60 ... degrees, slits at 45, 165 and 285
    SM_Cistern_Tower_Door   the same without slits, with an opening of 236 x 284 towards +X
    SM_Cistern_Cap          its roof, radius 470, 400 high
    SM_Cistern_Balcony      ring from 412 to 720, walking surface at z 0, brackets down to -190, railing at 708. At 225 degrees a lookout hangs on it, 366 wide and out to 918.
                            Nothing is left of its railing in front, and there one stands on bars. The collision still has a wall there
    SM_Cistern_Console      a slim post with a plate for a lever 115 above the floor. The front of the plate is at x 0, faces +X
Stairs like SM_Stair of build_kit.py, 270 wide. That one can't be scaled in height: the engine keeps the angle of its ramp, which then ends above or below the steps
    SM_Cistern_Stair        rises 483.3 over 800 along +X, origin at its foot
    SM_Cistern_Stair_Low    rises 350
The drowned hall
    SM_Cistern_Arcade       15 degrees of a round colonnade of radius 4500, 1802 high: one column with half an arch at each side. Origin at the foot of the column, +X away from
                            the middle. The arches are 1040 wide and 1612 high
    SM_Cistern_Sink         rim around the hole in the floor, inside 322, outside 700, 8 high, origin at the height of the floor. From 336 to 432 a grate that the plug covers:
                            from below, the light of the hall comes through it as a ring around the stair
    SM_Cistern_Plug         closes that hole, radius 430, stands on z 0, a ring for a chain up to 129. Beams and torn cables below it, inside of the hole
    SM_Cistern_Gate         222 along Y, 150 high, origin in the middle of its lower edge
    SM_LightStrip_Glow      what a lamp of 220 along Y does to the wall behind it: light that is only drawn. The wall is at x -650, so a real light at the origin hangs in the air.
                            _Glow_Warm: the same for warm lamps. (With this name place_lib.py knows that no lamp can be fixed to it)
    SM_Cistern_Flood        a lamp 140 long along Y that hangs 150 above its origin, for the same reason
    SM_Cistern_Walkway      1000 of a bridge along +X, 400 wide, made of bars that one sees through
The rooms behind the wall
    SM_Cistern_Valve        a valve on a pipe of radius 230, origin in the axis of the pipe, which runs along Y. +X to the front. _Valve_Wheel: its wheel, same origin
    SM_Cistern_Branch       a pipe of radius 48 from there towards +X, 740 long
    SM_Cistern_Mud_Room     the mud for a floor of 1500 x 3300. Its middle is at MUD_ROOM, because there the puddles lie as the room needs them
    SM_Cistern_Silt_Wall    480 along Y of mud that lies along the foot of a wall, up to 45 high, faces +X. _Silt_Step: on the stair of 483, same origin as that one
    SM_Cistern_Stain        480 along Y of what stuck to that wall above it, about 200 high, faces +X. Flat, its edge fades out (M_Cistern_Stain)
    SM_Cistern_Heap         a mound of 340 x 480 against a wall at its -X side, 58 high
    SM_Cistern_Pool         a puddle with a soft wet edge, radius about 100. Its outline comes from the material, so no two look alike
    SM_Cistern_Fallen_Lamp  the housing of a lamp 140 long along Y that lies on the floor. _Torn_Cable: hangs from HANG_HIGH above the origin, its last meters lie on the floor
What shows that the water goes (place_cistern.py attaches the moving parts to the lake)
    SM_Cistern_Gauge        on a plate at x 0, floor at z 0: a standing pipe at -Y with a long window, and the guides of a rod at +Y. SM_Cistern_Gauge_Water: the water in it, 690 high.
                            The lowest 200 stand still, above them it rushes, and the rest is empty
    SM_Cistern_Float_Rod    700 long, hangs down from its origin, painted in bands of 50
    SM_Cistern_Mast         what comes out of the lake: a mast of 1790 that stands on the arches, with two platforms (MAST)
Materials: M_Cistern_Lake, _Whirl, _Fall, _Pool, _Stain, _Silted (things that lay in it), _Gauge, _Rod, _Glow, _Glow_Warm, _Mud, _Silt, _Crust. All of them are drawn before the depth of field, that is the only pass with MSAA
"""
import importlib
import math
import os
import random
import re
import sys

import unreal

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit_lib
importlib.reload(kit_lib)
import build_textures
importlib.reload(build_textures)
import round_place as rp
importlib.reload(rp)
import strata
importlib.reload(strata)
import round_lib
importlib.reload(round_lib)
import wall_lib
importlib.reload(wall_lib)
from kit_lib import Shape, custom, existing, lib, material, mel, new_material, report, static_mesh
from round_lib import ABOVE, BELOW, LEFT, RIGHT, Curve, Hull, Line, Round, axis, loft_faces, rect, wall

# place_cistern.py uses the same numbers
BIG = 6000.0                                # radius of the lake
SINK, HOLE = (-2400.0, -2400.0), 850.0      # the plug, seen from the middle of the lake, and the hole in the surface above it
TOWER_IN, TOWER_OUT, RIB = 340.0, 420.0, 436.0
PIECE = 500.0                               # height of a piece of the tower
BALCONY, RAIL = 720.0, 708.0
LOOK, OUT, ASIDE = 225, 918.0, 183.0         # the lookout: its direction, its railing in front and at the sides
ARCADE, SPRING, SPAN = 4500.0, 1092.0, 520.0            # radius of the colonnade, height of its columns, radius of an arch

HALF = rp.ARC / 2
ALWAYS = 5000.0                             # `size` of parts that stay in every LOD
GLOW_BACK, FLOOD_UP = 650.0, 150.0          # how far a real light hangs away from the lamp that is drawn
MUD_ROOM = -5700.0, 4800.0
SHOW = 100.0                                # cm beside its place within which the whirl fades
GAUGE_Y, ROD_Y, GAUGE_LOW, GAUGE_HIGH = -54.0, 54.0, 30.0, 214.0       # the pipe and the rod beside the wheel, and the window
GAUGE_X, ROD_X = 22.0, 15.0              # in front of the cap of that plate
MAST = ((1240.0, 230.0), (1500.0, 170.0))   # height and radius of its platforms
HANG_HIGH = 1396.0
concrete, metal, paint, cable, light = (existing(name) for name in ('M_Concrete', 'M_Metal', 'M_Door', 'M_Cable', 'M_Light'))
meshes = {}


# --- Materials ---------------------------------------------------------------------

KINDS = unreal.CustomMaterialOutputType
FLOAT = {'Rough': KINDS.CMOT_FLOAT1, 'Opacity': KINDS.CMOT_FLOAT1, 'Shine': KINDS.CMOT_FLOAT1}
TARGETS = {'Normal': 'NORMAL', 'Rough': 'ROUGHNESS', 'Opacity': 'OPACITY', 'Shine': 'SPECULAR', 'Glow': 'EMISSIVE_COLOR'}
TEXTURES = {'Clouds': 'Noise', 'Ripples': 'Ripples', 'Relief': 'Plaster_N', 'Detail': 'Detail_Rough', 'Mirror': 'Cistern_Mirror'}      # inputs that are textures


def hlsl_material(name, code, result, outputs=(), moved=None, **props):
    """A material out of one piece of HLSL. It only gets the inputs that its text names. `result`: where the returned value goes to, `outputs`: names from TARGETS.
    `moved`: HLSL for the vertices, returns how far they go. L is their place in the mesh, X, Y and Z are its axes in the map."""
    mat, node = new_material(name, used_with_instanced_static_meshes=True, **props)

    def through(source, kind, y):
        n = node(kind, -900, y)
        if not mel.connect_material_expressions(source, '', n, ''):
            raise RuntimeError(f'{name}: {kind} was not connected')
        return n, ''

    def texture(which, y):
        path = f'/Game/Stratum/Textures/T_{TEXTURES[which]}'
        found = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if not found:
            raise RuntimeError(f'{path} is missing. Run build_textures.py and build_surfaces.py first.')
        kinds = unreal.MaterialSamplerType
        return node(unreal.MaterialExpressionTextureObject, -900, y, texture=found, sampler_type=kinds.SAMPLERTYPE_NORMAL if which == 'Relief' else kinds.SAMPLERTYPE_LINEAR_COLOR), ''

    makers = {
        'World': lambda y: through(node(unreal.MaterialExpressionWorldPosition, -1200, y), unreal.MaterialExpressionTruncateLWC, y),
        'Place': lambda y: through(node(unreal.MaterialExpressionObjectPositionWS, -1200, y), unreal.MaterialExpressionTruncateLWC, y),
        'Local': lambda y: through(node(unreal.MaterialExpressionLocalPosition, -1200, y), unreal.MaterialExpressionVertexInterpolator, y),
        'Time': lambda y: (node(unreal.MaterialExpressionTime, -900, y), ''),
        'SceneZ': lambda y: (node(unreal.MaterialExpressionSceneDepth, -900, y), ''),
        'PixZ': lambda y: (node(unreal.MaterialExpressionPixelDepth, -900, y), ''),
        'Instance': lambda y: (node(unreal.MaterialExpressionPerInstanceRandom, -900, y), ''),
        'Middle': lambda y: (node(unreal.MaterialExpressionScalarParameter, -900, y, parameter_name='Middle', use_custom_primitive_data=True, primitive_data_index=0), ''),
        'Ground': lambda y: (node(unreal.MaterialExpressionScalarParameter, -900, y, parameter_name='Ground', use_custom_primitive_data=True, primitive_data_index=1), ''),
        **{key: lambda y, key=key: texture(key, y) for key in TEXTURES}}
    inputs = {key: make(150 * i) for i, (key, make) in enumerate(makers.items()) if re.search(rf'\b{key}\b', code)}
    if re.search(r'\bEdge\b', code):
        data = node(unreal.MaterialExpressionVectorParameter, -900, 1800, parameter_name='Edge', use_custom_primitive_data=True, primitive_data_index=0)
        inputs.update(Edge=(data, ''), Seed=(data, 'A'))
    more = []
    for key in outputs:
        output = unreal.CustomOutput()
        output.set_editor_property('output_name', key)
        output.set_editor_property('output_type', FLOAT.get(key, KINDS.CMOT_FLOAT3))
        more.append(output)
    look = custom(node, code, KINDS.CMOT_FLOAT3, more, **inputs)
    for key, target in (('', result), *((key, TARGETS[key]) for key in outputs)):
        if not mel.connect_material_property(look, key, getattr(unreal.MaterialProperty, f'MP_{target}')):
            raise RuntimeError(f'{name}: {key or "the result"} was not connected to {target}')
    if moved:
        def turned(vector, y):
            n = node(unreal.MaterialExpressionTransform, -1200, y, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                     transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
            if not mel.connect_material_expressions(node(unreal.MaterialExpressionConstant3Vector, -1400, y, constant=unreal.LinearColor(*vector, 0)), '', n, ''):
                raise RuntimeError(f'{name}: an axis was not connected')
            return n, ''
        offset = custom(node, moved, KINDS.CMOT_FLOAT3, L=(node(unreal.MaterialExpressionLocalPosition, -1200, 2700), ''), X=turned((1, 0, 0), 2800), Y=turned((0, 1, 0), 2900),
                        Z=turned((0, 0, 1), 3000), Place=makers['Place'](3100), Ground=makers['Ground'](3200))
        if not mel.connect_material_property(offset, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
            raise RuntimeError(f'{name}: the movement was not connected')
    errors = [str(e) for e in mel.recompile_material(mat) or ()]
    lib.save_loaded_asset(mat)
    if errors:
        raise RuntimeError(f'{name}: ' + ' | '.join(errors)[:900])
    return mat


def numbers(**values):
    return ''.join(f'const {"float3" if isinstance(v, tuple) else "float"} {k} = {"float3" + repr(v) if isinstance(v, tuple) else repr(float(v))};\n' for k, v in values.items())


# Like M_Water_Clear in build_surfaces.py, with two differences: the tint is black and not teal, and who looks down into it sees much deeper, but not who looks along it.
# So it stays a black mirror from the ledges, and from the tower one sees the lamps of the hall at its bottom, but far less bright than those above it. A lake of 12 m has to hide
# the floor, or the whirl seems to turn in the air
WATER = '''
const float3 Cam = Parameters.WorldPosition_CamRelative;
const float dist = length(Cam);
const float2 wx = ddx(Cam.xy), wy = ddy(Cam.xy);
const float2 wave1 = World.xy / 410.0 + float2(0.0031, 0.0017) * Time;
const float2 wave2 = float2(0.8 * World.x - 0.6 * World.y, 0.6 * World.x + 0.8 * World.y) / 690.0 - float2(0.0012, 0.0023) * Time;
float2 slope = Texture2DSampleGrad(Ripples, RipplesSampler, wave1, wx / 410.0, wy / 410.0).rg
             + Texture2DSampleGrad(Ripples, RipplesSampler, wave2, wx / 690.0, wy / 690.0).rg - 1.0;
slope *= 0.05 * saturate(1.15 - dist / 5000.0);
Normal = normalize(float3(slope, 1.0));
Rough = lerp(0.07, 0.16, saturate(dist / 6000.0));
const float thick = max(SceneZ - PixZ, 0.0) * dist / max(PixZ, 1.0);         // cm of water behind this pixel
Opacity = 1.0 - 0.75 * lerp(0.12, 1.0, saturate(1.6 * Parameters.CameraVector.z)) * lerp(1.0, 0.22, smoothstep(350.0, 1700.0, thick)) / (1.0 + thick / 700.0 + thick * thick / 1210000.0);
Shine = 0.34;
'''
# Three arms of foam on the ridges of swirl(), torn by noise that runs along them into the throat. The light of the hall below comes up through the middle.
# When the lake gets shallow, the whirl shrinks with it and is gone before the lid of the plug comes out of the water. `Alive` and `Share` are the same in both pieces of HLSL.
# Object position is the middle of the mesh, 140 below its origin. The outer edge of the mesh stays where it is, because it closes the hole in the lake
SHRINK = '''
const float deep = Place.z + 140.0 - Ground;
const float Alive = smoothstep(600.0, 900.0, deep);
const float Share = lerp(0.22, 1.0, smoothstep(650.0, 2300.0, deep));
'''
SHRUNK = SHRINK + '''
const float inside = saturate((835.0 - length(L.xy)) / 10.0);
const float3 go = L * (float3(Share, Share, Share * Alive) - 1.0) * inside;
return go.x * X + go.y * Y + go.z * Z;
'''
WHIRL = WATER + SHRINK + '''
const float3 bent = normalize(Parameters.TangentToWorld[2]);
Normal = normalize(float3(bent.xy * Alive + slope, bent.z));
const float2 q = Local.xy, qx = ddx(q), qy = ddy(q);
const float r = max(length(q), 20.0), u = r / 850.0, s = log(r / 46.0);
const float2 stepX = float2((q.x * qx.y - q.y * qx.x) / 6.2831853, dot(q, qx)) / (r * r);        // how the angle, in turns, and s change per pixel
const float2 stepY = float2((q.x * qy.y - q.y * qy.x) / 6.2831853, dot(q, qy)) / (r * r);
const float2 arm = float2(3.0 * atan2(q.y, q.x) / 6.2831853 + 1.19366 * s, 0.9 * s + 0.16 * Time);  // across the arms and along them
const float2 armX = float2(3.0 * stepX.x + 1.19366 * stepX.y, 0.9 * stepX.y), armY = float2(3.0 * stepY.x + 1.19366 * stepY.y, 0.9 * stepY.y);
const float n1 = Texture2DSampleGrad(Clouds, CloudsSampler, arm, armX, armY).r;
const float n2 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(4.0, 3.0) * arm + 0.37, float2(4.0, 3.0) * armX, float2(4.0, 3.0) * armY).g;
const float ring = Alive * smoothstep(0.05, 0.18, u) * (1.0 - smoothstep(0.70, 0.96, u + 0.5 * (n1 - 0.5))) * saturate(25.0 * (0.955 - u));
const float foam = ring * saturate(smoothstep(-0.2, 0.9, cos(6.2831853 * arm.x) + 2.4 * (n1 - 0.5)) * lerp(0.35, 1.15, smoothstep(0.30, 0.65, n2)) + 0.3 * smoothstep(0.54, 0.68, n2));
const float throat = Alive * pow(saturate(1.0 - u / 0.55), 1.6);
const float shown = saturate(1.0 - abs(Place.x - Middle) / Show);
Rough = lerp(Rough, 0.85, foam);
Glow = foam * FoamGlow + throat * lerp(0.7, 1.3, n1) * ThroatGlow;
Opacity = shown * max(Opacity, foam);
return lerp(Tint, float3(0.28, 0.30, 0.31), foam);
'''
# Water that falls from an edge. A point of the pattern keeps the time at which it left the edge, so it falls as fast as water does. What lies below the origin is under water.
# Thin threads that tear into dashes on their way down, measured in cm of the map: the mesh is scaled in Y, and noise as wide as that looks like a cloth with holes.
# When less comes, some of them end first. The part in front of x 3 is the mist at the foot, thickest where one looks straight through it
FALL = '''
const float dist = length(Parameters.WorldPosition_CamRelative);
const float3 Front = normalize(Parameters.TangentToWorld[2]);
const float foot = World.z - Local.z;
const float flow = saturate((foot - Edge.y) / Edge.z);
const float open = saturate((Edge.x - foot) / 300.0);       // as long as the edge itself is under water nothing falls
const float across = dot(World.xy - Place.xy, float2(-Front.y, Front.x));
const float2 side = float2(ddx(across), ddy(across)), sink = float2(ddx(World.z), ddy(World.z));
BRANCH if (Local.x > 3.0)
{
    const float2 drift = float2((World.x + World.y) / 700.0 + Seed, World.z / 520.0 - 0.05 * Time);
    const float puff = 0.45 + 1.1 * Texture2DSampleBias(Clouds, CloudsSampler, drift, 1.0).r;
    const float low = saturate(Local.z / 110.0);        // soft where it meets the water, or from above it is an egg
    return Color * 0.75 * saturate(1.45 - 1.5 * abs(Parameters.CameraVector.z)) * pow(saturate(dot(Front, Parameters.CameraVector)), 2.6) * puff * puff * low * low * saturate(1.6 - Local.z / 170.0) * flow * open
        * saturate((SceneZ - PixZ) / 160.0) * exp(-dist / 9000.0) * saturate((dist - 350.0) / 500.0);
}
const float below = max(Edge.x - World.z, 0.0);
const float since = sqrt(below / 490.0), change = 1.0 / (980.0 * max(since, 0.05));
const float2 down = sink * change;      // when z falls, `since` grows and the pattern is older
const float left = Time - since, t = saturate(below / 1800.0);
const float n1 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 420.0 + Seed, 0.16 * left), float2(side.x / 420.0, 0.16 * down.x), float2(side.y / 420.0, 0.16 * down.y)).r;
const float n2 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 70.0 + 3.1 * Seed + 0.35 * n1, 0.30 * left), float2(side.x / 70.0, 0.30 * down.x), float2(side.y / 70.0, 0.30 * down.y)).g;
const float n3 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 46.0 + Seed, 2.1 * left), float2(side.x / 46.0, 2.1 * down.x), float2(side.y / 46.0, 2.1 * down.y)).r;
const float n4 = Texture2DSampleGrad(Clouds, CloudsSampler, float2(across / 210.0 + Seed + 0.5, 0.9 * left), float2(side.x / 210.0, 0.9 * down.x), float2(side.y / 210.0, 0.9 * down.y)).g;
const float rim = smoothstep(0.0, 0.7, 1.0 - abs(Local.y) / (100.0 * lerp(0.72, 1.0, sqrt(t))) + 0.8 * (n1 - 0.5));      // wider the deeper it has fallen
const float least = lerp(0.45, 0.40, t) + 0.25 * (1.0 - flow);
const float threads = smoothstep(least, least + 0.26, 0.5 * n1 + 0.5 * n2);
const float torn = lerp(1.0, 1.9 * smoothstep(0.40, 0.70, 0.6 * n3 + 0.4 * n4), smoothstep(0.05, 0.6, t));
const float there = saturate(below / 60.0) * saturate(Local.z / 8.0) * saturate(4.0 * flow);
return Color * (0.95 * threads * torn + 0.05 * t) * rim * there * lerp(0.95, 0.75, t) * (1.0 + 0.8 * exp(-max(Local.z, 0.0) / 50.0))
    * exp(-dist / 9000.0) * saturate((dist - 60.0) / 150.0);
'''
# What a lamp does to the wall behind it, without a light: as bright as a point near a wall would make it, drawn out along the lamp. From the side it is nothing.
# The lake is drawn over it, so what lies under water is dim. `deep`: and dimmer still for somebody who looks along the lake, or it would shine through its mirror
GLOW = '''
const float dist = length(Parameters.WorldPosition_CamRelative);
const float2 away = float2(max(abs(Local.y) - 80.0, 0.0), Local.z + 15.0) / 85.0;
const float2 rest = saturate(1.0 - Local.yz * Local.yz / float2(430.0 * 430.0, 390.0 * 390.0));
const float up = Parameters.CameraVector.z;
const float deep = lerp(1.0, lerp(0.12, 1.0, saturate(1.8 * up)), saturate(8.0 * up));
const float worn = Texture2DSample(Clouds, CloudsSampler, World.xy / 900.0 + float2(0.0, World.z / 700.0)).r;
return Color * pow(1.0 + dot(away, away), -1.5) * rest.x * rest.y * lerp(0.6, 1.4, worn) * deep * saturate((dist - 120.0) / 300.0);
'''
# A puddle: black water in the middle, then a film that only makes the floor dark, then nothing. Its outline is noise in the map, so it is as fine in a stretched one
POOL = '''
const float3 Cam = Parameters.WorldPosition_CamRelative;
const float dist = length(Cam);
const float2 w = World.xy;
const float r = length(Local.xy);
const float n1 = Texture2DSample(Clouds, CloudsSampler, w / 610.0 + 0.17).r;
const float n2 = Texture2DSample(Clouds, CloudsSampler, float2(w.y, -w.x) / 170.0).g;
const float n3 = Texture2DSample(Clouds, CloudsSampler, w / 47.0).b;
const float fill = (1.0 - r / 112.0 + 0.95 * (n1 - 0.5) + 0.42 * (n2 - 0.5) + 0.10 * (n3 - 0.5)) * 1.0;
const float rim = saturate((162.0 - r) / 30.0);
const float water = smoothstep(0.03, 0.12, fill) * rim;
const float wet = smoothstep(-0.34, 0.06, fill + 0.10 * (n3 - 0.5)) * rim;
const float2 wave = w / 260.0 + float2(0.004, 0.0025) * Time;
const float2 slope = 0.05 * (Texture2DSample(Ripples, RipplesSampler, wave).rg + Texture2DSample(Ripples, RipplesSampler, float2(-w.y, w.x) / 390.0 - 0.003 * Time).rg - 1.0);
// The water stands a little higher than the wet floor around it, its edge catches the light
const float2 away = normalize(Local.xy + 0.001);
Normal = normalize(float3(slope * water, 1.0));
Rough = lerp(0.42, 0.06, water);
Shine = lerp(0.35, 0.5, water);
Opacity = max(0.62 * wet, 0.93 * water);
return lerp(float3(0.010, 0.0095, 0.009), float3(0.0016, 0.0018, 0.0020), water);
'''
# Mud that dried on a wall up to where the water stood. The edge fades and is torn, it has flaked off in places, and the levels at which the water rested are drawn on it
STAIN = '''
const float3 Front = normalize(Parameters.TangentToWorld[2]);
const float3 T = normalize(float3(-Front.y, Front.x, 0.0));
const float along = dot(World, T), z = Local.z;
const float n1 = Texture2DSample(Clouds, CloudsSampler, float2(along / 730.0, 0.3)).r;
const float n2 = Texture2DSample(Clouds, CloudsSampler, float2(along / 190.0, World.z / 260.0)).g;
const float n3 = Texture2DSample(Clouds, CloudsSampler, float2(along / 61.0, World.z / 105.0)).b;
const float run = Texture2DSample(Clouds, CloudsSampler, float2(along / 37.0, World.z / 1500.0)).r;
const float top = 186.0 + 70.0 * (n1 - 0.5) + 60.0 * (run - 0.5) + 34.0 * (n2 - 0.5);
float body = smoothstep(top + 10.0, top - 62.0, z + 40.0 * (n3 - 0.5));
const float flaked = smoothstep(0.30, 0.52, 0.55 * n2 + 0.45 * n3 + 0.30 * saturate(1.0 - z / 90.0));
body *= lerp(0.35, 1.0, flaked) * lerp(0.72, 1.0, saturate(1.2 - z / 150.0));
const float line1 = exp(-pow((z - top + 46.0 + 5.0 * (n2 - 0.5)) / 2.2, 2.0)), line2 = exp(-pow((z - top + 92.0 + 8.0 * (n2 - 0.5)) / 3.4, 2.0));
const float dark = saturate(0.8 * line1 + 0.6 * line2 + 0.9 * saturate(0.9 - z / 75.0));
Normal = Front;
Rough = lerp(0.95, 0.62, dark);
Shine = 0.25;
Opacity = 0.88 * body * saturate((240.0 - abs(Local.y)) / 9.0);
return lerp(float3(0.047, 0.041, 0.033), float3(0.020, 0.0185, 0.0165), dark) * lerp(0.8, 1.2, n3);
'''
# The lines of the lake where they are not in the material of the wall, on a band of their own
CRUST = '''
const float3 Front = normalize(Parameters.TangentToWorld[2]);
const float pixel = 2.0 * length(Parameters.WorldPosition_CamRelative) * ResolvedView.ViewSizeAndInvSize.z / ResolvedView.ViewToClip[0][0];
const float3 T = normalize(float3(-Front.y, Front.x, 0.0001)), px = ddx(Parameters.WorldPosition_CamRelative), py = ddy(Parameters.WorldPosition_CamRelative);
const float2 p = float2(atan2(Local.y, Local.x) * length(Local.xy), -World.z);          // around its axis, with a seam at -X
const float2 dx = float2(dot(px, T), -px.z), dy = float2(dot(py, T), -py.z);
''' + wall_lib.lake_lines(100.0 * strata.PLACES['cistern']['at'][2]) + '''
Normal = Front;
Rough = 0.90;
Shine = 0.25;
Opacity = 0.62 * chalk;
return float3(0.250, 0.260, 0.230) * lerp(0.8, 1.15, Texture2DSampleGrad(Clouds, CloudsSampler, p / 47.0, dx / 47.0, dy / 47.0).r);
'''
# Things that lay in the lake for years: mud on everything that faces up, wet dark wood or iron below it
SILTED = '''
const float3 Front = normalize(Parameters.TangentToWorld[2]);
const float2 p = abs(Front.z) > 0.6 ? World.xy : float2(World.x + World.y, World.z);
const float n1 = Texture2DSample(Clouds, CloudsSampler, p / 95.0).r, n2 = Texture2DSample(Clouds, CloudsSampler, p / 23.0 + 0.4).g;
const float mud = saturate(0.42 + 0.55 * Front.z + 1.5 * (n1 - 0.5) + 0.7 * (n2 - 0.5));
Normal = Front;
Rough = lerp(0.48, 0.95, mud);
Shine = lerp(0.35, 0.2, mud);
return lerp(float3(0.017, 0.0135, 0.0105), float3(0.054, 0.047, 0.038), mud) * lerp(0.75, 1.25, n2);
'''
# The window of the standing pipe. Local.z tells what is behind it: water that stands, then water that falls as fast as it can, then the empty pipe with a few drops
GAUGE = '''
const float s = Local.z, y = Local.y / 7.5;
const float curved = sqrt(saturate(1.0 - 0.92 * y * y));
const float slow = Texture2DSample(Clouds, CloudsSampler, float2(Local.y / 40.0, s / 90.0 + 0.03 * Time)).r;
const float n1 = Texture2DSample(Clouds, CloudsSampler, float2(Local.y / 30.0 + 0.05 * sin(3.0 * Time), (s + 520.0 * Time) / 150.0)).r;
const float n2 = Texture2DSample(Clouds, CloudsSampler, float2(Local.y / 11.0, (s + 640.0 * Time) / 85.0)).g;
const float n3 = Texture2DSample(Clouds, CloudsSampler, float2(Local.y / 9.0 + 0.3, (s + 95.0 * Time) / 60.0)).b;
const float falls = smoothstep(196.0, 232.0, s + 26.0 * (n1 - 0.5)), dry = smoothstep(455.0, 540.0, s + 60.0 * (n2 - 0.5));
const float3 still = Still * (0.55 + 0.9 * slow) + Still * 2.2 * smoothstep(0.66, 0.72, Texture2DSample(Clouds, CloudsSampler, float2(Local.y / 13.0, (s - 34.0 * Time) / 19.0)).g);
const float3 rush = Foam * (0.18 + 1.25 * smoothstep(0.34, 0.68, 0.5 * n1 + 0.5 * n2));
const float3 left = Still * 0.16 + Foam * 0.35 * smoothstep(0.60, 0.70, n3);
return lerp(lerp(still, rush, falls), left, dry) * curved;
'''
ROD = '''
const float band = step(0.5, frac(Local.z / 100.0)), edge = abs(frac(Local.z / 50.0 + 0.5) - 0.5) * 50.0;
const float n = Texture2DSample(Clouds, CloudsSampler, float2(World.x + World.y, Local.z) / 34.0).r;
const float worn = smoothstep(0.56, 0.64, n);
Normal = normalize(Parameters.TangentToWorld[2]);
Rough = lerp(0.45, 0.7, worn);
Shine = 0.4;
return lerp(lerp(float3(0.30, 0.30, 0.275), float3(0.17, 0.020, 0.012), band), float3(0.035, 0.026, 0.020), max(worn, step(edge, 0.7)));
'''
# Mud. On floors it knows where the puddles are: `Level` gives them 16 % of the hall, checked by counting. Around them it is wet and dark, everything else is dull.
# Below each fall the ground is wet, with a puddle in the middle. Same directions and widths as in place_cistern.py
FALLS = ((219, 1.9), (236, 0.9), (207.5, 1.2), (248, 2.4), (262.5, 1.0), (193, 1.7), (176, 0.8), (281, 1.5), (303, 2.1), (156, 1.3), (327, 0.9), (24, 1.8), (68, 1.1))
SPLASH = ', '.join('float3({:.1f}, {:.1f}, {:.1f})'.format(4240 * math.cos(math.radians(a)), 4240 * math.sin(math.radians(a)), 250 + 90 * wide) for a, wide in FALLS)
MUD = '''
const float3 Cam = Parameters.WorldPosition_CamRelative;
const float dist = length(Cam);
const float3 Front = normalize(Parameters.TangentToWorld[2]);
const float2 p = Walls > 0.0 ? float2(Local.y + 977.0 * Instance, Local.x - Local.z) : Local.xy;
const float3 n = Texture2DSample(Clouds, CloudsSampler, p / 1900.0).rgb;
const float3 m = Texture2DSample(Clouds, CloudsSampler, float2(p.y, -p.x) / 430.0 + 0.31).rgb;
float wet, pool = 0.0, stone = 0.0;
if (Walls > 0.0) wet = saturate(1.15 - Local.z / 170.0 + 1.6 * (m.r - 0.5));
else
{
    float h = sin(p.x / 610.0 + 1.7 * sin(p.y / 890.0 + 0.6)) + sin(p.y / 730.0 + 1.9 * sin(p.x / 1030.0 + 2.1)) + 0.5 * sin((p.x + p.y) / 310.0 + 1.3 * sin((p.x - p.y) / 470.0));
    h += 1.3 * (m.r - 0.5) + 0.5 * (m.b - 0.5);
    float spill = 0.0;
    const float reach = length(p);
    if (reach > 3600.0 && reach < 4900.0)
    {
        const float3 Falls[COUNT] = { SPLASH };
        for (int i = 0; i < COUNT; i++) spill = max(spill, 1.0 - length(p - Falls[i].xy) / Falls[i].z);
        spill += (spill > 0.0 ? 1.0 : 0.0) * (0.7 * (m.r - 0.5) + 0.4 * (n.b - 0.5));
    }
    const float soft = clamp(1.5 * fwidth(h), 0.05, 0.5);       // from far away the edges of the puddles are as fine as a pixel
    wet = max(smoothstep(Level - 0.9, Level, h), smoothstep(0.0, 0.30, spill));
    pool = max(smoothstep(Level - 0.5 * soft, Level + 0.5 * soft, h), smoothstep(0.40, 0.40 + 0.5 * soft, spill));
    stone = smoothstep(0.54, 0.62, 0.6 * n.g + 0.4 * m.g) * (1.0 - pool);
}
const float close = saturate((1100.0 - dist) / 700.0);
const float3 t = UnpackNormalMap(Texture2DSample(Relief, ReliefSampler, p / 310.0)).xyz;
const float3 d = 2.0 * Texture2DSample(Detail, DetailSampler, p / 60.0).rgb - 1.0;
const float3 T = normalize(abs(Front.z) > 0.8 ? float3(1.0, 0.0, 0.0) : float3(-Front.y, Front.x, 0.0));
const float2 bump = (1.1 * t.xy + 0.6 * close * d.xy) * (1.0 - pool) * lerp(1.0, 0.5, stone);
Normal = normalize(Front + T * bump.x + cross(Front, T) * bump.y);
float3 color = lerp(float3(0.092, 0.083, 0.070), float3(0.050, 0.052, 0.053), stone) * lerp(0.60, 1.35, 0.5 * (n.r + m.g)) * (1.0 + 0.15 * close * d.z);
color = lerp(color * lerp(1.0, 0.45, wet) * (Walls > 0.0 ? 0.62 : 1.0), float3(0.0010, 0.0011, 0.0013), pool);          // black: a lamp right above it turned it into a grey plate
Rough = lerp(lerp(lerp(0.94, 0.60, stone), 0.50, 0.8 * wet), 0.06, pool);
Shine = lerp(lerp(0.20, 0.40, max(stone, wet)), 0.5, pool);
return color;
'''.replace('SPLASH', SPLASH).replace('COUNT', str(len(FALLS)))

SURFACE = dict(tangent_space_normal=False)
BEFORE = unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF
CLEAR = dict(SURFACE, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_pass=BEFORE, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
ADDED = dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, translucency_pass=BEFORE, use_translucency_vertex_fog=False)
BLACK = (0.0045, 0.0048, 0.0052)

# What the lake mirrors: the lamps of the hall, painted around the axis once (T_Cistern_Mirror). Its material follows the mirrored ray to the round wall and looks up what is there,
# so the image is in the right place for each eye and for every level of the water. Lamps that come on when the water has sunk past them need no switch: before that, no ray
# reaches them. (direction, height, half its length or minus that for upright ones, warm). Same numbers as in place_cistern.py. Left out: what a button switches on
MIRROR_TOP, MIRROR_HIGH, WALL_AT, ARCH_AT, ARCH_TOP = 2000.0, 6100.0, 5945.0, 4440.0, -2300.0
MIRRORED = [(a, 288, 80, 1) for a in (192, 244.4, 212, 222, 165, 152, 142)] + [(131.5, 218, 80, 1), (330.6, -562, 80, 1), (258.3, 288, 80, 0), (225, 352, 105, 0)]
MIRRORED += [(a, -212, 80, 0) for a in (121, 77.4, 26, 356, 101, 90, 66, 58.5, 12)] + [(a, -912, 80, 0) for a in (306, 277, 316, 293, 256)] + [(236.9, -1395, 80, 0)]
MIRRORED += [(a, -1879, 80, 0) for a in (199, 222, 211, 185, 158)] + [(15 * k + 7.5, 1110, 110, 0) for k in range(24)]
MIRRORED += [(a, z, 110, 0) for a, z in ((220.3, -1289), (250.5, -1331), (213.6, -1385), (258.6, -1448), (205.4, -1513), (264.3, -1578), (184.6, -1642), (275.1, -1707), (189.3, -1772),
                                         (280.8, -1837), (176.9, -1902), (290.1, -1966))]
MIRRORED += [(a, -2406, 110, 0) for a in (225, 210, 240, 195, 255, 270, 180, 165, 300, 120, 330, 90, 345, 15, 60, 45)]
MIRRORED += [(15 * k + 7.5, -3460, -100, 0) for k in (0, 5, 8, 12, 17, 20, 14, 18, 10, 22, 3, 6)]
build_textures.build('T_Cistern_Mirror', 2048, f'''
static const int Count = {len(MIRRORED)};
static const float4 Lamps[{len(MIRRORED)}] = {{ {', '.join('float4({:.1f}, {:.1f}, {:.1f}, {:.1f})'.format(*map(float, lamp)) for lamp in MIRRORED)} }};
''', f'''
// Upper half: as still water shows them. Lower half: drawn out in height by small waves. R: cold, G: warm. The root of it, or 8 bits would show steps
const bool drawn = UV.y > 0.5;
const float z = {MIRROR_TOP} - {MIRROR_HIGH} * (drawn ? 2.0 * UV.y - 1.0 : 2.0 * UV.y);
float2 sum = 0.0;
for (int i = 0; i < Count; i++)
{{
    const float4 lamp = Lamps[i];
    const bool arch = lamp.y < {ARCH_TOP};
    if (arch != (z < {ARCH_TOP})) continue;
    const float side = abs((frac(UV.x - lamp.x / 360.0 + 0.5) - 0.5) * 6.2831853 * (arch ? {ARCH_AT} : {WALL_AT}));
    const float up = abs(z - lamp.y);
    const float2 size = lamp.z > 0.0 ? float2(lamp.z, 6.0) : float2(9.0, -lamp.z);
    const float2 off = max(float2(side, up) - size, 0.0);
    float there;
    if (drawn) there = exp(-off.y / 280.0) * exp(-pow(off.x / (40.0 + 0.10 * up), 2.0));
    else there = saturate(1.0 - off.x / 18.0) * saturate(1.0 - off.y / 6.0) + 0.03 * pow(1.0 + dot(off, off) / 7225.0, -1.5);
    sum += there * (lamp.w > 0.5 ? float2(0.0, 1.0) : float2(1.0, 0.0));
}}
return float3(sqrt(saturate(sum)), 0.0);
''')
MIDDLE = strata.to_map('cistern', 7000, 0, 0)
LAKE_CODE = WATER + '''
const float2 hall = World.xy - Hall.xy;
const float height = World.z - Hall.z;
// How strongly the open plug pulls. The surface only gets that low when it is open
const float pull = smoothstep(10.0, 260.0, Rest - height);

// --- The lamps in the mirror
const float3 ray = reflect(-Parameters.CameraVector, Normal);
const float along = max(length(ray.xy), 0.03);
const float2 way = ray.xy / along;
const float climb = max(ray.z, 0.0) / along;
const float b = dot(hall, way), aside = dot(hall, hall) - b * b;
float run = sqrt(max(WALL * WALL - aside, 0.0)) - b;
float z = height + climb * run;
if (height < ARCH_TOP)          // the arches stand in front of the wall
{
    const float near = sqrt(max(ARCH * ARCH - aside, 0.0)) - b;
    if (near > 0.0 && height + climb * near < ARCH_TOP) { run = near; z = height + climb * near; }
}
const float2 hit = hall + way * run;
const float tower = b < 0.0 ? smoothstep(415.0, 455.0, sqrt(max(aside, 0.0))) : 1.0;
const float turn = atan2(hit.y, hit.x) / 6.2831853;
const float v = 0.5 * clamp((MIRROR_TOP - z) / MIRROR_HIGH, 0.01, 0.99);
const float level = clamp(log2((dist + run) * 0.0008 / 6.0), 0.0, 4.0);
const float2 still = pow(Texture2DSampleLevel(Mirror, MirrorSampler, float2(turn, v), level).rg, 2.0);
const float2 drawn = pow(Texture2DSampleLevel(Mirror, MirrorSampler, float2(turn, v + 0.5), level).rg, 2.0);
const float restless = saturate(dist / 3000.0 + 0.6 * pull);
const float2 seen = lerp(still, DRAWN * drawn * saturate(0.8 + 14.0 * dot(slope, way)), restless);
const float fresnel = 0.02 + 0.98 * pow(1.0 - saturate(Parameters.CameraVector.z), 5.0);
const float3 mirrored = (seen.x * float3(9.0, 11.0, 13.0) + seen.y * float3(13.0, 7.4, 3.2)) * fresnel * tower * smoothstep(MIRROR_TOP, MIRROR_TOP - 250.0, z);

// --- Threads of foam that are drawn into the whirl, slower the further out they are, and a line of foam where the water leaves the wall
float foam = 0.0;
BRANCH if (pull > 0.0)
{
    const float2 q = World.xy - Hall.xy - SINK, qx = ddx(q), qy = ddy(q);
    const float r = max(length(q), 60.0), s = log(r / 46.0), wide = r * r / 722500.0;
    const float2 stepX = float2((q.x * qx.y - q.y * qx.x) / 6.2831853, dot(q, qx)) / (r * r);        // how the angle, in turns, and s change per pixel
    const float2 stepY = float2((q.x * qy.y - q.y * qy.x) / 6.2831853, dot(q, qy)) / (r * r);
    const float2 arm = float2(18.0 * atan2(q.y, q.x) / 6.2831853 + 7.16 * s, 0.4 * wide + 0.14 * Time);
    const float2 armX = float2(18.0 * stepX.x + 7.16 * stepX.y, 0.8 * wide * stepX.y), armY = float2(18.0 * stepY.x + 7.16 * stepY.y, 0.8 * wide * stepY.y);
    const float n1 = Texture2DSampleGrad(Clouds, CloudsSampler, arm, armX, armY).g;
    const float n2 = Texture2DSampleGrad(Clouds, CloudsSampler, World.xy / 520.0 + 0.004 * Time, wx / 520.0, wy / 520.0).r;
    const float2 patch = float2(3.0 * atan2(q.y, q.x) / 6.2831853 + 1.20 * s, 0.35 * s + 0.030 * Time);        // they come in drifts, with open water in between
    const float n3 = Texture2DSampleGrad(Clouds, CloudsSampler, patch, float2(3.0 * stepX.x + 1.20 * stepX.y, 0.35 * stepX.y), float2(3.0 * stepY.x + 1.20 * stepY.y, 0.35 * stepY.y)).r;
    const float drift = smoothstep(0.38, 0.66, n3);
    foam = 0.75 * exp(-max(r - 850.0, 0.0) / 1300.0) * lerp(0.10, 1.0, drift) * smoothstep(0.54, 0.86, n1 + 0.45 * (n2 - 0.5) + 0.10 * drift);
    const float edge = length(hall);
    foam = max(foam, 0.7 * smoothstep(5780.0, 5960.0, edge + 260.0 * (n2 - 0.5)) * smoothstep(0.35, 0.60, n2));
    foam *= pull;
}
Rough = lerp(Rough, 0.85, foam);
Opacity = max(Opacity, foam);
Glow = (mirrored * (1.0 - foam) + foam * FoamGlow) / max(Opacity, 0.15);
return lerp(Tint, float3(0.28, 0.30, 0.31), foam);
'''
water = hlsl_material('M_Cistern_Lake', numbers(Tint=BLACK, FoamGlow=(0.036, 0.042, 0.047), Hall=MIDDLE, Rest=-1260.0, WALL=WALL_AT, ARCH=ARCH_AT, ARCH_TOP=ARCH_TOP,
                                                  MIRROR_TOP=MIRROR_TOP, MIRROR_HIGH=MIRROR_HIGH, DRAWN=0.03) + LAKE_CODE.replace('SINK', 'float2{}'.format(SINK)),
                      'BASE_COLOR', ('Normal', 'Rough', 'Opacity', 'Shine', 'Glow'), **CLEAR)
whirl = hlsl_material('M_Cistern_Whirl', numbers(Tint=BLACK, Show=SHOW, FoamGlow=(0.105, 0.118, 0.128), ThroatGlow=(0.16, 0.20, 0.23)) + WHIRL, 'BASE_COLOR',
                      ('Normal', 'Rough', 'Opacity', 'Shine', 'Glow'), moved=SHRUNK, **CLEAR)
veil = hlsl_material('M_Cistern_Fall', numbers(Color=(0.125, 0.141, 0.154)) + FALL, 'EMISSIVE_COLOR', two_sided=True, **ADDED)
glow = hlsl_material('M_Cistern_Glow', numbers(Color=(0.30, 0.345, 0.385)) + GLOW, 'EMISSIVE_COLOR', **ADDED)
glow_warm = hlsl_material('M_Cistern_Glow_Warm', numbers(Color=(0.42, 0.25, 0.115)) + GLOW, 'EMISSIVE_COLOR', **ADDED)
mud = hlsl_material('M_Cistern_Mud', numbers(Walls=0, Level=1.09) + MUD, 'BASE_COLOR', ('Normal', 'Rough', 'Shine'), **SURFACE)
silt = hlsl_material('M_Cistern_Silt', numbers(Walls=1, Level=1.09) + MUD, 'BASE_COLOR', ('Normal', 'Rough', 'Shine'), **SURFACE)
crust = hlsl_material('M_Cistern_Crust', CRUST, 'BASE_COLOR', ('Normal', 'Rough', 'Opacity', 'Shine'), **CLEAR)        # lime, the same lines as in M_Plaster_Lake
puddle = hlsl_material('M_Cistern_Pool', POOL, 'BASE_COLOR', ('Normal', 'Rough', 'Opacity', 'Shine'), **CLEAR)
stain = hlsl_material('M_Cistern_Stain', STAIN, 'BASE_COLOR', ('Normal', 'Rough', 'Opacity', 'Shine'), **CLEAR)
silted = hlsl_material('M_Cistern_Silted', SILTED, 'BASE_COLOR', ('Normal', 'Rough', 'Shine'), **SURFACE)
gauge_water = hlsl_material('M_Cistern_Gauge', numbers(Still=(0.012, 0.019, 0.022), Foam=(0.19, 0.215, 0.235)) + GAUGE, 'EMISSIVE_COLOR', shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
rod_paint = hlsl_material('M_Cistern_Rod', ROD, 'BASE_COLOR', ('Normal', 'Rough', 'Shine'), **SURFACE)


def hoop(s, r0, r1, z0, z1, steps=36, bevel=1.5, **more):
    """A closed ring around the axis."""
    return s.loft(axis(r1).stations(0, 360, steps), rect(r0, r1, z0, z1), bevel, caps=(False, False), **more)


# --- The dome ----------------------------------------------------------------------

def plate():
    """A new piece for the dome, 8 m long (X) and 4 wide, that hangs from the crane: a sheet with a frame and ribs on both sides, and two eyes for the ropes at its upper end (+X)"""
    s = Shape().box(0, 0, 0, 790, 390, 8, size=400)
    for y in (-192, 192):
        s.box(0, y, 0, 800, 18, 52, bevel=1.5, size=60)
    for x in (-391, 391):
        s.box(x, 0, 0, 18, 366, 52, bevel=1.5, size=60)
    for x in (-196, 0, 196):
        s.box(x, 0, 0, 14, 366, 40, bevel=1.5, size=40)
    s.box(0, 0, 0, 764, 12, 34, bevel=1.5, size=34)
    for y in (-170, 170):
        s.box(412, y, 0, 36, 40, 7, bevel=1.5, size=30).tube(428, y, 0, 13, 14, 12, size=14)
    return s


def dome(lean=None):
    """Built like dome() in build_kit_round.py, with ribs that can be read from 60 m away. Nowhere steeper than 44 degrees, so the texture keeps its direction.
    `lean`: leaves half of a hole in the piece, at the side of the smaller (-1) or larger angles (1)."""
    high = BIG * rp.DOME
    ball = (BIG * BIG + high * high) / (2 * high)
    low, steep, bands = high - ball, math.degrees(math.asin(BIG / ball)), 16
    around = axis(BIG, x=BIG)

    def turn(share):
        return math.degrees(math.asin(share * BIG / ball))

    def inner(angle, off=0.0):
        return (ball - off) * math.sin(math.radians(angle)), low + (ball - off) * math.cos(math.radians(angle))

    def shell(n):
        edge = math.degrees(math.asin(BIG / (ball + 60)))
        return [(BIG + 100, 0), (BIG + 100, 40)] + [inner(edge * (1 - i / n), -60) for i in range(n + 1)] + [inner(steep * i / n) for i in range(n + 1)]

    def build(out, error):
        n = bands if error < 4 else bands // 2 if error < 30 else 4
        points = shell(n)
        loft_faces(out, around.stations(180 - HALF, 180 + HALF, rp.FACETS[60])(error), lambda t: points, 0, (), range(2 + n + 1, 2 + 2 * n + 1))
    s = Round()
    if lean is None:
        s.part(ALWAYS, build)
    else:
        broken(s, lean, around, inner, steep, math.degrees(math.asin(BIG / (ball + 60))), turn)
    upwards = Curve(ball, (0.0, 0.0, low), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), -1, up=(0.0, 1.0, 0.0))
    for side in (-1, 1):                    # half a rib at each side
        with s.at(x=BIG, yaw=side * HALF):
            s.loft(upwards.stations(steep, turn(0.16), bands), rect(-3, 62, *sorted((0, side * 44))), 0, {LEFT, BELOW if side > 0 else ABOVE}, caps=(False, False), size=62)
            s.loft(upwards.stations(steep, turn(0.16), bands), rect(-3, 78, *sorted((0, side * 16))), 0, {LEFT, BELOW if side > 0 else ABOVE}, caps=(False, False), size=30)
    with s.at(x=BIG):                       # a thinner one in the middle, only where the ribs are far apart
        s.loft(upwards.stations(steep, turn(0.44 if lean is None else 0.93), bands // 2), rect(-3, 34, -18, 18), 0, {LEFT}, caps=(False, lean is not None), size=34)
    for share, wide, deep in ((0.16, 40, 70), (0.44, 30, 52), (0.72, 30, 52)):
        r, z = inner(turn(share))
        s.loft(around.stations(180 - HALF, 180 + HALF, rp.FACETS[60]), rect(r - wide, r + wide, z - deep, z + 30), 2.5, {ABOVE}, caps=('edge', 'edge'), size=50)
    s.loft(around.stations(180 - HALF, 180 + HALF, rp.FACETS[60]), rect(BIG - 90, BIG + 2, 4, 96), 3, {RIGHT}, caps=('edge', 'edge'), size=60)
    s.loft(around.stations(180 - HALF, 180 + HALF, rp.FACETS[60]), rect(BIG - 60, BIG + 2, 95, 150), 3, {RIGHT}, caps=('edge', 'edge'), size=40)
    for first, last, split in ((0.755, 0.955, True), (0.475, 0.69, True), (0.21, 0.41, False))[0 if lean is None else 2:]:         # raised fields between the ribs
        a, b, steps = turn(first), turn(last), 5
        points = [inner(a + (b - a) * i / steps, 14) for i in range(steps + 1)]
        back = [inner(b + (a - b) * i / steps, -3) for i in range(steps + 1)]
        inset = HALF - math.degrees(80 / (first * BIG))
        gap = math.degrees(48 / (first * BIG))
        for low_angle, high_angle in (((-inset, -gap), (gap, inset)) if split else ((-inset, inset),)):
            s.loft(around.stations(180 + low_angle, 180 + high_angle, 5), points + back, 1.5, range(steps, 2 * steps + 1), range(1, steps), size=14)
    return s


def broken(s, lean, around, inner, steep, edge, turn):
    """The shell in two parts with a ragged hole between them, and the iron that stuck in it. `edge`: angle at which the outside of the shell ends."""
    r = random.Random(7 + lean)
    teeth = [[r.uniform(-0.022, 0.022) for _ in range(16)] for _ in range(2)]

    def cut(t, upper):
        """Where the hole ends, as a share of the radius of the lake. It is an ellipse around the rib between both pieces."""
        across = (1.0 - t if lean > 0 else t) / 0.93
        half = 0.215 * math.sqrt(max(1.0 - across * across, 0.0))
        i = min(int(t * 15), 14)
        tooth = teeth[upper][i] + (teeth[upper][i + 1] - teeth[upper][i]) * (t * 15 - i)
        return 0.69 + (-half + tooth if upper else half + 0.004 + max(tooth, -0.5 * half))

    def section(t, upper):
        stop, n = turn(cut(t, upper)), 7
        a = [steep + (stop - steep) * i / n for i in range(n + 1)] if not upper else [stop * (1 - i / n) for i in range(n + 1)]
        out = [min(v * edge / steep, edge) for v in a]
        if upper:
            return [inner(v, -60) for v in out] + [inner(v) for v in reversed(a)]
        return [(BIG + 100, 0), (BIG + 100, 40)] + [inner(v, -60) for v in out] + [inner(v) for v in reversed(a)]
    for upper in (0, 1):
        s.loft(around.stations(180 - HALF, 180 + HALF, 30), lambda t, upper=upper: section(t, upper), 0, caps=(False, False), size=ALWAYS)
    for k in range(13):                     # rods, bent down by what fell
        t, upper = min(max((k + r.uniform(0.1, 0.9)) / 13, 0.12 if lean < 0 else 0.0), 0.88 if lean > 0 else 1.0), k % 2
        a, long, sag = 180 - HALF + 2 * HALF * t, r.uniform(130, 330), r.uniform(0.2, 1.0)
        reach, z = inner(turn(cut(t, upper)), -30)
        x, y = BIG + reach * math.cos(math.radians(a)), reach * math.sin(math.radians(a))
        out = -1 if upper == 0 else 1       # into the hole
        points = [(x + out * long * q * math.cos(math.radians(a)), y + out * long * q * math.sin(math.radians(a)), z + (0.35 if upper == 0 else -0.35) * long * q - sag * long * q * q)
                  for q in (-0.25, 0.0, 0.35, 0.7, 1.0)]
        s.path(points, 3.2, 5, size=8)


# --- The tower -------------------------------------------------------------------------

DOOR = 21.0                                 # half the angle that the opening takes out of the shell


def shell(s, first, last, z0, z1, caps=(False, False), skip=()):
    s.loft(axis(TOWER_OUT).stations(first, last, max(1, round((last - first) / 10))), rect(TOWER_IN, TOWER_OUT, z0, z1), 0, skip, caps=caps, size=ALWAYS)


def ribs(s, z0, z1, angles):
    for a in angles:
        s.loft(axis(RIB).stations(a - 2.7, a + 2.7, 1), rect(TOWER_OUT - 8, RIB, z0, z1), 1.2, {LEFT}, size=16)


def tower():
    s = Round()
    for k in range(12):
        a, slit = 30.0 * k, k % 4 == 1
        if not slit:
            shell(s, a, a + 30, 0, PIECE)
            continue
        m = a + 15
        shell(s, a, m - 2.2, 0, PIECE, (False, True))
        shell(s, m + 2.2, a + 30, 0, PIECE, (True, False))
        shell(s, m - 2.2, m + 2.2, 0, 130)
        shell(s, m - 2.2, m + 2.2, 400, PIECE)
        for z in (118, 400):                # sill and lintel
            s.loft(axis(TOWER_OUT + 9).stations(m - 4, m + 4, 1), rect(TOWER_OUT - 6, TOWER_OUT + 9, z, z + 14), 1.2, {LEFT}, size=12)
    ribs(s, 0, PIECE, range(0, 360, 30))
    for z0, z1, r in ((0, 24, 428), (PIECE - 20, PIECE, 427)):
        hoop(s, TOWER_OUT - 6, r, z0, z1, size=8)
    for k in range(24):                     # bolts below the upper hoop
        with s.at(yaw=15 * k + 7.5):
            s.tube(TOWER_OUT + 1, 0, PIECE - 34, 3.0, 6, 6, pitch=90, size=5)
    return s, Hull().loft(axis(TOWER_OUT).stations(0, 360, 18), rect(TOWER_IN, 432, 0, PIECE))


def tower_door():
    s, high = Round(), 290
    shell(s, DOOR, 360 - DOOR, 0, high, (True, True))
    shell(s, 0, 360, high, PIECE)
    ribs(s, 0, PIECE, range(30, 360, 30))
    ribs(s, high + 14, PIECE, (0,))
    s.loft(axis(428).stations(DOOR + 2.5, 360 - DOOR - 2.5, 32), rect(TOWER_OUT - 6, 428, 0, 24), 1.5, {LEFT}, size=8)
    hoop(s, TOWER_OUT - 6, 427, PIECE - 20, PIECE, size=8)
    for side in (-1, 1):                    # frame
        s.span(TOWER_IN - 8, 448, side * 118, side * 162, 0, high, bevel=1.5, skip=('-z',), size=20)
        s.span(TOWER_IN + 20, 456, side * 128, side * 146, 0, high + 4, bevel=1.5, skip=('-z',), size=10)
    s.span(TOWER_IN - 8.7, 449, -161, 161, 284, 314, bevel=1.5, size=20)
    c = Hull().loft(axis(TOWER_OUT).stations(DOOR, 360 - DOOR, 16), rect(TOWER_IN, 432, 0, high))
    c.loft(axis(TOWER_OUT).stations(0, 360, 18), rect(TOWER_IN, 432, 284, PIECE))
    for side in (-1, 1):
        c.span(TOWER_IN - 8, 448, side * 118, side * 162, 0, high)
    return s, c


def cap():
    s = Round().lathe(0, 0, 0, [(330, 0), (470, 0), (470, 34), (446, 48), (446, 96), (300, 216), (132, 280), (132, 352), (60, 392), (0.1, 400)], 24, size=ALWAYS)
    for k in range(12):
        with s.at(yaw=30 * k):
            s.bar((452, 0, 92), (296, 0, 222), 16, 26, size=16, bevel=1.2)
            s.box(462, 0, 20, 26, 30, 30, bevel=1.2, size=12)
    for z in (292, 316, 340):
        s.lathe(0, 0, z, [(128, 0), (142, 0), (142, 8), (128, 8)], 24, size=10)
    return s, Hull().loft(axis(470).stations(0, 360, 12), rect(300, 470, 0, 96))


def balcony():
    """Its floor has a second layer that is set back, so its edge throws a shadow, and a groove shows where the plates meet."""
    s = Round()
    first, last = LOOK + 15, LOOK - 15 + 360        # the railing leaves out the lookout
    s.blocks(axis(BALCONY), 0, 360, 24, 2, rect(412, BALCONY, -24, 0), 1.5, {LEFT}, size=ALWAYS)
    hoop(s, 412, BALCONY - 16, -42, -23.4, 48, skip={LEFT, ABOVE}, size=18)
    s.loft(axis(BALCONY).stations(first, last, 44), rect(RAIL - 6, BALCONY - 1.6, -1, 11), 1.2, {BELOW}, size=10)          # curb
    for k in range(12):
        with s.at(yaw=30 * k + 15):
            s.loft(Line((0, -13, 0), (0, 13, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(414, -41), (690, -41), (690, -60), (474, -190), (414, -190)], 1.6, {4}, size=26)
            s.loft(Line((0, -20, 0), (0, 20, 0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)).stations(), [(414, -186), (444, -186), (444, -206), (414, -206)], 1.2, {3}, size=20)
    for h in (110, 74, 38):
        s.loft(axis(RAIL).stations(first, last, 44), rect(RAIL - 2.5, RAIL + 2.5, h - 5, h), 0.7)
    for k in range(24):
        if abs(15 * k + 7.5 - LOOK) > 15:
            with s.at(yaw=15 * k + 7.5):
                s.box(RAIL, 0, 55, 4.4, 4.4, 106, bevel=0.6, skip=('-z',))

    with s.at(yaw=LOOK):                    # the lookout. Its front half is bars
        s.span(688, 770, -ASIDE - 13, ASIDE + 13, -27, -0.8, bevel=1.5, size=ALWAYS)
        s.span(OUT - 8, OUT + 14, -ASIDE - 13, ASIDE + 13, -27, -0.8, bevel=1.5, size=22)
        for side in (-1, 1):
            s.span(766, OUT - 6, *sorted((side * (ASIDE - 9), side * (ASIDE + 13))), -26.6, -1.1, bevel=1.5, size=22)
        for i in range(24):
            y = -163 + 326 * i / 23
            s.span(766, OUT - 6, y - 2.6, y + 2.6, -8, -1.4, size=5.2)
        s.span(838, 846, -ASIDE + 8, ASIDE - 8, -16, -7.6, size=8)
        s.span(OUT - 6, OUT + 12, -ASIDE - 11, ASIDE + 11, -2, 11, bevel=1.2, size=10)
        for side in (-1, 1):
            s.span(692, OUT - 6.8, side * (ASIDE - 6), side * (ASIDE + 11), -2, 10.2, bevel=1.2, size=10)
            s.span(600, OUT + 4, side * 140, side * 164, -62, -26, bevel=1.5, skip=('+z',), size=24)
            s.bar((446, side * 120, -176), (850, side * 152, -56), 15, 15, size=15, bevel=1.2)
            s.span(RAIL * math.cos(math.radians(15)) - 1, OUT - 2.6, side * ASIDE - 2.5, side * ASIDE + 2.5, 105, 110, bevel=0.7)
            for x in (RAIL * math.cos(math.radians(15)), OUT):
                s.box(x, side * ASIDE, 55.6, 5.4, 5.4, 109, bevel=0.6, skip=('-z',))
            for h in (40, 74):
                s.path([(686, side * ASIDE, h), (OUT, side * ASIDE, h)], 0.8, 6, size=1.6)
            s.box(OUT, side * (ASIDE - 5), 107.5, 5, 9, 5, bevel=0.7)           # what is left of the bar in front
        # One of the wires that went along the front hangs down from its post
        s.path([(OUT, ASIDE, 74), (OUT + 3, ASIDE - 7, 62), (OUT + 9, ASIDE - 9, 30), (OUT + 19, ASIDE - 4, -4), (OUT + 21, ASIDE - 9, -60), (OUT + 19, ASIDE - 2, -118), (OUT + 25, ASIDE + 6, -131)],
               0.7, 5, size=1.6)

    c = Hull().loft(axis(BALCONY).stations(0, 360, 24), rect(408, BALCONY + 4, -40, 0))
    c.loft(axis(RAIL).stations(first, last, 22), rect(RAIL - 5, RAIL + 5, 0, rp.RAIL_HIGH))
    with c.at(yaw=LOOK):
        c.span(690, OUT + 16, -ASIDE - 15, ASIDE + 15, -40, -0.8).span(OUT - 5, OUT + 5, -ASIDE - 5, ASIDE + 5, 0, rp.RAIL_HIGH)
        for side in (-1, 1):
            c.span(RAIL * math.cos(math.radians(15)), OUT - 5, side * ASIDE - 5, side * ASIDE + 5, 0, rp.RAIL_HIGH)
    return s, c


def console():
    s = Round().box(-10, 0, 1.5, 30, 30, 3, bevel=0.8, size=30).box(-10, 0, 68, 9, 9, 131, bevel=1, size=9)
    s.span(-5, 0, -19, 19, 83, 147, bevel=1.2, size=38).span(-9, -4.4, -13, 13, 90, 140, bevel=1, size=5)
    for y in (-15, 15):
        for z in (87, 143):
            s.tube(0.4, y, z, 1.3, 1.6, 6, pitch=90, size=2)
    return s, Hull().span(-9, 0, -19, 19, 83, 147).span(-15, -5, -5, 5, 0, 134)


def stair(rise, steps):
    """The ramp and the walls of the railing have upright ends. A plain turned box would be stored as one, see above."""
    s, run, up = Round(), 800 / steps, rise / steps
    pitch, long = math.degrees(math.atan2(rise, 800)), math.hypot(800, rise)
    for i in range(steps):
        s.box(run * (i + 0.5), 0, up * (i + 1) - 4, run + 3, 260, 8, bevel=1.0)
    for y in (-135, 135):
        s.box(400, y, rise / 2 - 15, long, 10, 40, pitch=pitch, bevel=1.5)
        for h in (55, 110):
            s.tube(400, y, rise / 2 + h, 2.6, long - 3, 10, pitch=pitch + 90)
        for x, z in ((0, 0), (800, rise)):          # both bars end in one upright piece, or one looks at their cut ends
            s.tube(x, y, z + 82.5, 3.1, 61, 10)
        for x in range(50, 800, 100):
            s.box(x, y, x * rise / 800 + 55, 5, 5, 110)
    way = Line((0, 0, 0), (800, 0, rise))
    c = Hull().loft(way.stations(), rect(-135, 135, -24, 0))
    for y in (-135, 135):
        c.loft(way.stations(), rect(y - 5, y + 5, 0, rp.RAIL_HIGH))
    return s, c


# --- The drowned hall --------------------------------------------------------------------

def arcade():
    way, top = wall(ARCADE, False), SPRING + SPAN + 130
    s = Round()

    def over(angle, radius):
        """Height of a circle around the middle of an arch. The arches have their middle at the ends of the piece."""
        away = math.radians(HALF - abs(angle)) * ARCADE
        return SPRING + math.sqrt(max(radius * radius - away * away, 0.0))

    def half(error):
        """Angles along the piece that divide the arch evenly. Curve.stations() only looks at the large circle and would turn the arches into triangles in the distance."""
        n = 14 if error < 3 else 8 if error < 14 else 5
        return [HALF - math.degrees(SPAN * math.cos(math.pi / 2 * i / n) / ARCADE) for i in range(n + 1)]

    def follow(out, angles, section):
        last = len(angles) - 1
        loft_faces(out, [way.at(a) for a in angles], lambda t: section(angles[round(t * last)]), 0.0, (), (), (False, False))

    def body(out, error):
        found = half(error)
        follow(out, [-a for a in reversed(found)] + found, lambda a: rect(-48, 48, over(a, SPAN), top))

    def rim(out, error, side):
        found = half(error)
        follow(out, found if side > 0 else [-a for a in reversed(found)], lambda a: rect(-60, 60, over(a, SPAN - 5), over(a, SPAN + 34)))

    s.part(ALWAYS, body)
    for side in (-1, 1):
        s.part(20, lambda out, error, side=side: rim(out, error, side))
    # What lies on top of it
    s.loft(way.stations(-HALF, HALF, 6), rect(-56, 56, top - 66, top - 46), 1.5, caps=('edge', 'edge'), size=12)
    s.loft(way.stations(-HALF, HALF, 6), rect(-66, 66, top - 6, top + 26), 2, caps=('edge', 'edge'), size=24)
    s.loft(way.stations(-HALF, HALF, 6), rect(-86, 86, top + 25.4, top + 60), 2.5, caps=('edge', 'edge'), size=34)
    # The column
    s.loft(way.stations(-HALF, HALF, 6), rect(-150, 150, -20, 14), 2, {BELOW}, caps=('edge', 'edge'), size=30)
    s.box(0, 0, 40, 206, 206, 60, bevel=3, skip=('-z',), size=60)
    s.box(0, 0, 79, 180, 180, 20, bevel=3, skip=('-z',), size=18)
    s.tube(0, 0, 530, 66, 900, 20, size=ALWAYS)
    s.lathe(0, 0, 0, [(64, 88), (84, 88), (84, 104), (72, 116), (72, 128), (64, 130)], 20, size=16)
    s.lathe(0, 0, 0, [(64, 930), (74, 934), (74, 948), (66, 954), (66, 970), (100, 1034), (104, 1052), (64, 1052)], 20, size=40)
    s.box(0, 0, 1066, 214, 214, 30, bevel=2.5, size=30)
    s.box(0, 0, 1086.4, 190, 190, 12, bevel=2, size=11)
    for side in (-1, 1):                    # a flat field on both sides above the column
        s.box(side * 49, 0, SPRING + 330, 14, 150, 420, bevel=2, size=12)
    c = Hull().loft(way.stations(-HALF, HALF, 3), rect(-150, 150, -20, 14))
    c.span(-103, 103, -103, 103, 0, 89).tube(0, 0, 580, 66, 1000, 6).span(-107, 107, -107, 107, 1040, 1092)
    c.loft(way.stations(-HALF, HALF, 3), rect(-62, 62, SPRING + SPAN + 4, top + 60))
    return s, c.span(-48, 48, -80, 80, 1090, SPRING + SPAN + 5)


def sink():
    s = Round()
    section = [(322, -103), (700, -103), (700, 0.8), (482, 8), (322, 8)]
    for part in ([(432, -34), (446, -103), (700, -103), (700, 0.8), (482, 8), (432, 8)], [(322, -44), (336, -44), (336, 8), (322, 8)]):
        s.loft(axis(700).stations(0, 360, 48), part, 0, caps=(False, False), size=ALWAYS)
    for k in range(64):
        with s.at(yaw=5.625 * k + 1):
            s.box(384, 0, -1.5, 102, 4, 15, size=60)
    for q in (360, 384, 408):
        s.loft(axis(700).stations(0, 360, 48), [(q - 2, -7), (q + 2, -7), (q + 2, 5), (q - 2, 5)], 0, caps=(False, False), size=30)
    hoop(s, 319, 338, -20, 12, 48, size=8)
    for k in range(24):                     # ribs that lead the water in
        with s.at(yaw=15 * k + 7.5):
            s.loft(Line((490, 0, 0), (676, 0, 0)).stations(), lambda t: rect(-5, 5, 0, 12 - 7 * t), 1, {BELOW}, size=5)
    return s, Hull().loft(axis(700).stations(0, 360, 24), section)


def plug():
    s = Round().lathe(0, 0, 0, [(0.1, 0), (392, 0), (430, 14), (430, 40), (412, 50), (150, 62), (150, 74), (110, 82), (40, 84), (0.1, 84)], 40, size=ALWAYS)
    for k in range(12):
        with s.at(yaw=30 * k):
            s.bar((140, 0, 64), (404, 0, 52), 14, 14, size=10, bevel=1)
    for r, z in ((300, 55), (406, 50)):
        s.lathe(0, 0, z, [(r - 8, 0), (r + 8, 0), (r + 8, 9), (r - 8, 9), (r - 8, 0)], 40, size=8)
    s.path([(26 * math.cos(math.tau * i / 16), 0, 95 + 26 * math.sin(math.tau * i / 16)) for i in range(17)], 8, 8, size=16)
    # Below, where it hung in the hole: beams, rings, a hub, and what is left of the cables. One sees it from the sump
    for r, low, wide in ((192, -13, 7), (304, -17, 8)):
        s.lathe(0, 0, 0, [(r - wide, 0.5), (r - wide, low), (r + wide, low), (r + wide, 0.5)], 40, size=14)
    s.lathe(0, 0, 0, [(0.1, -24), (34, -24), (52, -16), (58, 0.5)], 24, size=24)
    for k in range(10):
        if k != 3:
            with s.at(yaw=36 * k + 9):
                s.bar((50, 0, -7), (300, 0, -7), 13, 15, size=13, bevel=1)
    with s.at(yaw=117):                                         # what holds the lamp there
        for y in (-62, 62):
            s.box(125, y, -6, 22, 7, 13, bevel=1, size=13)
    for a, r, long, lean in ((112, 226, 118, 22), (129, 250, 74, -16), (301, 120, 52, 9)):
        with s.at(yaw=a):
            s.path([(r, 0, 2), (r + 2, 1, -0.4 * long), (r + 0.5 * lean, 3, -0.8 * long), (r + lean, 2, -long)], 2.0, 6, size=8)
    return s, Hull().tube(0, 0, 28, 430, 56, 6)


def gate():
    s = Round()
    for y in (-104, 104):
        s.box(0, y, 75, 9, 14, 150, bevel=1, size=60)
    for z in (8, 78, 143):
        s.box(0, 0, z, 8, 200, 12, bevel=1, size=60)
    for i in range(10):
        s.box(0, -85.5 + 19 * i, 75, 4, 4, 138, size=20)
    for z in (43, 111):
        s.box(0, 0, z, 5, 196, 4, size=4)
    s.box(0, 0, 78, 13, 40, 24, bevel=1.5, size=24)             # its lock
    return s, Hull().box(0, 0, 75, 12, 222, 150)


# --- Water ---------------------------------------------------------------------------------

def lake():
    """Rings around the hole that get wider until they are as wide as the lake. The mist is worked out per vertex, so there have to be some in between."""
    hx, hy = SINK
    edge = BIG + 50                         # ends inside of the wall

    def point(u, v):
        c, d = math.cos(math.tau * v), math.sin(math.tau * v)
        along = hx * c + hy * d
        far = -along + math.sqrt(along * along - hx * hx - hy * hy + edge * edge)
        r = HOLE + (far - HOLE) * u ** 1.3
        return hx + r * c, hy + r * d, 0.0
    return Shape().sheet(16, 96, point)


def swirl():
    """Three arms that run down into a funnel. The foam of M_Cistern_Whirl lies on their ridges, both use the same angles."""
    def point(u, v):
        r = 46 + (HOLE - 46) * u
        a = math.tau * v
        ridge = 15 * (4 * u * (1 - u)) ** 0.8 * math.cos(3 * a + 7.5 * math.log(r / 46)) + 5 * (4 * u * (1 - u)) * math.cos(7 * a + 11 * math.log(r / 46))
        return r * math.cos(a), r * math.sin(a), -290 * (1 - u) ** 2.4 + ridge
    return Shape().sheet(26, 96, point)


def fall(mist=True):
    """`mist`: a dome in front of its foot. All of it lies beyond x 3, by that the material knows it."""
    s = Round().loft(Line((0, 0, -100), (0, 0, 1900), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)).stations(6), rect(-0.5, 0.5, -100, 100), 0, {ABOVE, BELOW, LEFT}, caps=(False, False), size=ALWAYS)
    if mist:
        def point(u, v):
            a, b = math.radians(2 + 88 * u), math.tau * v
            return 160 + 150 * math.sin(a) * math.cos(b), 135 * math.sin(a) * math.sin(b), 5 + 165 * math.cos(a)
        s.sheet(8, 28, point)
    return s


def pool():
    """A plain disc, its material draws the outline."""
    return Shape().sheet(1, 24, lambda u, v: (163 * u * math.cos(math.tau * v), 163 * u * math.sin(math.tau * v), 0.0))


# --- What the water leaves behind ------------------------------------------------------------

def tide(reach, first, last, steps, inwards=False):
    """What M_Cistern_Crust draws the lines of the lake on, from 24 above the level to 106 below it. Close to the surface: from the side one saw air behind it, like torn paper.
    `reach(angle)`: its distance from the axis. `inwards`: it looks towards the axis."""
    s, sign = Round(), -1.0 if inwards else 1.0

    def build(out, error):
        jump = 1 if error < 6 else 3
        for i in range(0, steps, jump):
            corners, normals = [], []
            for k, height in ((i, 24.0), (i + jump, 24.0), (i + jump, -106.0), (i, -106.0)):
                a = math.radians(first + (last - first) * k / steps)
                c, d, q = math.cos(a), math.sin(a), reach(math.degrees(a))
                corners.append((q * c, q * d, height))
                normals.append((sign * c, sign * d, 0.0))
            out.face(corners, normals)
    s.part(ALWAYS, build)
    return s


def tide_wall():
    """Origin on the axis of the lake. For the plain pieces around openings, all other panels have the lines in their material (M_Plaster_Lake)."""
    return tide(lambda a: BIG - 0.7, -HALF, HALF, 24, True)


def tide_tower():
    return tide(lambda a: RIB + 0.7 if abs((a + 15) % 30 - 15) < 2.9 else TOWER_OUT + 0.7, 0, 360, 360)


def tide_ring():
    return tide(lambda a: 100.0, 0, 360, 72)


def tide_pier():
    """Points at the corners, or the line would cut them off."""
    def reach(a):
        return min(105.7 / max(abs(math.cos(math.radians(a))), 1e-6), 70.7 / max(abs(math.sin(math.radians(a))), 1e-6))
    corner = math.degrees(math.atan2(70.7, 105.7))
    s = Round()
    for first, last in ((-corner, corner), (corner, 180 - corner), (180 - corner, 180 + corner), (180 + corner, 360 - corner)):
        s.parts += tide(reach, first, last, 6).parts
        s.grains.append((1.0, 0.0, 0.0))
    return s


def drift(x, y):
    """Mud lies higher here and lower there, 0 to 1."""
    return 0.5 + 0.25 * math.sin(x / 370 + 1.4 * math.sin(y / 520)) + 0.25 * math.sin(y / 290 + 1.2 * math.sin(x / 610 + 1.0))


def mud_floor():
    """Thin where one walks, higher around the columns and along the wall."""
    hx, hy = SINK
    edge = BIG + 10

    def point(u, v):
        c, d = math.cos(math.tau * v), math.sin(math.tau * v)
        along = hx * c + hy * d
        far = -along + math.sqrt(along * along - hx * hx - hy * hy + edge * edge)
        r = 690.0 + (far - 690.0) * u ** 1.15
        x, y = hx + r * c, hy + r * d
        away, angle = math.hypot(x, y), math.degrees(math.atan2(y, x))
        column = math.hypot(away - ARCADE, math.radians((angle % 15) - 7.5) * ARCADE)
        z = 0.5 + 2.6 * drift(x, y) + 22 * max(0.0, 1 - (BIG - away) / 260) ** 2 + 13 * math.exp(-(column / 210) ** 2)
        return x, y, z
    return Shape().sheet(44, 132, point)


def mud_room():
    def point(u, v):
        x, y = 750.0 * (2 * u - 1), 1650.0 * (2 * v - 1)
        side = min(750.0 - abs(x), 1650.0 - abs(y))
        return MUD_ROOM[0] + x, MUD_ROOM[1] + y, 0.5 + 2.6 * drift(3 * x, 3 * y) + 15 * max(0.0, 1 - side / 90) ** 2
    return Shape().sheet(24, 48, point)


def silt_wall():
    """It lies against the wall like snow and runs into it at its upper end, so nothing stands off."""
    def point(u, v):
        y = -240 + 480 * v
        wave = 0.5 + 0.28 * math.sin(y / 61 + 0.8) + 0.22 * math.sin(y / 23 + 2.0 * math.sin(y / 90))
        high, deep = 20 + 25 * wave, 16 + 26 * wave
        return deep * (1 - u) ** 1.9 - 1.5 * u, y, high * u ** 0.85 - 1.5 * (1 - u)
    return Round().sheet(7, 40, point, up=(1.0, 0.0, 0.6))


def stain_wall():
    return Round().sheet(1, 2, lambda u, v: (1.0, -240 + 480 * v, 246 * u), up=(1.0, 0.0, 0.0))


def silt_step():
    """Fills the corners of the steps at the side of the wall and gets thinner towards the middle. The noses of the steps look out of it."""
    rise, run, up = 2900 / 6, 800.0, 2900 / 6 / 25

    def point(u, v):
        x, y = run * u, -129 + 200 * v
        ragged = 128 + 34 * math.sin(x / 47) + 22 * math.sin(x / 19 + 1.0)      # where it ends
        rest = 1 - (y + 129) / ragged
        return x, y, x * rise / run + (up * (0.35 + 0.62 * max(rest, 0.0) ** 0.6 + 0.06 * math.sin(x / 11 + y / 17)) if rest > -0.15 else -14)
    return Shape().sheet(75, 14, point)


def heap():
    def point(u, v):
        x, y = 340 * u, -240 + 480 * v
        a, b = u, (2 * v - 1)
        high = max(0.0, 1 - a ** 1.7) * max(0.0, 1 - b * b) ** 0.8
        return x, y, -3 + 58 * high * (0.86 + 0.14 * math.sin(x / 31 + y / 47)) + 3 * math.sin(y / 23) * high
    c = Hull().prism([(0, -200), (150, -170), (270, -60), (270, 60), (150, 170), (0, 200)], -20, [26, 16, 4, 4, 16, 26])
    return Shape().sheet(14, 20, point), c.prism([(0, -110), (110, -80), (110, 80), (0, 110)], -20, [50, 34, 34, 50])


def fallen_lamp():
    """It came down with its cable: a trough with caps, one of its straps is bent open. The light lies in it, 140 long."""
    s = Round()
    s.span(-9, 9, -84, 84, -7, -5, bevel=0.5).span(-10, -8, -84, 84, -7, 5, bevel=0.5).span(8, 10, -84, 84, -7, 5, bevel=0.5)
    for side in (-1, 1):
        s.span(-11, 11, side * 82, side * 92, -8, 8, bevel=1.5)
        s.span(-12, 12, side * 40 - 2, side * 40 + 2, 7, 8.4, bevel=0.4) if side > 0 else s.bar((-11, -40, 6), (5, -43, 17), 4, 1.4)
        s.span(-12, -10.4, side * 40 - 2, side * 40 + 2, -8, 8.4, bevel=0.4)
    s.tube(0, 95, 0, 3.4, 10, 10, roll=90)                      # where the cable goes in
    return s.tube(0, 101, 0, 2.6, 8, 10, roll=90)


def torn_cable():
    """From a plate below the ceiling straight down, as something heavy hangs, then in a loose bend over the floor to (0, 0). That is where the lamp begins, it goes in along +Y."""
    x, y = 74.0, 128.0                                          # it hangs above this place
    s = Round()
    drop = [(x + 3.0 * math.sin(i * 0.55), y + 2.2 * math.sin(i * 0.4 + 1), HANG_HIGH + 6 - (HANG_HIGH - 84) * i / 12) for i in range(13)]
    floor = [(x + 5, y + 8, 40), (x + 18, y + 24, 12), (x + 48, y + 38, 3.0), (x + 84, y + 22, 2.4), (x + 88, y - 22, 2.4), (x + 52, y - 48, 2.6), (x + 6, y - 34, 6.4), (x - 40, y - 24, 2.6), (x - 68, y - 50, 2.4),
             (x - 76, y - 88, 3.5), (0, 16, 8.0), (0, -2, 9.0)]
    points = [*drop, *floor]
    fine = []                                                   # a smooth line through them (Catmull-Rom)
    for i in range(len(points) - 1):
        a, b, c, d = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        n = 1 if i < 11 else 5
        for k in range(n):
            t = k / n
            fine.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)))
    s.path([*fine, points[-1]], 2.1, 9, size=ALWAYS)
    s.span(x - 26, x + 26, y - 26, y + 26, HANG_HIGH - 4, HANG_HIGH + 2, bevel=0.8)       # the plate, a gland, and the two rods that held the lamp and gave way
    s.tube(x, y, HANG_HIGH - 10, 6, 14, 12)
    for i, side in enumerate((-1, 1)):
        s.path([(x, y + side * 19, HANG_HIGH), (x, y + side * 19, HANG_HIGH - 40), (x + 9 * side, y + side * 23, HANG_HIGH - 62 - 14 * i)], 1.1, 7)
        s.tube(x + 19, y + side * 19, HANG_HIGH - 5, 2.4, 3, 6).tube(x - 19, y + side * 19, HANG_HIGH - 5, 2.4, 3, 6)
    return s


# --- What shows that the water goes ----------------------------------------------------------------------------


def gauge():
    s, x, y = Round(), GAUGE_X, GAUGE_Y
    middle = (GAUGE_LOW + GAUGE_HIGH) / 2
    s.tube(x, y, (GAUGE_LOW - 640) / 2, 9.2, 640 + GAUGE_LOW, 18, size=ALWAYS).tube(x, y, (GAUGE_HIGH + 748) / 2, 9.2, 748 - GAUGE_HIGH, 18, size=ALWAYS)
    s.lathe(x, y, 746, [(9, 0), (12, 0), (12, 5), (9, 9), (0.5, 11)], 18, size=10)
    for z in (GAUGE_LOW - 4, GAUGE_HIGH + 4):                   # flanges, a small one on the pipe and the head of the window
        out = 1 if z > middle else -1
        s.span(x - 13.5, x + 13.5, y - 14.5, y + 14.5, z - 5, z + 5, bevel=1.5).tube(x, y, z + out * 9, 14, 6, 18, bevel=0.6).tube(x, y, z + out * 15.4, 14, 6, 18, bevel=0.6)
        for i in range(6):
            a = math.tau * (i + 0.5) / 6
            s.tube(x + 11.6 * math.cos(a), y + 11.6 * math.sin(a), z + out * 12.2, 1.3, 16, 6, size=2)
    s.span(1, 4, y - 12, y + 12, GAUGE_LOW, GAUGE_HIGH, size=20)
    for side in (-1, 1):
        s.span(1, x + 11, y + side * 8, y + side * 12.6, GAUGE_LOW - 1, GAUGE_HIGH + 1, bevel=0.9, size=20)
        for i in range(9):                                      # screws of the frame
            s.tube(x + 11.3, y + side * 10.3, GAUGE_LOW + 11 + 20.2 * i, 1.0, 1.2, 6, pitch=90, size=2)
    for i in range(1, 5):                                       # bars in front of the glass
        z = GAUGE_LOW + (GAUGE_HIGH - GAUGE_LOW) * i / 5
        s.span(x + 9.4, x + 12.4, y - 12.6, y + 12.6, z - 1.5, z + 1.5, bevel=0.5, size=4)
    for z in (300, 520, 700):                                   # clamps, up there the plate has ended and the wall is 76 behind it
        s.span(-80, x, y - 2.5, y + 2.5, z - 4, z + 4, size=8).tube(x, y, z, 11, 7, 18, bevel=0.6)
    s.tube(x, y, 3, 15, 7, 18, bevel=0.8).tube(ROD_X, ROD_Y, 3, 8, 8, 16, bevel=0.8)
    for z in (56, 208):                                         # what guides the rod
        s.span(-1, ROD_X, ROD_Y - 3, ROD_Y + 3, z - 4, z + 4, bevel=0.6, size=8).tube(ROD_X, ROD_Y, z, 5.6, 9, 16, bevel=0.6)
        s.span(-1, 1.6, ROD_Y - 9, ROD_Y + 9, z - 9, z + 9, bevel=0.5, size=8)
    s.span(-80, ROD_X, ROD_Y - 2.5, ROD_Y + 2.5, 426, 434, size=8).tube(ROD_X, ROD_Y, 430, 5.6, 9, 16, bevel=0.6)
    for i in range(12):                                         # marks on the plate behind it
        s.span(-0.5, 1.0, ROD_Y - 24 + (0 if i % 4 else -9), ROD_Y - 14, 71 + 11 * i, 72.6 + 11 * i, size=2)
    return s


def gauge_strip():
    return Round().sheet(1, 1, lambda u, v: (0.0, -7.6 + 15.2 * v, 690 * u), up=(1.0, 0.0, 0.0))


def float_rod():
    s = Round().tube(0, 0, -350, 2.7, 700, 14, size=ALWAYS)
    s.lathe(0, 0, 0, [(0.5, -3), (7, -3), (8, -2), (8, 1), (7, 2), (0.5, 3)], 18, size=6)
    return s.span(-0.8, 0.8, 2, 19, -22, -4, bevel=0.3, size=8)         # and a small flag, so that one sees it from the side


def mast():
    """A mast of the time when this hall was dry. It carries what once marked the way for something large, and stands on a pillar of the arches."""
    s = Round()
    top = 1580.0
    half = lambda z: 92 - 38 * min(z / top, 1)
    s.span(-125, 125, -125, 125, -2, 26, bevel=4, size=ALWAYS)
    levels = [26, 230, 430, 630, 830, 1030, 1240, 1500, top]
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.path([(a * half(z), b * half(z), z) for z in (0, top)], 5.2, 8, size=ALWAYS)
    for low, high in zip(levels, levels[1:]):
        p, q = half(low), half(high)
        for i, (a, b, c, d) in enumerate(((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1))):
            s.path([(a * q, b * q, high), (c * q, d * q, high)], 3.2, 6, size=20)
            if (low, i) not in ((630, 1), (1240, 3)):           # two braces are gone
                s.path([(a * p, b * p, low), (c * q, d * q, high)], 2.5, 6, size=20)
            s.path([(c * p, d * p, low), (a * q, b * q, high)], 2.5, 6, size=20)
    for side in (-1, 1):                                        # a ladder up its front
        s.path([(half(z) + 15, side * 21, z) for z in (30, top)], 2.2, 6, size=14)
    for i in range(38):
        z = 50 + 40 * i
        s.tube(half(z) + 15, 0, z, 1.5, 42, 6, roll=90, size=5)
    for k, (z, r) in enumerate(MAST):
        s.lathe(0, 0, z, [(12, -9), (r, -9), (r, 0), (12, 0)], 8, size=ALWAYS)
        s.lathe(0, 0, z, [(r - 3, -22), (r + 5, -22), (r + 5, 3), (r - 3, 3)], 8, size=20)
        for i in range(8):
            c, d = math.cos(math.tau * i / 8), math.sin(math.tau * i / 8)
            s.bar((40 * c, 40 * d, z - 16), ((r - 4) * c, (r - 4) * d, z - 16), 9, 14, size=14)
            s.bar((half(z - 90) * c, half(z - 90) * d, z - 95), ((r - 30) * c, (r - 30) * d, z - 20), 7, 7, size=14)
            if (k, i) not in ((0, 1), (1, 6)):
                s.span((r - 5) * c - 2, (r - 5) * c + 2, (r - 5) * d - 2, (r - 5) * d + 2, z, z + 104, size=5)
        rail = [((r - 5) * math.cos(math.tau * i / 8), (r - 5) * math.sin(math.tau * i / 8)) for i in range(9)]
        gap = 1 if k == 0 else 6                                # there it is torn and hangs down
        for high in (56, 104):
            for i in range(8):
                if i not in (gap - 1, gap):
                    s.path([(*rail[i], z + high), (*rail[i + 1], z + high)], 2.2, 6, size=5)
            a, b = rail[gap - 1], rail[(gap + 1) % 8]
            s.path([(*a, z + high), (1.03 * a[0] + 0.35 * (rail[gap][0] - a[0]), 1.03 * a[1] + 0.35 * (rail[gap][1] - a[1]), z + high - 30), (1.10 * rail[gap][0], 1.10 * rail[gap][1], z - 40 + 0.4 * high)], 2.2, 6, size=5)
            s.path([(*b, z + high), (*((b[j] + rail[gap][j]) / 2 * 1.02 for j in range(2)), z + high - 9)], 2.2, 6, size=5)
    z = MAST[0][0]                                              # a chest and a drum were left on the lower one
    s.span(-150, -86, -60, 34, z, z + 78, bevel=3, size=60).span(-154, -82, -64, 38, z + 76, z + 84, bevel=1.5, size=20)
    s.tube(112, -108, z + 44, 30, 86, 18, size=50, bevel=2)
    for h in (14, 44, 74):
        s.tube(112, -108, z + h, 31.6, 4, 18, size=8)
    # The head: a cage around the lamps, a cap, and a pole that is bent since something hit it
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        s.path([(62 * math.cos(a), 62 * math.sin(a), top), (62 * math.cos(a), 62 * math.sin(a), 1702)], 1.8, 6, size=6)
    s.lathe(0, 0, top, [(20, -8), (72, -8), (72, 4), (20, 4)], 16, size=30).lathe(0, 0, 1700, [(1, -4), (76, -4), (78, 0), (74, 7), (24, 24), (1, 24)], 16, size=40)
    s.tube(0, 0, 1640, 20, 130, 12, size=30)
    s.path([(0, 0, 1720), (0, 0, 1762), (7, 3, 1786), (19, 9, 1806)], 2.6, 8, size=8)
    s.lathe(22, 11, 1812, [(0.5, -8), (6, -5), (8, 0), (6, 5), (0.5, 8)], 12, size=10)
    for k, (y0, y1, low) in enumerate(((-150, -196, 610), (120, 205, 840))):          # cables that were torn off its rim
        s.path([(y0 * 0.7, y1 * 0.72, MAST[0][0] - 20), (y0 * 0.74, y1 * 0.76, MAST[0][0] - 160), (y0 * 0.70, y1 * 0.74, 950 if k else 760), (y0 * 0.72, y1 * 0.75, low)], 2.4, 6, size=8)
    return s, Hull().span(-60, 60, -60, 60, 0, top)


# --- Lamps -----------------------------------------------------------------------------------

def lamp_glow():
    """A flat square with some points in between. It lies GLOW_BACK behind the origin."""
    return Round().sheet(2, 2, lambda u, v: (-GLOW_BACK, -430 + 860 * u, -390 + 780 * v), up=(1.0, 0.0, 0.0))


def flood():
    return Round().span(-9, 9, -70, 70, FLOOD_UP - 5, FLOOD_UP + 5, bevel=1, size=60)


# --- The bridge, the valve ----------------------------------------------------------------------------

def walkway():
    """Bars along the way, so that one looks through it into the depth. Far away every second one is left out, or they would flicker."""
    s = Round()
    for side in (-1, 1):
        s.span(0, 1000, *sorted((side * 172, side * 200)), -46, 0, bevel=1.5, size=ALWAYS)

    def bars(out, error):
        n = 25 if error < 2.0 else 13
        for i in range(n):
            y = -168 + 336 * i / (n - 1)
            for side in (-1, 1):
                out.face([(0, y + side * 2.6, -7), (1000, y + side * 2.6, -7), (1000, y + side * 2.6, -0.6), (0, y + side * 2.6, -0.6)], [(0.0, float(side), 0.0)] * 4)
            for z, n_z in ((-0.6, 1.0), (-7.0, -1.0)):
                out.face([(0, y - 2.6, z), (1000, y - 2.6, z), (1000, y + 2.6, z), (0, y + 2.6, z)], [(0.0, 0.0, n_z)] * 4)
    s.part(ALWAYS, bars)
    for i in range(5):
        s.span(100 + 200 * i - 7, 100 + 200 * i + 7, -173, 173, -38, -6.6, bevel=1.2, size=14)
    for i in range(5):                      # thin rods across, they hold the bars
        s.span(200 * i - 1.2, 200 * i + 1.2, -170, 170, -5, -1.2, size=2.4)
    return s, Hull().span(0, 1000, -200, 200, -20, 0)


def valve():
    s = Round()
    for y in (-105, 105):                   # flanges around the main
        with s.at(y=y, roll=90):
            s.lathe(0, 0, 0, [(226, -13), (272, -13), (272, 13), (226, 13)], 32, size=26)
            for k in range(16):
                a = math.tau * (k + 0.5) / 16
                s.tube(252 * math.cos(a), 252 * math.sin(a), 0, 8, 40, 6, size=8)
    with s.at(roll=90):
        s.lathe(0, 0, 0, [(228, -96), (246, -88), (246, 88), (228, 96)], 32, size=60)
    s.tube(262, 0, 0, 112, 84, 20, pitch=90, size=90)
    s.tube(300, 0, 0, 136, 14, 20, pitch=90, size=14)
    s.tube(313, 0, 0, 136, 10, 20, pitch=90, size=10)
    for k in range(10):
        a = math.tau * k / 10
        s.tube(308, 124 * math.cos(a), 124 * math.sin(a), 6, 36, 6, pitch=90, size=8)
    for side in (-1, 1):                    # the yoke that holds the spindle
        s.bar((314, side * 74, 0), (352, side * 26, 0), 12, 26, size=14, bevel=1)
    s.box(352, 0, 0, 14, 74, 30, bevel=1.5, size=16)
    s.tube(345, 0, 0, 8, 90, 10, pitch=90, size=16)
    return s, Hull().tube(300, 0, 0, 130, 60, 6, pitch=90)


def valve_wheel():
    s = Round()
    s.path([(372, 104 * math.cos(math.tau * i / 40), 104 * math.sin(math.tau * i / 40)) for i in range(41)], 6.5, 10, size=20, closed=False)
    s.tube(372, 0, 0, 17, 26, 14, pitch=90, size=26)
    for k in range(6):
        a = math.tau * k / 6 + 0.2
        s.bar((372, 12 * math.cos(a), 12 * math.sin(a)), (372, 102 * math.cos(a), 102 * math.sin(a)), 9, 9, size=12, bevel=1)
    return s, Hull().tube(372, 0, 0, 108, 16, 6, pitch=90)


def branch():
    s = Round().tube(370, 0, 0, 48, 740, 18, pitch=90, size=ALWAYS)
    for x in (196, 360, 610):
        for off in (-7, 7):
            s.tube(x + off, 0, 0, 66, 10, 18, pitch=90, size=12)
    return s


def line():
    """Heavier than a chain would hang, so it reads from far away."""
    return Round().path([(5560 * i / 26, 5 * math.sin(i * 0.7), -330 * i / 26 - 640 * 4 * (i / 26) * (1 - i / 26)) for i in range(27)], 5.5, 7, size=60, closed=False)


def catch():
    """Many thin wedges, because the engine simplifies a body with more than 25 triangles."""
    c, n, r = Hull(), 24, BIG - 10
    for i in range(n):
        a, b = math.tau * i / n, math.tau * (i + 1) / n
        c.prism([(0.0, 0.0), (r * math.cos(a), r * math.sin(a)), (r * math.cos(b), r * math.sin(b))], -40, 0)
    return Shape().lathe(0, 0, 0, [(r, 0), (0.1, 0)], n), c


# --- Build ---------------------------------------------------------------------------------

def add(name, shape, material=concrete, **more):
    shape, hull = shape if isinstance(shape, tuple) else (shape, None)
    meshes[name] = static_mesh(name, shape, material, hull, **more)


def add_flat(name, shape, material=water, lods=False, **more):
    """Like flat_mesh() in build_surfaces.py: not part of the distance map that darkens edges."""
    add(name, shape, material, lods=lods, **more)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = sms.get_lod_build_settings(meshes[name], 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.0)
    settings.set_editor_property('bGenerateLightmapUVs', False)
    sms.set_lod_build_settings(meshes[name], 0, settings)
    lib.save_loaded_asset(meshes[name])


add('SM_Cistern_Dome', dome())
add('SM_Cistern_Dome_Broken_A', dome(1))
add('SM_Cistern_Dome_Broken_B', dome(-1))
add('SM_Cistern_Tower', tower())
add('SM_Cistern_Tower_Door', tower_door())
add('SM_Cistern_Cap', cap())
add('SM_Cistern_Plate', plate(), metal, thin=6.0)
add('SM_Cistern_Balcony', balcony(), metal, thin=5.0)
add('SM_Cistern_Console', console(), metal, lod_scale=1.0)
add('SM_Cistern_Stair', stair(2900 / 6, 25), metal, thin=5.0)
add('SM_Cistern_Stair_Low', stair(350, 18), metal, thin=5.0)
add('SM_Cistern_Arcade', arcade())
add('SM_Cistern_Sink', sink())
add('SM_Cistern_Plug', plug(), metal, lod_scale=1.0)
add('SM_Cistern_Gate', gate(), metal, thin=4.0, lod_scale=1.0)
add('SM_Cistern_Walkway', walkway(), metal, thin=5.0)
add('SM_Cistern_Valve', valve(), metal)
add('SM_Cistern_Valve_Wheel', valve_wheel(), paint, thin=8.0)
add('SM_Cistern_Branch', branch(), metal)
add('SM_Cistern_Line', line(), cable, thin=5.0)
add('SM_Cistern_Flood', flood(), light)
add_flat('SM_Water_Lake', lake())
add_flat('SM_Water_Swirl', swirl(), whirl)
add_flat('SM_Water_Catch', catch())
add_flat('SM_Cistern_Pool', pool(), puddle)
add_flat('SM_Cistern_Stain', stain_wall(), stain)
add_flat('SM_Cistern_Gauge_Water', gauge_strip(), gauge_water)
add('SM_Cistern_Gauge', gauge(), metal, lod_scale=1.0)
add('SM_Cistern_Float_Rod', float_rod(), rod_paint, lod_scale=1.0)
add('SM_Cistern_Mast', mast(), metal, thin=5.0, lod_scale=1.0)
add('SM_Cistern_Fallen_Lamp', fallen_lamp(), metal, lod_scale=1.0)
add('SM_Cistern_Torn_Cable', torn_cable(), cable, thin=4.0, lod_scale=1.0)
add_flat('SM_Cistern_Fall', fall(), veil)
add_flat('SM_Cistern_Stream', fall(False), veil)
add_flat('SM_LightStrip_Glow', lamp_glow(), glow)
add_flat('SM_LightStrip_Glow_Warm', lamp_glow(), glow_warm)
add_flat('SM_Cistern_Mud', mud_floor(), mud)
add_flat('SM_Cistern_Mud_Room', mud_room(), mud)
add_flat('SM_Cistern_Silt_Wall', silt_wall(), silt, lods=True)
add_flat('SM_Cistern_Silt_Step', silt_step(), silt, lods=True)
add_flat('SM_Cistern_Heap', heap(), silt)
add_flat('SM_Cistern_Tide_Wall', tide_wall(), crust, lods=True)
add_flat('SM_Cistern_Tide_Tower', tide_tower(), crust, lods=True)
add_flat('SM_Cistern_Tide_Ring', tide_ring(), crust, lods=True)
add_flat('SM_Cistern_Tide_Pier', tide_pier(), crust, lods=True)
RESULT = report(meshes)
