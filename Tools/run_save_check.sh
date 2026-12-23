#!/bin/bash
# Checks saving and loading in two runs, with a save slot of its own (Git Bash).
cd "$(dirname "$0")/.."
SAVE="-StratumSaveSlot=RouteTest_${PAWNS:-Flat}" 
PAWNS="${PAWNS:-Flat}" PARTS=1 SAVE="$SAVE -StratumNewGame" Tools/run_route.sh Save1 Tools/save_check_1.txt
PAWNS="${PAWNS:-Flat}" PARTS=0 SAVE="$SAVE" Tools/run_route.sh Save2 Tools/save_check_2.txt
