#!/bin/bash
# Starts L_Strata at every light sphere, as after loading, and looks whether the player stands or falls (Git Bash). The editor has to be closed.
#   Tools/run_starts.sh [Sphere+Sphere]      without names: all of them, about 6 minutes
# PAWN (Flat), JOBS (4) games at the same time. Prints the bad ones, everything is in Saved/starts_result.txt. Uses copies of the settings and saves nothing
cd "$(dirname "$0")/.."
export PAWN="${PAWN:-Flat}"
printf 'sleep 2\ndone\n' > Saved/stand.txt
mkdir -p Saved/Starts
if [ -n "$1" ]; then names="${1//+/ }"; else names="$(grep -oh "['\"]Sphere_[A-Za-z0-9_]*['\"]" Tools/Editor/place_*.py | tr -d "'\"" | sed 's/Sphere_//' | sort -u)"; fi
one() {
	cp Saved/Config/WindowsEditor/GameUserSettings.ini "Saved/Starts/$1.ini"
	MAP=L_Strata PAWNS="$PAWN" PARTS=0 LIMIT=90 RESX=480 RESY=270 Tools/run_route.sh "Start_$1" Saved/stand.txt -StratumNoEnding "-StratumStart=Sphere_$1" \
		"-GameUserSettingsINI=$(cygpath -m "$PWD")/Saved/Starts/$1.ini" > "Saved/Starts/$1.txt" 2>&1
	run="Start_$1_${PAWN}_0"
	falls="$(grep -c 'Fell at' "Saved/Logs/Route_$run.log")"
	echo "$1 | $falls falls | $(grep -h RESULT "Saved/RouteTests/$run.txt" | cut -c1-120 || true)"
}
export -f one
echo $names | tr ' ' '\n' | xargs -P "${JOBS:-4}" -I{} bash -c 'one {}' | sort > Saved/starts_result.txt
echo "$(wc -l < Saved/starts_result.txt) starts, bad ones:"
grep -vE "\| 0 falls \| .* 0 failures" Saved/starts_result.txt || echo "none"
