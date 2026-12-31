#!/bin/bash
# Walks the way through L_Strata automatically (Git Bash): every place on its own, several at the same time. The editor has to be closed.
#   Tools/run_strata.sh <label> [place+place|all|whole]      whole: all in one go, as a player would, without starting at spheres
#   Tools/run_strata.sh <label> ending                   the end card of the last finished stage, Tools/strata_ending.txt
#   Tools/run_strata.sh <label> loops [L1+L3]            loops beside the way, Tools/strata_loops.txt: `# loop L3`, `# from Sphere_X`, `part x y z`, ... LOOPFILE: another file like it, such as Tools/country_views.txt
# RENDER=0 draws nothing and plays 8 at the same time: same walk, same report, about 4 times as fast. No pictures, and it does not notice what only goes wrong while drawing. "DA_Bounce_... cannot be shown" is normal there.
# PAWNS ("Flat VR"), JOBS (2) games at the same time, SHOTS=0 without pictures. Pictures and reports: Saved/RouteTests/<label>_<pawn>_<part>*
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
source Tools/windows.sh
label="${1:-Strata}"; what="${2:-all}"; shift 2
[ "$what" = loops ] && { LOOPS="${1:-all}"; FILE="${LOOPFILE:=Tools/strata_loops.txt}"; [ $# -gt 0 ] && shift; }
[ "$what" = ending ] && { ENDING=1; FILE=Tools/strata_ending.txt; }
while [ $# -gt 0 ] && [ "${1#-}" = "$1" ]; do what="$what+$1"; shift; done		# places with spaces between them work too
jobs="${JOBS:-2}"          # 4 if nobody uses the PC
[ "$RENDER" = 0 ] && { jobs="${JOBS:-8}"; SHOTS=0; }          # 8 games need about 32 GB of memory
play() {        # pawn, number of the part, place, sphere it begins at or -
	name="${label}_$1_$3"
	started="$(date +%s)"
	start=(); [ "$4" != - ] && start=("-StratumStart=$4")
	look=(-windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" -ResX="${RESX:-960}" -ResY="${RESY:-540}" -ForceRes); [ "$RENDER" = 0 ] && look=(-nullrhi)
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-420}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" "/Game/Stratum/Maps/${MAP:-L_Strata}" -game -nohmd "${look[@]}" \
		-StratumPawn="$1" -StratumRoute="$name" -StratumRoutePart="$2" -StratumRouteFile="${FILE:-Tools/strata_route.txt}" "${start[@]}" -StratumNoSave -UseFixedTimeStep -FPS="${FPS:-60}" \
		-StratumRouteShots="${SHOTS:-1}" -StratumPlaytestName="$name" -log="Route_$name.log" -nosound -unattended -nosplash "${@:5}" > /dev/null 2>&1
	code=$?
	report="Saved/RouteTests/$name.txt"
	out="== $name, exit code $code"
	if [ -f "$report" ] && [ "$(stat -c %Y "$report")" -ge "$started" ]; then
		out+=$'\n'"$(grep -E "FAIL|RESULT" "$report")"
	else
		out+=$'\n'"no new report"
	fi
	out+=$'\n'"$(grep -E "Error:|Fatal|Ensure|Warning: .*Stratum|LogStratum: Warning|Script Stack" "Saved/Logs/Route_$name.log" | grep -vE "LogAutomationTest|port 8000|127.0.0.1:8000|HLOD" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort | uniq -c | sort -rn | cut -c1-260 | head -12)"
	echo "$out"
}
extra=(); [ "$ENDING" = 1 ] || extra=(-StratumNoEnding)        # the card of the last finished stage would stop tests of what lies behind it
list="$(python - "$what" "$LOOPS" "$LOOPFILE" <<'P'
import sys
what, loops, part, name, sphere = sys.argv[1], sys.argv[2], 0, 'loop', '-'
if what == 'loops':
    for line in open(sys.argv[3], encoding='utf-8'):
        w = line.split()
        if line.startswith('# loop'):
            name = w[2]
        elif line.startswith('# from'):
            sphere = w[2]
        elif w and w[0] == 'part':
            part += 1
            if loops == 'all' or name in loops.split('+'):
                print(part, name, sphere)
elif what == 'whole':
    print('0 whole -')
elif what == 'ending':
    print('1 ending', next(l.split()[2] for l in open('Tools/strata_ending.txt', encoding='utf-8') if l.startswith('# from')))
else:
    for line in open('Tools/strata_route.txt', encoding='utf-8'):
        w = line.split()
        if line.startswith('# place'):
            if what == 'all' or w[2] in what.split('+'):
                print(part + 1, w[2], w[4] if w[4] != 'the' else '-')
        elif w and w[0] == 'part':
            part += 1
P
)"
list="${list//$'\r'/}"        # Python on Windows ends its lines with it
while read -r part place sphere; do
	for pawn in ${PAWNS:-Flat VR}; do
		while [ "$(jobs -rp | wc -l)" -ge "$jobs" ]; do wait -n; done
		next_window
		play "$pawn" "$part" "$place" "$sphere" "${extra[@]}" "$@" < /dev/null &
		window_taken $!
	done
done <<< "$list"
wait
