#!/bin/bash
# Checks starting over and bringing the game from before back, in three runs with a save slot of its own (Git Bash). About a minute. PAWNS as in run_route.sh, one pawn.
cd "$(dirname "$0")/.."
SAVE="-StratumSaveSlot=OverTest_${PAWNS:-Flat}"
# Left over from the last time. Moved and not deleted, in case something goes wrong with it
mkdir -p Saved/RouteTests/OldSaves
for old in Saved/SaveGames/OverTest_"${PAWNS:-Flat}"*.sav; do [ -f "$old" ] && mv "$old" Saved/RouteTests/OldSaves/; done
PAWNS="${PAWNS:-Flat}" PARTS=1 SAVE="$SAVE" Tools/run_route.sh over_check_1 Tools/over_check_1.txt "$@"
PAWNS="${PAWNS:-Flat}" PARTS=0 SAVE="$SAVE" Tools/run_route.sh over_check_2 Tools/over_check_2.txt "$@"
PAWNS="${PAWNS:-Flat}" PARTS=0 SAVE="$SAVE" Tools/run_route.sh over_check_3 Tools/over_check_3.txt "$@"
