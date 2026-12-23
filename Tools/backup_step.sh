#!/bin/bash
# Copies the text parts of the project to Saved/DemoBackups/<name>: Tools/backup_step.sh step3
cd "$(dirname "$0")/.."
mkdir -p "Saved/DemoBackups/$1" && cp -r Source Tools Config docs "Saved/DemoBackups/$1/" && echo "backup $1 done"
