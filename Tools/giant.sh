#!/bin/bash
# Builds the giant room and takes its pictures (Git Bash): Tools/giant.sh <label> [scripts, default build_kit_giant+build_giant_room]
cd "$(dirname "$0")/.."
Tools/run_scripts.sh "${2:-build_kit_giant+build_giant_room}" > "Saved/giant_$1.log" 2>&1
grep -E "FAILED|Error|error" -A12 "Saved/giant_$1.log" | grep -v 8000 | cut -c1-700 | head -30
grep -E "problems|triangles|stale" Saved/Build_build_giant_room.txt
RESX="${RESX:-1600}" RESY="${RESY:-900}" MAP=L_GiantRoom PARTS=0 PAWNS="${PAWNS:-Flat}" Tools/run_route.sh "$1" Tools/giant_room_views.txt
Tools/sheet.sh "Saved/RouteTests/$1_Flat_0" "Saved/$1.png" 3 800 450 3 9 > /dev/null
date
