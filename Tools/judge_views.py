"""The same 44 views for the critic (.claude/agents/look-critic.md), from the newest walk that has them. See docs/spoilers/LOOK_REVIEW.md.
    python Tools/judge_views.py <out folder> <label+label, newest first>      walks with the flat pawn of Tools/run_strata.sh. The views: Tools/judge_views.txt"""
import os, shutil, sys
out, labels = sys.argv[1], sys.argv[2].split('+')
os.makedirs(out, exist_ok=True)
for line in open('Tools/judge_views.txt'):
    name, shot = line.split()
    for l in labels:
        f = f'Saved/RouteTests/{l}_{shot}'
        if os.path.exists(f):
            shutil.copy(f, f'{out}/{name}.png'); break
    else:
        print('missing', name, shot)
print(len([f for f in os.listdir(out) if f.endswith('.png')]), 'pictures')
