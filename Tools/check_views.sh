#!/bin/bash
# Draws the views of a recorded playthrough at 4K and measures z-fighting and shimmer, see Source/Stratum/Dev/StratumViewCheck.h (Git Bash).
#   Tools/check_views.sh <label> <recording in Saved/Playtests> [console commands] [more arguments, for example -StratumViewsAt=12,45]
# JOBS (2) games share the work. EVERY: seconds between two views (1.5).
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
label="$1"; file="$2"; cmds="$3"; shift 3
jobs="${JOBS:-2}"
for part in $(seq "$jobs"); do
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-280}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" /Game/Stratum/Maps/${MAP:-L_Demo} -game -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" \
		-ResX=3840 -ResY=2160 -ForceRes -StratumPawn=Flat -StratumNoSave -StratumViews="${label}_$part" "-StratumViewsFile=Saved/Playtests/$file" "-StratumViewsPart=$part/$jobs" "-StratumViewsEvery=${EVERY:-1.5}" \
		-UseFixedTimeStep -FPS=30 -nosound -unattended -nosplash ${cmds:+"-ExecCmds=$cmds"} "$@" "-log=Views_${label}_$part.log" > /dev/null 2>&1 &
	sleep 1
done
wait
python - "$label" "$jobs" <<'P'
import csv, pathlib, sys
label, jobs = sys.argv[1], int(sys.argv[2])
rows = []
for part in range(1, jobs + 1):
    path = pathlib.Path(f'Saved/ViewChecks/{label}_{part}.csv')
    if path.exists():
        rows += [dict(r, part=part) for r in csv.DictReader(path.open())]
if not rows:
    sys.exit(f'{label}: no results, see Saved/Logs/Views_{label}_1.log')
mean = lambda key: sum(float(r[key]) for r in rows) / len(rows)
fights = sorted((r for r in rows if int(r['fighting_cells'])), key=lambda r: -int(r['fighting_cells']))
print(f"{label}: {len(rows)} views, shimmer {mean('shimmer_mean'):.3f} on average, {mean('shimmer_p99'):.1f} in the worst 1% of pixels, "
      f"{100 * mean('shimmer_share'):.2f}% of the pixels strong, noise {mean('noise_mean'):.3f} on average, {mean('noise_p99'):.2f} in the worst 1%, z-fighting in {len(fights)} views")
print('  worst z-fighting:', ', '.join(f"{r['time']} s ({r['fighting_cells']} cells, part {r['part']})" for r in fights[:12]))
print('  worst noise:     ', ', '.join(f"{r['time']} s ({float(r['noise_mean']):.2f})" for r in sorted(rows, key=lambda r: -float(r['noise_mean']))[:10]))
places = {}
for part in range(1, jobs + 1):
    path = pathlib.Path(f'Saved/ViewChecks/{label}_{part}_fighters.csv')
    for r in csv.DictReader(path.open()) if path.exists() else ():
        entry = places.setdefault((r['actor'], r['mesh']), [0, set(), r])
        entry[0] += int(r['cells'])
        entry[1].add(r['time'])
for (actor, mesh), (cells, times, r) in sorted(places.items(), key=lambda p: -p[1][0])[:25]:
    print(f"  {cells:5} cells in {len(times):3} views  {actor} ({mesh}), for example at {r['x']} {r['y']} {r['z']} at {r['time']} s")
P
