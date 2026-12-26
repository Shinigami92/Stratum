#!/bin/bash
# Looks for holes in the world from everywhere a recorded playthrough was: small spots with a wall around them and nothing behind it, see Source/Stratum/Dev/StratumViewCheck.h (Git Bash).
#   Tools/check_holes.sh <label> <recording in Saved/Playtests>       MAP (L_Strata), JOBS (3), EVERY: seconds between two views (1.0)
# Pictures of what it found are in Saved/ViewChecks/<label>_<job>. Gaps that are meant to be there, between pipes or through a grating, are listed as well.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
label="$1"; file="$2"; shift 2
jobs="${JOBS:-3}"
for part in $(seq "$jobs"); do
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-900}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" /Game/Stratum/Maps/${MAP:-L_Strata} -game -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" \
		-ResX=1280 -ResY=720 -ForceRes -StratumPawn=Flat -StratumNoSave -StratumViews="${label}_$part" "-StratumViewsFile=Saved/Playtests/$file" "-StratumViewsPart=$part/$jobs" "-StratumViewsEvery=${EVERY:-1.0}" -StratumViewsHoles \
		-UseFixedTimeStep -FPS=30 -nosound -unattended -nosplash "$@" "-log=Views_${label}_$part.log" > /dev/null 2>&1 &
	sleep 1
done
wait
python - "$label" "$jobs" <<'P'
import csv, pathlib, sys
label, jobs = sys.argv[1], int(sys.argv[2])
found = {}
for part in range(1, jobs + 1):
    path = pathlib.Path(f'Saved/ViewChecks/{label}_{part}_holes.csv')
    if not path.exists():
        print(f'{label}_{part}: no results, see Saved/Logs/Views_{label}_{part}.log')
        continue
    for r in csv.DictReader(path.open()):
        spot = tuple(round(float(r[k]) / 200) for k in 'xyz')
        entry = found.setdefault((r['actor'], r['mesh'], r['instance'], spot), [0, 0, r, part])
        entry[0] += 1
        if int(r['pixels']) > entry[1]:
            entry[1:] = int(r['pixels']), r, part
print(f'{label}: {len(found)} spots')
for (actor, mesh, instance, _), (views, pixels, r, part) in sorted(found.items(), key=lambda p: -p[1][1])[:60]:
    print(f"  {pixels:5} pixels, {views:3} views, {float(r['distance']) / 100:6.1f} m away  {actor} ({mesh} {instance}) at {r['x']} {r['y']} {r['z']}, picture {part}/{r['time']}")
P
