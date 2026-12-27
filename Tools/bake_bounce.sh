#!/bin/bash
# Collects the light that bounces in halls (Git Bash, the editor has to be closed): Tools/bake_bounce.sh <hall+hall|all>, about a minute per hall
# The halls are in Tools/bounce_bakes.txt. Again after a hall was changed: its lamps, large walls and floors, or its place in the map. Then Tools/strata.sh finish, if the hall is new
cd "$(dirname "$0")/.."
halls="${1:-all}"
[ "$halls" = all ] && halls="$(sed -n 's/^# loop //p' Tools/bounce_bakes.txt | tr -d '\r' | paste -sd+)"
mkdir -p Saved/Bounce
touch Saved/Bounce/started
LOOPFILE=Tools/bounce_bakes.txt PAWNS=Flat JOBS="${JOBS:-2}" SHOTS=0 Tools/run_strata.sh Bake loops "$halls" | grep -E "FAIL|RESULT|no new"
for hall in ${halls//+/ }; do
	[ "Saved/Bounce/$hall.bin" -nt Saved/Bounce/started ] || { echo "$hall was not collected"; exit 1; }
done
Tools/run_scripts.sh build_bounce "-Halls=$halls"
