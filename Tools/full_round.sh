#!/bin/bash
# The whole test round after a step (Git Bash), about 6 minutes: Tools/full_round.sh <label> <kits+build_demo or -> [build arguments]
# Builds, then route, checks and menu with both pawns, pictures, noise and z-fighting, and last the stereo benchmark on its own.
# BASE: benchmark to compare with, measured with Saved/BaselineProject (the state before the run) under the same conditions. REC: recording for check_views.sh.
cd "$(dirname "$0")/.."
label="$1"; scripts="$2"; shift 2
if [ "$scripts" != "-" ]; then
	Tools/run_scripts.sh "$scripts" "$@" > "Saved/round_$label.txt" 2>&1
	echo "--- build"; grep -hE "REBUILD|Error|FAILED|shared planes" "Saved/round_$label.txt" | grep -v "port 8000\|127.0.0.1:8000" | cut -c1-420
	grep -q "FAILED" "Saved/round_$label.txt" && { echo "BUILD FAILED"; exit 1; }
fi
Tools/run_all_tests.sh "$label" route checks menu
RESX=1600 RESY=900 PAWNS=Flat PARTS=0 Tools/run_route.sh "${label}P" Tools/growth_views.txt &
RESX=1600 RESY=900 PAWNS=Flat PARTS=0 Tools/run_route.sh "${label}F" Tools/far_views.txt &
wait
echo "--- noise"; EVERY=4 JOBS=3 LIMIT=580 Tools/check_views.sh "$label" "${REC:-2026-12-23_19-59-24_Flat.csv}" "" 2>&1 | tee "Saved/ViewChecks/$label.txt" | head -10
echo "--- benchmark"; powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/run_benchmark.ps1 -Option A -View Stereo -Map L_Demo -Label "$label" > "Saved/round_${label}_bench.txt" 2>&1
python Tools/compare_benchmarks.py "${BASE:-BaseNow_1}" "$label"
date
