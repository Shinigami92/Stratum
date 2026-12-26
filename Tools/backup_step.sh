#!/bin/bash
# Copies the project without the engine's generated files to Saved/DemoBackups/<name>: Tools/backup_step.sh step3
cd "$(dirname "$0")/.."
target="Saved/DemoBackups/$1"
[ -n "$1" ] && [ ! -e "$target" ] || { echo "give a new name"; exit 1; }
mkdir -p "$target/Content/__ExternalActors__" && cp -r Source Tools Config docs "$target/" && cp -r Content/Stratum "$target/Content/" \
	&& cp -r Content/__ExternalActors__/Stratum "$target/Content/__ExternalActors__/" && mkdir -p "$target/Content/__ExternalObjects__" \
	&& cp -r Content/__ExternalObjects__/Stratum "$target/Content/__ExternalObjects__/" && echo "backup $1 done"
