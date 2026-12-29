#!/bin/bash
# Plays a route in the packaged game (Git Bash), after Tools/package.sh. Like run_route.sh, but in real time unless FIXED=1, so stutter can be seen.
#   Tools/run_packaged.sh <label> [route file] [extra arguments]
# MAP (L_Strata, the world. The benchmark has Tools/run_game_benchmark.sh), PAWNS, PARTS (1, the first place) and FIXED can be set. STAGE=Saved/StagedBuilds/Windows/RayTracing takes the second build. Reports, pictures and logs: Saved/StagedBuilds/Windows/Stratum/Saved, a copy of the report in Saved/RouteTests.
cd "$(dirname "$0")/.."
stage="${STAGE:-Saved/StagedBuilds/Windows}"
label="${1:-Packaged}"; file="${2:-Tools/strata_route.txt}"; shift 2
mkdir -p "$stage/Stratum/Tools" && cp Tools/*.txt "$stage/Stratum/Tools/"
[ -n "$FIXED" ] && set -- -UseFixedTimeStep -FPS=60 "$@"
for pawn in ${PAWNS:-Flat VR}; do for part in ${PARTS:-1}; do
	name="${label}_${pawn}_$part"
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-900}" "$stage/Stratum/Binaries/Win64/Stratum.exe" "/Game/Stratum/Maps/${MAP:-L_Strata}" -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" -ResX="${RESX:-1600}" -ResY="${RESY:-900}" -ForceRes \
		-StratumPawn="$pawn" -StratumRoute="$name" -StratumRoutePart="$part" -StratumRouteFile="$file" -StratumNoSave -StratumPlaytestName="$name" -log="$name.log" -nosound -unattended -nosplash "$@" > /dev/null 2>&1
	echo "== $name, exit code $?"
	cp "$stage/Stratum/Saved/RouteTests/$name.txt" "Saved/RouteTests/$name.txt" 2>/dev/null && grep -E "FAIL|RESULT" "Saved/RouteTests/$name.txt" || echo "no report"
	grep -E "Error:|Fatal|Ensure|LogStratum: Warning" "$stage/Stratum/Saved/Logs/$name.log" | sed 's/^\[[^]]*\]\[[^]]*\]//' | sort | uniq -c | sort -rn | cut -c1-240 | head -12
done; done
