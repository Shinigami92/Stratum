#!/bin/bash
# Cuts pieces out of pictures in Saved/ViewChecks and puts them next to each other (Git Bash):
#   ZOOM=6 COLS=2 Tools/crop.sh out.png "Zoom_1/410.99.png|3400|770|160|100" ...
cd "$(dirname "$0")/.."
base="$(cygpath -m "$PWD")/Saved/ViewChecks"
out="$1"; shift
pieces=""
for piece in "$@"; do pieces="${pieces:+$pieces;}$base/$piece"; done
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/crop.ps1 -Out "$base/$out" -Zoom "${ZOOM:-2}" -Cols "${COLS:-2}" -Pieces "$pieces"
