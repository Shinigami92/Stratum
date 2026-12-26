#!/bin/bash
# Lets the automatic player wander at random from many points along the way through L_Strata, and says where it got stuck, fell without end
# or got to a spot it never came back from by itself (Git Bash). The editor has to be closed.
#   Tools/run_stray.sh <label> [place+place|all]      PAWNS (Flat), JOBS (3), STEP meters between two starts (30), SECONDS_EACH (25), SEED (1), RENDER=1 with a picture of every failure
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
source Tools/windows.sh
label="${1:-Stray}"; what="${2:-all}"
python Tools/make_stray_test.py "${STEP:-30}" "${SECONDS_EACH:-25}" "${SEED:-1}"
play() {        # pawn, part, place, sphere it begins at or -
	name="${label}_$1_$3"
	start=(); [ "$4" != - ] && start=("-StratumStart=$4")
	look=(-nullrhi -StratumRouteShots=0); [ "$RENDER" = 1 ] && look=(-windowed -WinX="$WINX" -WinY="$WINY" -ResX=960 -ResY=540 -ForceRes)
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-900}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" "/Game/Stratum/Maps/L_Strata" -game -nohmd "${look[@]}" \
		-StratumPawn="$1" -StratumRoute="$name" -StratumRoutePart="$2" -StratumRouteFile=Tools/strata_stray.txt "${start[@]}" -StratumNoSave -StratumNoEnding -UseFixedTimeStep -FPS=60 \
		-StratumPlaytestName="$name" -log="Route_$name.log" -nosound -unattended -nosplash > /dev/null 2>&1
	code=$?; [ $code = 0 ] || echo "$name: exit code $code"
}
part=0
while read -r _ _ place _ sphere; do
	sphere="${sphere%$'\r'}"; sphere="${sphere%% *}"; [ "$sphere" = the ] && sphere=-
	part=$((part + 1))
	[ "$what" = all ] || [[ "+$what+" == *"+${place%%-*}+"* ]] || continue
	for pawn in ${PAWNS:-Flat}; do
		while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-3}" ]; do wait -n; done
		next_window
		play "$pawn" "$part" "$place" "$sphere" < /dev/null &
		window_taken $!
	done
done < <(grep '^# place' Tools/strata_stray.txt)
wait
python Tools/stray_report.py "$label"
