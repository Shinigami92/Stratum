#!/bin/bash
# Checks saving and loading in two runs, with a save slot of its own (Git Bash).
#   Tools/run_save_check.sh [name]    plays Tools/<name>_1.txt, quits, loads and plays Tools/<name>_2.txt. MAP and PAWNS as in run_route.sh, one pawn
cd "$(dirname "$0")/.."
name="${1:-save_check}"
SAVE="-StratumSaveSlot=RouteTest_${name}_${PAWNS:-Flat}"
PAWNS="${PAWNS:-Flat}" PARTS=1 SAVE="$SAVE -StratumNewGame" Tools/run_route.sh "${name}_1" "Tools/${name}_1.txt"
PAWNS="${PAWNS:-Flat}" PARTS=0 SAVE="$SAVE" Tools/run_route.sh "${name}_2" "Tools/${name}_2.txt"
