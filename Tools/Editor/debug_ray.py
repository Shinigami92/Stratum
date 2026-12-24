"""What is at a pixel of a picture? Runs inside build_demo.py with -DemoRay=<x,y,z of the eye,yaw,pitch,pixel x,pixel y>[+more], pictures 1600 x 900.
Prints the boxes of the instances along the way, closest first. The eye is 165 cm above the place in the *_views.txt files."""


def debug_ray(text):
    ex, ey, ez, yaw, pitch, px, py = (float(v) for v in text.split(','))
    turn = unreal.Rotator(yaw=yaw, pitch=pitch)
    f, r, u = turn.get_forward_vector(), turn.get_right_vector(), turn.get_up_vector()
    a, b = (px - 800) / 800, (450 - py) / 800
    way = [f.x + a * r.x + b * u.x, f.y + a * r.y + b * u.y, f.z + a * r.z + b * u.z]
    hits = []
    for (group, name, _), rows in batches.items():
        box = mesh(name).get_bounding_box()
        for x, y, z, w, p, o, scale in rows:
            own = unreal.Rotator(yaw=w, pitch=p, roll=o)
            axes = (own.get_forward_vector(), own.get_right_vector(), own.get_up_vector())
            start, end = 0.0, 1e9
            for axis, s, low, high in zip(axes, scale, (box.min.x, box.min.y, box.min.z), (box.max.x, box.max.y, box.max.z)):
                o0 = (ex - x) * axis.x + (ey - y) * axis.y + (ez - z) * axis.z
                d = way[0] * axis.x + way[1] * axis.y + way[2] * axis.z
                if abs(d) < 1e-9:
                    d = 1e-9
                t0, t1 = sorted(((low * s - o0) / d, (high * s - o0) / d))
                start, end = max(start, t0), min(end, t1)
            if start < end:
                hits.append((round(start / 100), f'{group} {name} at {x:.0f} {y:.0f} {z:.0f} scale {scale[0]:.2f} {scale[1]:.2f} {scale[2]:.2f}'))
    unreal.log_warning(f'Stratum RAY {text}: ' + ' | '.join(f'{d} m {n}' for d, n in sorted(hits)[:7]))


for one in unreal.SystemLibrary.get_command_line().partition('-DemoRay=')[2].split(' ')[0].split('+'):
    debug_ray(one)
