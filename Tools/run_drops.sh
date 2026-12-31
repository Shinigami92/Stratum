#!/bin/bash
# Whoever jumps down up to 7 m from anywhere on the way through L_Strata has to find a way on from there (Git Bash). The editor has to be closed. No pictures, needs no GPU.
#   Tools/run_drops.sh <label> [place+place|all]      JOBS (4)
#   OPEN=1 Tools/run_drops.sh ...                     as if every fall zone let people land. "zone": what is down there, for WAY_ON in place_lib.py
# "dead end": no way back, it needs a fall zone (p.fall_zone) or a ladder. "shortcut": leaves out a part of the way, a person has to decide about it.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
label="${1:-Drops}"; what="${2:-all}"
python Tools/make_drop_test.py
part=0
while read -r _ _ place _ sphere; do
	sphere="${sphere%$'\r'}"; sphere="${sphere%% *}"; [ "$sphere" = the ] && sphere=-
	part=$((part + 1))
	[ "$what" = all ] || [[ "+$what+" == *"+${place%%-*}+"* ]] || continue
	while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-4}" ]; do wait -n; done
	start=(); [ -n "$OPEN" ] && start=(-StratumDropOpen); [ "$sphere" != - ] && start+=("-StratumStart=$sphere")
	name="${label}_$place"
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-600}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" "/Game/Stratum/Maps/L_Strata" -game -nohmd -nullrhi \
		-StratumRouteShots=0 -StratumPawn=Flat -StratumRoute="$name" -StratumRoutePart="$part" -StratumRouteFile=Tools/strata_drops.txt "${start[@]}" -StratumNoSave -StratumNoEnding \
		-UseFixedTimeStep -FPS=60 -log="Route_$name.log" -nosound -unattended -nosplash < /dev/null > /dev/null 2>&1 &
done < <(grep '^# place' Tools/strata_drops.txt)
wait
for f in Saved/RouteTests/"${label}"_*.txt; do
	name="$(basename "$f" .txt)"
	grep -hE "dead end|shortcut|drops:|zone |FAIL" "$f" | sed "s/^/${name#*_}: /"
done
