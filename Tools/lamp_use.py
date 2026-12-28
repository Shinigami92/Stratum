"""How much the lamp of the player shows in every picture of a walk (Git Bash, ImageMagick). Finds halls that are lit so well that nobody needs it.
    PAWNS=Flat RESX=960 RESY=540 Tools/run_strata.sh Lamp all -StratumRouteLamp
    python Tools/lamp_use.py Lamp [place]
Compares <name>_off.png with <name>_on.png in the middle half of the picture, where the lamp points. "gain": how many times as bright it is there with the lamp, on average of the pixels.
"seen": the share of the pixels that change by more than a tenth of their brightness and by more than 4 of 255. Below a quarter the lamp hardly does anything in this view."""
import concurrent.futures, glob, os, re, subprocess, sys

label, only = sys.argv[1], sys.argv[2:] or ['*']


def compare(off):
    on = off.replace('_off.png', '_on.png')
    if not os.path.exists(on):
        return None
    def values(picture):
        out = subprocess.run(['magick', picture, '-alpha', 'off', '-gravity', 'Center', '-crop', '50%x50%+0+0', '+repage', '-colorspace', 'Gray', '-resize', '96x54!', '-depth', '8', 'gray:-'],
                             capture_output=True, check=True).stdout
        return list(out)
    a, b = values(off), values(on)
    gain = sum((y + 1) / (x + 1) for x, y in zip(a, b)) / len(a)
    seen = sum(y - x > 4 and y > 1.1 * x for x, y in zip(a, b)) / len(a)
    place = re.search(rf'{label}_(?:Flat|VR)_([^\\/]+)', off).group(1)
    return place, os.path.basename(off)[:-8], sum(a) / len(a), gain, seen


files = [f for o in only for f in glob.glob(f'Saved/RouteTests/{label}_*_{o}/*_off.png')]
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    rows = [r for r in pool.map(compare, files) if r]
places = {}
for row in rows:
    places.setdefault(row[0], []).append(row)
print(f'{"place":10} views  bright   gain   seen   views where the lamp hardly does anything')
for place, of in sorted(places.items(), key=lambda p: sum(r[4] for r in p[1]) / len(p[1])):
    mean = lambda i: sum(r[i] for r in of) / len(of)
    useless = [r[1] for r in of if r[4] < 0.25]
    print(f'{place:10} {len(of):5} {mean(2):7.0f} {mean(3):6.1f} {100 * mean(4):5.0f}%   {len(useless)}: {", ".join(useless)[:150]}')
