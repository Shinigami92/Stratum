#!/bin/bash
# Builds L_World, the one continuous map: the shaft with the lift down, then everything after it (Git Bash, about 3 min). The editor has to be closed.
#   Tools/world.sh [all|far] [more editor arguments]      far: only what comes after the lift
cd "$(dirname "$0")/.."
what="${1:-all}"; shift
if [ "$what" = all ]; then
	Tools/run_scripts.sh build_demo -World "$@" | tee Saved/world_build.log | grep -v "REBUILD build_demo: {"
	grep -q FAILED Saved/world_build.log && exit 1
	grep -E "problems|stale|coplanar_faces_left" Saved/Build_build_demo.txt
fi
Tools/run_scripts.sh build_world -World "$@" | grep -v "REBUILD build_world: {"
grep -E "problems|stale|coplanar_faces_left" Saved/Build_build_world.txt
