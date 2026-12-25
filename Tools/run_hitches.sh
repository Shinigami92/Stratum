#!/bin/bash
# Which frames take too long in the packaged game, and why (Git Bash), after Tools/package.sh. Plays places in real time, one after the other, because games side by side disturb each other.
#   Tools/run_hitches.sh <label> place+place      frames above MS (24) are written with everything they did, `stat dumphitches`. The whole trees: Saved/StagedBuilds/Windows/Stratum/Saved/Logs/<label>_<place>.log
cd "$(dirname "$0")/.."
stage="Saved/StagedBuilds/Windows"; label="${1:-Hitch}"; what="${2:-fans+seam}"
mkdir -p "$stage/Stratum/Tools" && cp Tools/*.txt "$stage/Stratum/Tools/"
python - "$what" <<'P' | tr -d '\r' | while read -r part place sphere; do
import sys
part = 0
for line in open('Tools/strata_route.txt', encoding='utf-8'):
    w = line.split()
    if line.startswith('# place') and w[2] in sys.argv[1].split('+'):
        print(part + 1, w[2], w[4] if w[4] != 'the' else '-')
    elif w and w[0] == 'part':
        part += 1
P
	name="${label}_$place"; start=(); [ "$sphere" != - ] && start=("-StratumStart=$sphere")
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-600}" "$stage/Stratum/Binaries/Win64/Stratum.exe" /Game/Stratum/Maps/L_Strata -nohmd -windowed -WinX=2600 -WinY=60 -ResX=1280 -ResY=720 -ForceRes -StratumPawn="${PAWN:-VR}" \
		-StratumRoute="$name" -StratumRoutePart="$part" -StratumRouteFile=Tools/strata_route.txt "${start[@]}" -StratumNoSave -StratumNoEnding -StratumRouteShots=0 -StratumPlaytestName="$name" -log="$name.log" \
		-ExecCmds="t.HitchFrameTimeThreshold ${MS:-24}, t.HitchDumpTreeThreshold 1, stat dumphitches" -nosound -unattended -nosplash "${@:3}" < /dev/null > /dev/null 2>&1
	echo "== $name: $(grep -hE 'RESULT' "$stage/Stratum/Saved/RouteTests/$name.txt" | cut -c1-90)"
	grep -aE "Hitch|hitch" "$stage/Stratum/Saved/Logs/$name.log" | cut -c1-160 | head -20
done
