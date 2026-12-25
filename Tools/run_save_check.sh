#!/bin/bash
# Checks saving and loading in two runs, with a save slot of its own (Git Bash).
#   Tools/run_save_check.sh [name]    plays Tools/<name>_1.txt, quits, loads and plays Tools/<name>_2.txt. MAP and PAWNS as in run_route.sh, one pawn.
#   More engine arguments after the name, for example -StratumNoEnding where the end card would stop the test
cd "$(dirname "$0")/.."
name="${1:-save_check}"
SAVE="-StratumSaveSlot=RouteTest_${name}_${PAWNS:-Flat}"
start="$(sed -n 's/^# from //p' "Tools/${name}_1.txt")"         # the light sphere where the first run begins, if it names one
PAWNS="${PAWNS:-Flat}" PARTS=1 SAVE="$SAVE -StratumNewGame${start:+ -StratumStart=$start}" Tools/run_route.sh "${name}_1" "Tools/${name}_1.txt" "${@:2}"
PAWNS="${PAWNS:-Flat}" PARTS=0 SAVE="$SAVE" Tools/run_route.sh "${name}_2" "Tools/${name}_2.txt" "${@:2}"
