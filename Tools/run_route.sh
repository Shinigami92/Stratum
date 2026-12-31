#!/bin/bash
# Plays the demo automatically (Git Bash): both pawns and both halves of the route at the same time. The editor has to be closed.
# PARTS=0 plays the whole route in one go. PAWNS, MAP, RESX, RESY, FPS (game time per frame) and SAVE (engine arguments about saving) can be set as well.
#   Tools/run_route.sh [label] [route file] [extra engine arguments]
# RENDER=0 draws nothing: same walk, same report, faster, but no pictures.
# Game time runs faster than real time in fixed steps, so the result does not depend on the frame rate. Pictures and reports: Saved/RouteTests.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
source Tools/windows.sh
label="${1:-Route}"; file="${2:-Tools/demo_route.txt}"; shift 2
play() {
	name="${label}_$1_$2"
	started="$(date +%s)"
	look=(-windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" -ResX="${RESX:-960}" -ResY="${RESY:-540}" -ForceRes); [ "$RENDER" = 0 ] && look=(-nullrhi -StratumRouteShots=0)
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-280}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" "/Game/Stratum/Maps/${MAP:-L_Demo}" -game -nohmd "${look[@]}" \
		-StratumPawn="$1" -StratumRoute="$name" -StratumRoutePart="$2" -StratumRouteFile="$file" ${SAVE:--StratumNoSave} -UseFixedTimeStep -FPS="${FPS:-60}" \
		-StratumPlaytestName="$name" -log="Route_$name.log" -nosound -unattended -nosplash "${@:3}" > /dev/null 2>&1
	code=$?
	echo "== $name, exit code $code"
	report="Saved/RouteTests/$name.txt"
	if [ -f "$report" ] && [ "$(stat -c %Y "$report")" -ge "$started" ]; then
		grep -E "FAIL|RESULT|ladder|blocked|fell and|teleport" "$report"
	else
		echo "no new report"
	fi
	grep -E "Error:|Fatal|Ensure|Warning: .*Stratum|LogStratum: Warning|Script Stack" "Saved/Logs/Route_$name.log" | grep -vE "LogAutomationTest|port 8000|127.0.0.1:8000|HLOD" | sort | uniq -c | sort -rn | cut -c1-260 | head -12
}
for pawn in ${PAWNS:-Flat VR}; do for part in ${PARTS:-1 2}; do next_window; play "$pawn" "$part" "$@" & window_taken $!; done; done
wait
