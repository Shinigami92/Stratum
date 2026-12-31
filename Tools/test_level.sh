#!/bin/bash
# The test level L_Test (Git Bash, editor closed): every kind of control, walking, jumping, climbing and the usual mechanisms in one small map. Not in the packaged game.
#   Tools/test_level.sh build                builds the map and Tools/test_level.txt, see Tools/Editor/build_test.py
#   Tools/test_level.sh [part+part|all]      the automatic player: Controls_1, Controls_2, Walking, Mechanisms. About 4 minutes for all of it with both pawns, 75 seconds with RENDER=0
# PAWNS ("Flat VR"), JOBS (4), SHOTS=0 without pictures, RENDER=0 without drawing and 8 at the same time, see run_strata.sh. Reports and pictures: Saved/RouteTests/Test_<pawn>_<part>*
# For a person: powershell -ExecutionPolicy Bypass -File Tools\play.ps1 -Test [-Flat]
cd "$(dirname "$0")/.."
if [ "$1" = build ]; then
	shift
	exec Tools/run_scripts.sh build_test -PlaceMap=L_Test "$@"
fi
what="${1:-all}"; [ $# -gt 0 ] && shift
[ "$RENDER" = 0 ] && JOBS="${JOBS:-8}"
MAP=L_Test LOOPFILE=Tools/test_level.txt JOBS="${JOBS:-4}" Tools/run_strata.sh Test loops "$what" -StratumControlShots "$@"
