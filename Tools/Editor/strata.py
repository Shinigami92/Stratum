"""Where the places of L_Strata are and what belongs together, see docs/spoilers/WORLD_PLAN.md. Plain data, also read outside the editor. Meters here, cm in the scripts.

`at`     origin of the place in the map, the middle of its entrance on the floor
`yaw`    the place's own +X in the map. Its scripts only know their own coordinates
`exit`   where the next place begins, in the place's own coordinates, with the direction in which the player leaves
`box`    x0, x1, y0, y1, z0, z1 in own coordinates: nothing of the place may be outside, except what only is seen (`Far`)
`keep`   more places that have to be there while the player is in this one. The one before and the one after always are
`mood`   its default light and mist, see MOODS
"""
import math

MAP = 'L_Strata'
START = (-159.47, -24.82, 0, 45)     # in `cell`, meters and direction
FINISHED = 6                # the last stage that is finished. The end card stands at its Ending_<number>

# name: how the mist and the light from everywhere look. Colors are linear. The density is that of UE's height fog
MOODS = {
    'shaft': dict(wind=1.0, fog_density=0.008, fog_height_falloff=0.01, fog_color=(0.017, 0.025, 0.036), fog_glow=(0.07, 0.105, 0.155),
                  ambient_intensity=0.08, ambient_color=(150, 175, 215), sun_intensity=0.2, sun_color=(185, 205, 255), exposure=2.0),
    'inside': dict(wind=0.3, fog_density=0.002, fog_height_falloff=0.01, fog_color=(0.008, 0.010, 0.013), fog_glow=(0.010, 0.013, 0.018),
                   ambient_intensity=0.05, ambient_color=(165, 175, 200), sun_intensity=0.0, sun_color=(185, 205, 255), exposure=2.0),
    'works': dict(wind=0.3, fog_density=0.007, fog_height_falloff=0.02, fog_color=(0.034, 0.022, 0.013), fog_glow=(0.11, 0.062, 0.030),
                  ambient_intensity=0.06, ambient_color=(215, 170, 130), sun_intensity=0.05, sun_color=(255, 190, 130), exposure=2.0),
    'cisterns': dict(wind=0.1, fog_density=0.006, fog_height_falloff=0.01, fog_color=(0.007, 0.021, 0.022), fog_glow=(0.020, 0.062, 0.064),
                     ambient_intensity=0.055, ambient_color=(130, 200, 200), sun_intensity=0.04, sun_color=(150, 230, 225), exposure=2.1),
    # The big space outside, see place_deep.py. Its two heights belong to -430 m of the map, so set fog_z there. The light comes from behind the far towers
    'deep': dict(wind=0.8, fog_density=0.014, fog_height_falloff=0.01, fog_color=(0.017, 0.025, 0.036), fog_glow=(0.07, 0.105, 0.155),
                 second_fog_density=0.06, second_fog_height_falloff=0.3, second_fog_height_offset=-38000.0,
                 ambient_intensity=0.06, ambient_color=(150, 175, 215), sun_intensity=0.12, sun_color=(185, 205, 255), sun_pitch=-20.0, sun_yaw=0.0, exposure=2.0),
    'layer': dict(wind=0.0, fog_density=0.004, fog_height_falloff=0.01, fog_color=(0.002, 0.002, 0.003), fog_glow=(0.003, 0.003, 0.004),
                  ambient_intensity=0.008, ambient_color=(170, 175, 190), sun_intensity=0.0, sun_color=(185, 205, 255), exposure=2.2),
    'rift': dict(wind=0.5, fog_density=0.009, fog_height_falloff=0.008, fog_color=(0.022, 0.018, 0.015), fog_glow=(0.080, 0.055, 0.032),
                 ambient_intensity=0.04, ambient_color=(200, 180, 160), sun_intensity=0.05, sun_color=(255, 215, 170), exposure=2.1),
    'mist': dict(wind=0.25, fog_density=0.012, fog_height_falloff=0.004, fog_color=(0.125, 0.140, 0.152), fog_glow=(0.190, 0.205, 0.215),
                 ambient_intensity=0.22, ambient_color=(205, 215, 225), sun_intensity=0.35, sun_color=(225, 232, 240), exposure=1.6),
    'planet': dict(wind=0.1, fog_density=0.0012, fog_height_falloff=0.004, fog_color=(0.040, 0.050, 0.064), fog_glow=(0.12, 0.10, 0.075),
                   ambient_intensity=0.09, ambient_color=(200, 190, 175), sun_intensity=0.3, sun_color=(255, 232, 200), exposure=1.9),
}

# What is large, moves far away and would be silent without this: label in the map: loop, volume, radius in m. A sound is 45 dB quieter at its radius, so about twice the distance one looks
# at it from makes it quiet but there. Walls don't hold it back: with three times the distance it was 10 dB louder than everything else, also in quiet places. Places that are quiet on
# purpose are not in it (`cell`, `rise`, `ring`). After a change: Tools/run_scripts.sh set_far_sounds, which also prints how far each of them is from the way
FAR_SOUNDS = {
    'Outside_Weight_0': ('Far_Load_Loop', 0.4, 80), 'Outside_Weight_1': ('Far_Load_Loop', 0.4, 80), 'Outside_Weight_2': ('Far_Load_Loop', 0.4, 80), 'Outside_Weight_3': ('Far_Load_Loop', 0.4, 80),
    'Shaft_Hook': ('Far_Load_Loop', 0.5, 140), 'Wheel_Trolley': ('Chains_Loop', 0.5, 45), 'Cistern_Crane': ('Far_Load_Loop', 0.35, 90),
    'Line_B_Space_Crane': ('Far_Load_Loop', 0.6, 1200), 'Drain_Far_Tram': ('Far_Load_Loop', 0.5, 220), 'Drain_Far_Lift': ('Far_Load_Loop', 0.4, 280),
    'Fans_Far_Load': ('Far_Load_Loop', 0.6, 800), 'Fans_Far_Lift': ('Far_Load_Loop', 0.4, 1500), 'Basin_Ferry': ('Far_Load_Loop', 0.5, 370),
    'Builders_Far_Hoist': ('Far_Load_Loop', 0.5, 90), 'Horizon_Crack_Block': ('Far_Load_Loop', 0.6, 200), 'Horizon_Train': ('Far_Load_Loop', 0.4, 320),
    'Stacks_Crane_Load': ('Far_Load_Loop', 0.5, 160), 'Chain_Crane_Load': ('Far_Load_Loop', 0.5, 150),
}

# name of the mood: what is in the air around the player, see AStratumMood. The lamps of the place light it, so the color is that of the motes themselves.
# amount: 1 is about three per cubic meter, 2 the most there is. size: cm. drift: cm/s in the directions of the map. sway: cm. After a change: Tools/run_scripts.sh set_air
AIR = {
    'shaft': dict(dust_amount=0.9, dust_size=0.36, dust_color=(0.62, 0.70, 0.85), dust_drift=(3.0, 1.5, -1.5), dust_sway=16),       # fine dust in a weak wind
    'inside': dict(dust_amount=0.7, dust_size=0.33, dust_color=(0.72, 0.72, 0.72), dust_drift=(0.3, 0.2, -0.8), dust_sway=12),
    'works': dict(dust_amount=1.2, dust_size=0.50, dust_color=(0.90, 0.40, 0.14), dust_drift=(0.5, 0.5, 2.5), dust_sway=18),        # rust and soot, warm air carries it up
    'cisterns': dict(dust_amount=1.0, dust_size=0.28, dust_color=(0.50, 0.95, 0.90), dust_drift=(0.5, 0.3, -0.6), dust_sway=8),     # droplets
    'deep': dict(dust_amount=1.1, dust_size=0.40, dust_color=(0.62, 0.70, 0.85), dust_drift=(9.0, 3.0, -2.0), dust_sway=24),        # out in the wind
    'layer': dict(dust_amount=1.6, dust_size=0.38, dust_color=(0.75, 0.68, 0.60), dust_drift=(0.0, 0.0, -0.4), dust_sway=6),        # nobody has moved this air for ages
    'rift': dict(dust_amount=1.4, dust_size=0.46, dust_color=(0.95, 0.86, 0.72), dust_drift=(2.0, 1.0, -9.0), dust_sway=14),        # chalk that falls from the building site
    'mist': dict(dust_amount=1.2, dust_size=0.32, dust_color=(0.95, 0.97, 1.00), dust_drift=(7.0, 3.0, -1.0), dust_sway=20),        # the mist itself, from close by
    'planet': dict(dust_amount=1.0, dust_size=0.44, dust_color=(1.00, 0.80, 0.48), dust_drift=(0.6, 0.4, 0.3), dust_sway=10),       # golden, nearly still
}

S, W, K, L, M, P = 'shaft', 'works', 'cisterns', 'layer', 'mist', 'planet'

PLACES = {
    # Stratum 1. Everything in the shaft shares its origin. -X is the wall with the start, +X the wall with the ring. The shaft goes from -100 to 100 in x and y
    'shaft': dict(stage=1, at=(0, 0, 0), yaw=0, box=(-104, 104, -104, 104, -800, 900), mood=S, scenery=True),
    'cell': dict(stage=1, at=(0, 0, 0), yaw=0, exit=(-100, 5, 0, 0), box=(-175, -100, -33, 20, -10, 20), mood='inside', keep=('shaft', 'power', 'crane')),
    'rim': dict(stage=1, at=(0, 0, 0), yaw=0, exit=(-15, 52, -24, -90), box=(-101, 101, -101, 101, -60, 30), mood=S, keep=('shaft', 'crane', 'ring')),
    'power': dict(stage=1, at=(0, 0, 0), yaw=0, exit=(-10, -30, -40, -90), box=(-40, 40, -40, 55, -60, 20), mood=S, keep=('shaft', 'cell', 'rim', 'ring')),
    'crane': dict(stage=1, at=(0, 0, 0), yaw=0, exit=(-112, -40, -48, 180), box=(-112, 67, -128, 20, -80, 30), mood=S, keep=('shaft', 'cell', 'rim', 'power', 'ring')),
    'descent': dict(stage=1, at=(-112, -40, -48), yaw=180, exit=(14, 0, -452, 0), box=(0, 14, -14, 14, -470, 12), mood='inside', keep=('shaft', 'cell', 'rim', 'power', 'crane', 'wheel', 'deep')),
    # Stratum 2
    'weights': dict(stage=2, at=(-126, -40, -500), yaw=180, exit=(20, -68, 32, -90), box=(-1, 62, -70, 6, -70, 60), mood=W, keep=('outside', 'deep')),
    'wheel': dict(stage=2, at=(-146, 28, -468), yaw=90, exit=(74, 0, 38, 0), box=(0, 76, -40, 40, -40, 60), mood=W, keep=('descent', 'deep', 'outside')),
    'board': dict(stage=2, at=(-146, 102, -430), yaw=90, exit=(118, -30, -22, -90), box=(0, 120, -30, 40, -80, 40), mood=W, keep=('deep', 'outside')),
    'deep': dict(stage=2, at=(-202, 60, -330), yaw=180, box=(0, 3000, -1000, 1000, -900, 1300), mood='deep', scenery=True),
    'outside': dict(stage=2, at=(-146, 28, -468), yaw=90, box=(-80, 76, 42.5, 56, -140, 141), mood='deep', scenery=True),
    'line': dict(stage=2, at=(-116, 220, -452), yaw=0, exit=(9530, 0, 0, 0), box=(0, 120, -98, 73, -40, 40), mood='inside'),
    # Stratum 3, 9.5 km along +X
    'drain': dict(stage=3, at=(9414, 220, -452), yaw=0, exit=(230, 40, -12, 0), water=-1260, box=(0, 232, -40, 80, -30, 20), mood=K),
    'cistern': dict(stage=3, at=(9644, 260, -464), yaw=0, exit=(70, -62, -48, -90), box=(0, 145, -62, 75, -130, 60), mood=K, keep=('basin',)),
    'basin': dict(stage=3, at=(9644, 260, -464), yaw=0, box=(71, 1650, -62, 1650, -100, -17), mood=K, scenery=True),
    'spiral': dict(stage=3, at=(9714, 198, -512), yaw=-90, exit=(56, 0, 36, 0), water=-306.5, box=(0, 58, -30, 30, -20, 80), mood=K, keep=('basin',)),
    'fans': dict(stage=3, at=(9714, 142, -476), yaw=-90, exit=(210, 0, 4, 0), box=(0, 212, -20, 20, -30, 30), mood=K),
    # Stratum 4
    'seam': dict(stage=4, at=(9714, -68, -472), yaw=-90, exit=(190, 60, 20, 0), box=(0, 192, -40, 100, -20, 50), mood=L),
    'builders': dict(stage=4, at=(9774, -258, -452), yaw=-90, exit=(40, 170, 70, 0), box=(0, 40, -60, 260, -120, 160), mood='rift'),
    'dawn': dict(stage=4, at=(9944, -298, -382), yaw=-90, exit=(120, 0, 35, 0), box=(0, 122, -62, 30, -30, 75), mood='inside'),
    # Stratum 5
    'mist': dict(stage=5, at=(9944, -418, -347), yaw=-90, exit=(260, 130, 0, 90), box=(0, 400, -60, 130, -80, 80), mood=M),
    'stacks': dict(stage=5, at=(10074, -678, -347), yaw=0, exit=(260, 0, 45, 0), box=(0, 262, -90, 90, -60, 110), mood=M, keep=('dawn',)),
    'chain': dict(stage=5, at=(10334, -678, -302), yaw=0, exit=(430, 0, 20, 0), box=(0, 432, -60, 60, -80, 80), mood=M),
    # Stratum 6. The planet lies along +X
    'blinds': dict(stage=6, at=(10764, -678, -282), yaw=0, exit=(92, 0, 0, 0), box=(0, 94, -40, 40, -20, 40), mood=P),
    'rise': dict(stage=6, at=(10856, -678, -282), yaw=0, exit=(20, 60, 392, 90), box=(0, 80, -40, 80, -60, 440), mood=P, keep=('blinds',)),
    'ring': dict(stage=6, at=(0, 0, 0), yaw=0, box=(40, 260, -10, 110, 75, 150), mood=S, keep=('shaft', 'cell', 'rim', 'power', 'crane')),
}
# The dark ring in the wall at +X of the shaft, in cm. Beside the pillar as seen from the first door, or it would be hidden behind it
RING = (10000, 5200, 11000)

ORDER = [name for name, p in PLACES.items() if not p.get('scenery')]


def to_map(name, x, y, z):
    """A point of a place, in cm, in the map."""
    p = PLACES[name]
    a = math.radians(p['yaw'])
    c, s = round(math.cos(a), 12), round(math.sin(a), 12)
    return p['at'][0] * 100 + x * c - y * s, p['at'][1] * 100 + x * s + y * c, p['at'][2] * 100 + z


def needed_in(name):
    """All places that have to be loaded while the player is in this one."""
    i = ORDER.index(name)
    near = {name, *ORDER[max(i - 1, 0):i + 2], *PLACES[name].get('keep', ())}
    return [p for p in PLACES if p in near]


def check():
    """Exits that don't meet the next entrance, and boxes that overlap although both places can be there at the same time."""
    found = []
    for a, b in zip(ORDER, ORDER[1:]):
        pa, pb = PLACES[a], PLACES[b]
        if pa['at'] == pb['at'] or a == 'rise':
            continue            # they share the shaft, or a train lies between them
        e = to_map(a, *(100 * v for v in pa['exit'][:3]))
        gap = max(abs(e[k] - 100 * pb['at'][k]) for k in range(3))
        turn = (pa['yaw'] + pa['exit'][3] - pb['yaw']) % 360
        if gap > 1 or turn:
            found.append(f'{a} ends at {[round(v / 100, 2) for v in e]}, {b} begins at {pb["at"]}, turned by {turn}')

    def box(name):
        x0, x1, y0, y1, z0, z1 = (100 * v for v in PLACES[name]['box'])
        corners = [to_map(name, x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        return [(min(c[k] for c in corners), max(c[k] for c in corners)) for k in range(3)]

    names = list(PLACES)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if PLACES[a]['at'] == PLACES[b]['at']:
                continue
            over = [min(p[1], q[1]) - max(p[0], q[0]) for p, q in zip(box(a), box(b))]
            if min(over) > 200:
                found.append(f'{a} and {b} overlap by {[round(v / 100) for v in over]} m')
    return found


if __name__ == '__main__':
    print('\n'.join(check()) or 'all places fit')
