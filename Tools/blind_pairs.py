"""Pairs for a judge (.claude/agents/look-compare.md) who must not know which picture is the new one: python Tools/blind_pairs.py <out> <key file> <after label> <before label+before label> <least %> <most> [places]
Takes the pictures that differ most, at most 3 per place. A or B is new by chance, the key lies outside of the folder."""
import os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
out, key, after, befores, least, most = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split('+'), float(sys.argv[5]), int(sys.argv[6])
places = sys.argv[7].split('+') if len(sys.argv) > 7 else None
root = 'Saved/RouteTests'
pairs = []
afters = after.split('+')
seen = set()
for label in afters:                    # newest first
    for folder in sorted(os.listdir(root)):
        m = re.fullmatch(re.escape(label) + r'_Flat_(\w+)', folder)
        if not m or not os.path.isdir(f'{root}/{folder}') or (places and m[1] not in places):
            continue
        for name in sorted(os.listdir(f'{root}/{folder}')):
            if (m[1], name) in seen or not name.endswith('.png'):
                continue
            seen.add((m[1], name))
            old = next((f'{root}/{b}_Flat_{m[1]}/{name}' for b in befores if os.path.exists(f'{root}/{b}_Flat_{m[1]}/{name}')), None)
            if old:
                pairs.append((m[1], name[:-4], old, f'{root}/{folder}/{name}'))
def differ(q):
    r = subprocess.run(['magick', q[2], q[3], '-alpha', 'off', '-resize', '480x270!', '-compose', 'difference', '-composite', '-colorspace', 'Gray', '-format', '%[fx:100*mean]', 'info:'], capture_output=True, text=True)
    return float(r.stdout or 0)
with ThreadPoolExecutor(8) as pool:
    found = sorted(zip(pool.map(differ, pairs), pairs), reverse=True)
count, chosen = {}, []
for value, q in found:
    if value >= least and count.get(q[0], 0) < 3 and len(chosen) < most:
        count[q[0]] = count.get(q[0], 0) + 1
        chosen.append((value, q))
os.makedirs(out, exist_ok=True)
rng = random.SystemRandom()
rng.shuffle(chosen)
with open(key, 'w') as f:
    for i, (value, q) in enumerate(chosen, 1):
        new = rng.choice('AB')
        for side in 'AB':
            subprocess.run(['magick', q[3] if side == new else q[2], '-strip', '-resize', '1920x', f'{out}/{i:02d}_{side}.png'], check=True)
        f.write(f'{i:02d} new={new} {value:.2f} {q[0]}/{q[1]}\n')
print(open(key).read())
